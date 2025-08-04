from openai import OpenAI
import os
import logging
import json
import time
from datetime import datetime, timedelta
import random
from typing import Optional, List, Union
import queue
import threading
import re

# Configure logging
log_directory = os.getenv("LOG_DIR", "logs")
os.makedirs(log_directory, exist_ok=True)
log_file = os.path.join(log_directory, f"llm_calls_{datetime.now().strftime('%Y%m%d')}.log")

# Set up logger
logger = logging.getLogger("llm_logger")
logger.setLevel(logging.INFO)
logger.propagate = False  # Prevent propagation to root logger
file_handler = logging.FileHandler(log_file)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)

# Simple cache configuration
cache_file = "llm_cache.json"

# Rate limiting configuration
class RateLimiter:
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.request_times: List[datetime] = []
        self.lock = threading.Lock()
    
    def wait_if_needed(self) -> None:
        """Wait if we've exceeded our rate limit."""
        with self.lock:
            now = datetime.now()
            # Remove old requests
            self.request_times = [t for t in self.request_times 
                                if now - t < timedelta(minutes=1)]
            
            if len(self.request_times) >= self.requests_per_minute:
                # Wait until oldest request is more than 1 minute old
                sleep_time = 61 - (now - self.request_times[0]).total_seconds()
                if sleep_time > 0:
                    logger.warning(f"Rate limit approaching, waiting {sleep_time:.1f}s")
                    time.sleep(sleep_time)
            
            # Add current request
            self.request_times.append(now)

# Global rate limiter instance
rate_limiter = RateLimiter(requests_per_minute=50)  # Adjust based on your API limits

def extract_retry_delay(error_msg: str) -> Optional[float]:
    """
    Extract retry delay from error message with improved parsing.
    Returns the number of seconds to wait, or None if no delay found.
    """
    try:
        # Common rate limit message patterns
        patterns = [
            r'retry after (\d+)',
            r'wait (\d+) seconds',
            r'rate limit exceeded.*?(\d+)',
            r'too many requests.*?(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, error_msg.lower())
            if match:
                return float(match.group(1))
                
    except Exception as e:
        logger.warning(f"Error extracting retry delay: {e}")
    
    return None

def get_backoff_time(retry_count: int, base_delay: int = 2) -> float:
    """
    Calculate exponential backoff time with jitter.
    retry_count: Current retry attempt number
    base_delay: Base delay in seconds
    Returns: Delay time in seconds
    """
    # Exponential backoff: 2^retry * base_delay
    delay = (2 ** retry_count) * base_delay
    # Add jitter: ±25% of delay
    jitter = delay * 0.25
    return delay + random.uniform(-jitter, jitter)

def call_llm(prompt: str, use_cache: bool = True, 
             max_retries: int = 5, 
             base_delay: int = 2) -> str:
    """
    Call the LLM with improved rate limit handling.
    
    Args:
        prompt: The prompt to send to the LLM
        use_cache: Whether to use caching
        max_retries: Maximum number of retry attempts
        base_delay: Base delay for exponential backoff
    """
    # Log the prompt
    logger.info(f"PROMPT: {prompt}")
    
    # Check cache if enabled
    if use_cache:
        cache = {}
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r') as f:
                    cache = json.load(f)
            except:
                logger.warning("Failed to load cache, starting with empty cache")
        
        if prompt in cache:
            logger.info(f"Cache hit: {prompt[:100]}...")
            return cache[prompt]
    

    client = OpenAI(
        api_key="********************",
        base_url="https://api.a4f.co/v1"
    )
    
    model = "provider-1/google/gemini-2.0-flash-lite-001"
    
    retry_count = 0
    last_error = None
    
    while retry_count <= max_retries:  # <= to allow for initial try
        try:
            # Wait if we're approaching rate limits
            rate_limiter.wait_if_needed()
            
            # Make the API call with increased timeout
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": prompt}
                ],
                timeout=120  # Increase timeout to 120 seconds
            )
            
            # Validate response structure
            if not response or not hasattr(response, 'choices') or not response.choices:
                raise Exception("Empty response from API")
            
            if not response.choices[0] or not hasattr(response.choices[0], 'message'):
                raise Exception("Invalid response structure from API")
                
            response_text = response.choices[0].message.content
            if response_text is None:
                raise Exception("Received empty response content from API")
            
            # Log success after retries if applicable
            if retry_count > 0:
                logger.info(f"Succeeded after {retry_count} retries")
            
            # Update cache if enabled
            if use_cache:
                try:
                    cache = {}
                    if os.path.exists(cache_file):
                        with open(cache_file, 'r') as f:
                            cache = json.load(f)
                    cache[prompt] = response_text
                    with open(cache_file, 'w') as f:
                        json.dump(cache, f)
                except Exception as e:
                    logger.error(f"Failed to save cache: {e}")
            
            return response_text
            
        except Exception as e:
            last_error = e
            error_msg = str(e)
            logger.error(f"Error on attempt {retry_count + 1}: {error_msg}")
            
            # Check if it's a rate limit error or timeout
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg or "504" in error_msg:
                if retry_count < max_retries:
                    # For timeouts, use longer backoff
                    if "504" in error_msg:
                        delay = get_backoff_time(retry_count, base_delay=5)  # Longer base delay for timeouts
                    else:
                        # Try to get delay from error message
                        delay = extract_retry_delay(error_msg)
                        # If no specific delay found, use exponential backoff
                        if delay is None:
                            delay = get_backoff_time(retry_count, base_delay)
                    
                    logger.warning(f"Rate limit or timeout hit, waiting {delay:.1f}s before retry {retry_count + 1}/{max_retries}")
                    time.sleep(delay)
                    retry_count += 1
                else:
                    break
            else:
                # For other errors, raise immediately
                raise
    
    # If we get here, we've exhausted our retries
    logger.error(f"Failed after {max_retries} retries. Last error: {last_error}")
    raise Exception(f"Failed after {max_retries} retries due to rate limiting. Last error: {last_error}")

# # Use Anthropic Claude 3.7 Sonnet Extended Thinking
# def call_llm(prompt, use_cache: bool = True):
#     from anthropic import Anthropic
#     client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", "your-api-key"))
#     response = client.messages.create(
#         model="claude-3-7-sonnet-20250219",
#         max_tokens=21000,
#         thinking={
#             "type": "enabled",
#             "budget_tokens": 20000
#         },
#         messages=[
#             {"role": "user", "content": prompt}
#         ]
#     )
#     return response.content[1].text

# # Use OpenAI o1
# def call_llm(prompt, use_cache: bool = True):    
#     from openai import OpenAI
#     client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", "your-api-key"))
#     r = client.chat.completions.create(
#         model="o1",
#         messages=[{"role": "user", "content": prompt}],
#         response_format={
#             "type": "text"
#         },
#         reasoning_effort="medium",
#         store=False
#     )
#     return r.choices[0].message.content

if __name__ == "__main__":
    test_prompt = "Hello, how are you? and which llm model are you using?"
    
    # First call - should hit the API
    print("Making call...")
    response1 = call_llm(test_prompt, use_cache=False)
    print(f"Response: {response1}")
    