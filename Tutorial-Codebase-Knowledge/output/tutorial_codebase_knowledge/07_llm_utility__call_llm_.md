# Chapter 7: LLM Utility (call_llm)

Welcome to the final chapter exploring the components of our **Tutorial-Codebase-Knowledge** project! In [Chapter 6: Chapter Writing (WriteChapters Node)](06_chapter_writing__writechapters_node_.md), we saw how the `WriteChapters` node acts like a team of AI writers, generating detailed explanations for each concept using a Large Language Model (LLM).

But how exactly does `WriteChapters`, or other nodes like [Chapter 4: Abstraction Identification (IdentifyAbstractions Node)](04_abstraction_identification__identifyabstractions_node_.md) and [Chapter 5: Relationship Analysis (AnalyzeRelationships Node)](05_relationship_analysis__analyzerelationships_node_.md), actually *talk* to the AI? Sending requests to external AI services involves handling API keys, formatting requests, parsing responses, and dealing with potential errors. Doing this repeatedly in every node would be messy and inefficient.

## The Challenge: Talking to the AI Brain

Imagine you have several different departments in a company (our Nodes) that all need to consult with a very busy, expensive external expert (the LLM).

*   Each department might need to provide slightly different background information (the prompt).
*   They all need the expert's contact details and the secret password (API key).
*   They need to record what they asked and what the expert said (logging).
*   Maybe two departments ask the *exact same question* close together. It would be wasteful for the expert to figure out the answer twice (caching).

How can we streamline this? We need a central point of contact, a liaison who handles all the communication details.

**Use Case:** The `IdentifyAbstractions` node needs to send a large chunk of code and ask the LLM, "What are the main ideas here?". The `WriteChapters` node needs to send concept details, code snippets, and previous chapter summaries, asking, "Write a tutorial chapter about this concept." Both need to communicate with an external LLM API, but the setup and potential features (like caching) should be shared.

## The Solution: `call_llm` - The AI Liaison

This is where the **`call_llm` utility function** comes in. It's not a Node in the PocketFlow workflow itself, but rather a helper function located in `utils/call_llm.py`.

**Analogy:** Think of `call_llm` as the dedicated **AI Liaison Officer** for our project. Any Node that needs to talk to the external AI expert (the LLM) doesn't call the expert directly. Instead, they go through the Liaison Officer (`call_llm`).

The Liaison Officer handles all the tricky parts:
*   Knowing the expert's contact details and password (API key, model endpoint).
*   Formatting the request correctly.
*   Keeping a log of all conversations (logging).
*   Remembering previous questions and answers to save time (caching).
*   Returning the expert's answer in a simple format.

## How to Use `call_llm`

Nodes like `IdentifyAbstractions` or `WriteChapters` use `call_llm` in a very straightforward way. They simply import the function and call it with the question they want to ask the AI.

*   **Input:** A `prompt` (string) containing the question and all necessary context for the LLM.
*   **Output:** The `response` (string) received from the LLM.

Here's a simplified example of how `IdentifyAbstractions` might use it:

```python
# --- Simplified example inside a Node's exec method ---
from utils.call_llm import call_llm # Import the liaison function

# ... prepare context and build the prompt ...
prompt = f"""
Analyze this code:
{code_context}

What are the main abstractions? Format as YAML: ...
"""

print("Asking the AI expert via our Liaison Officer...")
# Just give the prompt to call_llm
response_text = call_llm(prompt)
print("Got the answer back!")

# ... now process the response_text (e.g., parse YAML) ...
```
It's simple! The Node focuses on *what* to ask (creating the `prompt`), and `call_llm` handles *how* to ask it.

## Under the Hood: How the Liaison Works

Let's peek inside `utils/call_llm.py` to see how our AI Liaison operates.

**1. The Basic Flow**

When a Node calls `call_llm(prompt)`:

1.  **Log the Question:** It records the incoming `prompt` in a log file for debugging and tracking.
2.  **Check the Memory (Cache):** It checks if it has been asked this *exact same question* recently. If yes, it retrieves the saved answer and returns it immediately, saving time and cost.
3.  **Contact the Expert (API Call):** If it's a new question (not in the cache), it connects to the configured LLM service (like Google Gemini), sends the prompt, and gets the response.
4.  **Log the Answer:** It records the `response` received from the LLM in the log file.
5.  **Memorize (Update Cache):** It saves the new question and its answer in the cache for future use.
6.  **Return the Answer:** It gives the response string back to the Node that called it.

**Diagram:**

```mermaid
sequenceDiagram
    participant Node as Calling Node
    participant CL as call_llm Utility
    participant Cache as Cache File (llm_cache.json)
    participant API as External LLM API
    participant Log as Log File (logs/...)

    Node->>CL: call_llm(prompt)
    CL->>Log: Log prompt
    CL->>Cache: Load cache
    alt Prompt found in cache?
        Cache-->>CL: Return cached_response
        CL->>Log: Log cached_response
        CL-->>Node: cached_response
    else Prompt not in cache
        CL->>API: Send prompt
        API-->>CL: Return llm_response
        CL->>Log: Log llm_response
        CL->>Cache: Load cache (to avoid overwrite)
        CL->>Cache: Save prompt: llm_response
        CL-->>Node: llm_response
    end
```

**2. Key Code Snippets**

Let's look at some parts of the `utils/call_llm.py` file:

*   **Logging Setup:** Records prompts and responses.

    ```python
    # --- Simplified from utils/call_llm.py ---
    import logging
    import os
    from datetime import datetime

    log_directory = os.getenv("LOG_DIR", "logs") # Configurable log folder
    os.makedirs(log_directory, exist_ok=True)
    log_file = os.path.join(log_directory, f"llm_calls_{datetime.now().strftime('%Y%m%d')}.log")

    logger = logging.getLogger("llm_logger") # Create a logger instance
    # ... (logger configuration: level, handler, formatter) ...

    def call_llm(prompt: str, use_cache: bool = True) -> str:
        logger.info(f"PROMPT: {prompt}") # Log the incoming question
        # ... rest of the function ...
        logger.info(f"RESPONSE: {response_text}") # Log the answer
        return response_text
    ```
    *This sets up a dedicated log file to keep track of all communication with the LLM.*

*   **Caching Logic:** Avoids asking the same question twice.

    ```python
    # --- Simplified from utils/call_llm.py ---
    import json

    cache_file = "llm_cache.json" # File to store previous Q&As

    def call_llm(prompt: str, use_cache: bool = True) -> str:
        # ... logging ...
        if use_cache:
            cache = {}
            if os.path.exists(cache_file):
                # Load previous Q&As from the file
                try:
                    with open(cache_file, 'r') as f: cache = json.load(f)
                except: logger.warning("Failed to load cache")

            if prompt in cache: # Have we seen this exact prompt before?
                logger.info("Cache hit!")
                return cache[prompt] # Return the saved answer directly

        # ... (If not in cache, call the API) ...
        response_text = # ... get response from LLM API ...

        if use_cache:
            # Load cache again (in case another process updated it)
            cache = {}
            if os.path.exists(cache_file):
                 try:
                     with open(cache_file, 'r') as f: cache = json.load(f)
                 except: pass
            cache[prompt] = response_text # Save the new Q&A
            try:
                with open(cache_file, 'w') as f: json.dump(cache, f) # Write back to file
            except Exception as e: logger.error(f"Failed to save cache: {e}")

        # ... logging response ...
        return response_text
    ```
    *This code checks a file (`llm_cache.json`) for the question (`prompt`). If found, it returns the saved answer. Otherwise, after getting the answer from the AI, it saves the new question-answer pair to the file.*

*   **API Call Logic (Google Gemini Example):** Handles the actual communication.

    ```python
    # --- Simplified from utils/call_llm.py ---
    from google import genai # Google's library

    def call_llm(prompt: str, use_cache: bool = True) -> str:
        # ... logging and cache check ...

        # If not cached, call the API:
        client = genai.Client(
            vertexai=True, # Use Google Cloud Vertex AI
            project=os.getenv("GEMINI_PROJECT_ID", "your-project-id"), # Get config from environment
            location=os.getenv("GEMINI_LOCATION", "us-central1")
        )
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-pro-exp-03-25") # Get model from environment

        response = client.models.generate_content( # Send the prompt
            model=model,
            contents=[prompt]
        )
        response_text = response.text # Get the text answer

        # ... cache update and logging ...
        return response_text
    ```
    *This part shows how `call_llm` uses the `google-generativeai` library to connect to the Gemini service, using configuration details (like project ID and model name) loaded from environment variables. Similar code (commented out in the actual file) exists for other providers like Anthropic or OpenAI.*

**3. Configuration**

Notice the use of `os.getenv(...)`. This means you configure `call_llm` by setting environment variables *before* running the main script. This keeps sensitive information like API keys out of the code itself. You'd need to set variables like:
*   `GEMINI_PROJECT_ID`: Your Google Cloud project ID.
*   `GEMINI_LOCATION`: The Google Cloud region (e.g., `us-central1`).
*   `GEMINI_MODEL`: The specific AI model to use.
*   (Or corresponding variables for other providers like `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` if you modify the code to use them).

## Why is this Utility Important?

*   **Centralization:** All AI communication logic is in one place, making it easier to manage and update. If we want to switch AI providers, we only need to change `call_llm.py`.
*   **Consistency:** Ensures all AI calls are made the same way, with consistent logging and caching.
*   **Simplicity for Nodes:** Nodes like [Chapter 4: Abstraction Identification (IdentifyAbstractions Node)](04_abstraction_identification__identifyabstractions_node_.md), [Chapter 5: Relationship Analysis (AnalyzeRelationships Node)](05_relationship_analysis__analyzerelationships_node_.md), and [Chapter 6: Chapter Writing (WriteChapters Node)](06_chapter_writing__writechapters_node_.md) don't need to worry about the complex details of API calls, caching, or logging. They just focus on formulating their questions (`prompts`).
*   **Efficiency:** Caching saves redundant API calls, reducing costs and speeding up repeated runs with the same inputs.
*   **Debugging:** Centralized logging makes it easy to see exactly what was asked and answered during a run.

## Conclusion

The `call_llm` utility function acts as the central nervous system for AI interaction in our `Tutorial-Codebase-Knowledge` project. It's the dedicated liaison that handles the complexities of communicating with external Large Language Models, providing essential features like configuration management, logging, and caching. By abstracting away these details, `call_llm` allows our different analysis and generation Nodes to seamlessly leverage the power of AI without getting bogged down in the communication mechanics.

This concludes our tour of the main components of the project! We've seen how the workflow is orchestrated, how code is fetched, analyzed for concepts and relationships, ordered, written into chapters, and finally assembled, with the `call_llm` utility powering the AI steps throughout. We hope this gives you a solid foundation for understanding how the project works.

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)