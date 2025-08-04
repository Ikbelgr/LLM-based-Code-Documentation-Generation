#!/usr/bin/env python3

import os
import argparse
import subprocess
import json
import logging
import re
import tempfile
from openai import OpenAI, APIError
from collections import defaultdict
import statistics
import time
import random
from typing import Optional

# --- Configuration ---
# Metrics for evaluation with their weights (sum should be 1.0)
METRIC_WEIGHTS = {
    "Accuracy": 0.20,        # Core metric
    "Faithfulness": 0.20,    # Core metric
    "Completeness": 0.15,    # Core metric
    "Clarity": 0.10,         # Important but secondary
    "Coherence": 0.10,       # Important but secondary
    "Relevance": 0.10,       # Important but secondary
    "Code Example Quality": 0.05,    # Auxiliary metric
    "Mermaid Diagram Quality": 0.05,  # Auxiliary metric
    "Hallucination": 0.05    # Special handling with penalty multiplier
}

# Hallucination penalty multiplier (higher = more severe penalty)
HALLUCINATION_PENALTY = 2.0

# Chapter length thresholds (in words)
LENGTH_THRESHOLDS = {
    "short": 500,     # Less than 500 words
    "medium": 1500,   # 500-1500 words
    "long": 3000      # More than 1500 words
}

# Length weights (longer chapters get higher weight)
LENGTH_WEIGHTS = {
    "short": 0.8,
    "medium": 1.0,
    "long": 1.2
}

# Metrics for evaluation (add or remove as needed)
METRICS = [
    "Completeness",
    "Clarity",
    "Code Example Quality",
    "Mermaid Diagram Quality",
    "Coherence",
    "Faithfulness",
    "Hallucination", # Lower score = more hallucination
    "Accuracy",
    "Relevance"
]

# Models for multi-judge consensus
EVALUATION_MODELS = [
    "provider-3/gemini-2.5-pro-preview-05-06",
    "provider-3/gpt-4o-mini",
    "provider-3/deepseek-v3-0324",
    "provider-3/llama-3.3-70b"
]

# Content density thresholds (words per section)
DENSITY_THRESHOLDS = {
    "very_sparse": 50,    # Less than 50 words per section
    "sparse": 100,        # 50-100 words per section
    "balanced": 200,      # 100-200 words per section
    "dense": 300,         # 200-300 words per section
    "very_dense": 400     # More than 300 words per section
}

# Content density weights (balanced content gets highest weight)
DENSITY_WEIGHTS = {
    "very_sparse": 0.6,   # Too sparse
    "sparse": 0.7,        # Somewhat sparse
    "balanced": 1.0,      # Ideal density
    "dense": 0.9,         # Good density
    "very_dense": 0.8     # Slightly too dense
}

# Minimum required sections for proper evaluation
MIN_SECTIONS = 3

# Logging Setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Helper Functions ---

def run_command(command, cwd=None):
    """Runs a shell command and returns its output."""
    logging.info(f"Running command: {' '.join(command)}")

    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True, cwd=cwd)
        logging.info(f"Command output: {result.stdout[:200]}...")
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logging.error(f"Command failed: {' '.join(command)}")

        logging.error(f"Stderr: {e.stderr}")
        raise
    except Exception as e:
        logging.error(f"Error running command {' '.join(command)}: {e}")

        raise

def clone_repo(repo_url, clone_dir):
    """Clones the GitHub repository."""
    if os.path.exists(clone_dir):
        logging.warning(f"Clone directory {clone_dir} already exists. Skipping clone.")
        # Optional: Add logic to pull latest changes if needed
        # run_command(["git", "-C", clone_dir, "pull"])
        return
    logging.info(f"Cloning repository {repo_url} into {clone_dir}...")
    try:
        run_command(["git", "clone", repo_url, clone_dir])
        logging.info("Repository cloned successfully.")
    except Exception as e:
        logging.error(f"Failed to clone repository: {e}")
        raise

def find_doc_folders(output_dir, project_name_hint):
    """Finds documentation folders potentially related to the project."""
    folders = []
    try:
        for item in os.listdir(output_dir):
            item_path = os.path.join(output_dir, item)
            # Basic heuristic: check if folder name contains the project name hint
            # You might need a more robust way to identify relevant folders
            if os.path.isdir(item_path) and project_name_hint.lower() in item.lower():
                folders.append(item_path)
                logging.info(f"Found relevant documentation folder: {item_path}")
    except FileNotFoundError:
        logging.error(f"Output directory not found: {output_dir}")
        return []
    except Exception as e:
        logging.error(f"Error finding doc folders in {output_dir}: {e}")
        return []
    if not folders:
        logging.warning(f"No documentation folders found containing hint '{project_name_hint}' in {output_dir}")
    return folders

def read_file(filepath):
    """Reads content from a file."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logging.error(f"File not found: {filepath}")
        return None
    except Exception as e:
        logging.error(f"Error reading file {filepath}: {e}")
        return None

def get_code_context(repo_dir):
    """Reads all .py files from the repository to provide context."""
    code_context = ""
    logging.info(f"Reading code context from {repo_dir}...")
    try:
        for root, _, files in os.walk(repo_dir):
            # Ignore .git directory
            if ".git" in root:
                continue
            for file in files:
                # Focus on Python files for this example, adjust as needed
                if file.endswith(".py"):
                    filepath = os.path.join(root, file)
                    logging.debug(f"Reading code file: {filepath}")
                    content = read_file(filepath)
                    if content:
                        relative_path = os.path.relpath(filepath, repo_dir)
                        code_context += f"\n--- File: {relative_path} ---\n{content}\n"
    except Exception as e:
        logging.error(f"Error gathering code context from {repo_dir}: {e}")
        return "Error reading code context."
    
    if not code_context:
        logging.warning(f"No Python code files found in {repo_dir}")
        return "No Python code found in the repository."
    
    logging.info(f"Collected code context (Total length: {len(code_context)} chars)")
    # Consider truncating if context becomes too large for the LLM
    # max_context_len = 30000 # Example limit
    # if len(code_context) > max_context_len:
    #     logging.warning(f"Code context truncated to {max_context_len} characters.")
    #     code_context = code_context[:max_context_len] + "... [TRUNCATED]"
        
    return code_context

def build_evaluation_prompt(metric_list, code_context, doc_filename, doc_content):
    """Builds the prompt for the LLM evaluator."""
    metrics_str = ", ".join(metric_list)
    prompt = f"""
You are an expert software documentation evaluator with deep knowledge of technical writing and software development best practices. Your task is to evaluate the provided documentation chapter based on the following metrics: {metrics_str}.

Please evaluate the documentation against the provided source code context, considering both technical accuracy and documentation quality.

**Source Code Context:**
```
{code_context}
```

**Documentation Chapter Content (`{doc_filename}`):**
```markdown
{doc_content}
```

**Evaluation Task:**
For each metric below, provide a score from 1 (Poor) to 5 (Excellent) and a detailed justification for your score. Focus on specific examples from the documentation that support your evaluation. Output the results ONLY in JSON format like this example (do not include any other text before or after the JSON):
{{
  "Completeness": {{"score": <score_integer>, "justification": "<specific examples and reasoning>"}},
  "Clarity": {{"score": <score_integer>, "justification": "<specific examples and reasoning>"}},
  "Code Example Quality": {{"score": <score_integer_or_null>, "justification": "<specific examples or NA>"}},
  "Mermaid Diagram Quality": {{"score": <score_integer_or_null>, "justification": "<specific examples or NA>"}},
  "Coherence": {{"score": <score_integer>, "justification": "<specific examples and reasoning>"}},
  "Faithfulness": {{"score": <score_integer>, "justification": "<specific examples and reasoning>"}},
  "Hallucination": {{"score": <score_integer>, "justification": "<specific examples and reasoning>"}},
  "Accuracy": {{"score": <score_integer>, "justification": "<specific examples and reasoning>"}},
  "Relevance": {{"score": <score_integer>, "justification": "<specific examples and reasoning>"}}
}}

**Detailed Metric Definitions and Evaluation Criteria:**

1. **Completeness (1-5)**
   - 5: Covers all relevant aspects, includes necessary context, prerequisites, and edge cases
   - 3: Covers main functionality but misses some details or edge cases
   - 1: Major gaps in coverage, missing critical information
   - Consider: Does it cover all necessary aspects? Are there any obvious gaps?

2. **Clarity (1-5)**
   - 5: Crystal clear explanations, well-structured, uses appropriate technical language
   - 3: Generally understandable but some sections could be clearer
   - 1: Confusing, poorly organized, uses inappropriate technical language
   - Consider: Is the language appropriate for the target audience? Is the structure logical?

3. **Code Example Quality (1-5 or null)**
   - 5: Complete, working examples that demonstrate best practices
   - 3: Examples work but could be more comprehensive
   - 1: Incomplete or incorrect examples
   - null: No code examples present
   - Consider: Do examples follow best practices? Are they complete and runnable?

4. **Mermaid Diagram Quality (1-5 or null)**
   - 5: Clear, accurate diagrams that enhance understanding
   - 3: Helpful but could be more detailed
   - 1: Confusing or incorrect diagrams
   - null: No diagrams present
   - Consider: Do diagrams accurately represent the system? Are they clear and helpful?

5. **Coherence (1-5)**
   - 5: Flows logically, connects well with other chapters, maintains consistent style
   - 3: Generally coherent but some transitions could be smoother
   - 1: Disjointed, poor transitions, inconsistent style
   - Consider: Does it build on previous concepts? Does it lead naturally to next topics?

6. **Faithfulness (1-5)**
   - 5: Perfectly matches source code implementation and behavior
   - 3: Generally accurate but some minor discrepancies
   - 1: Significant discrepancies with source code
   - Consider: Does it accurately reflect the actual implementation?

7. **Hallucination (1-5)**
   - 5: No hallucinated content, everything is supported by source code
   - 3: Minor unsupported claims or assumptions
   - 1: Major unsupported claims or completely fabricated information
   - Consider: Are there any claims not supported by the source code?

8. **Accuracy (1-5)**
   - 5: All technical details, explanations, and examples are factually correct
   - 3: Mostly accurate with minor technical errors
   - 1: Significant technical errors or misconceptions
   - Consider: Are all technical details correct? Are explanations precise?

9. **Relevance (1-5)**
   - 5: Perfectly matches the chapter's intended topic and scope
   - 3: Generally relevant but some tangential content
   - 1: Mostly irrelevant to the chapter's topic
   - Consider: Does the content match the chapter's purpose? Is it appropriately scoped?

**Important Notes:**
- Provide specific examples from the documentation to support your scores
- Be thorough but concise in your justifications
- Consider the target audience and documentation purpose
- Compare documentation against the actual source code
- If a metric is not applicable (e.g., no code examples), use null for the score

Provide only the JSON output.
"""
    return prompt

def evaluate_with_llm(client, model, prompt, max_retries=5, base_delay=2):
    """Calls the LLM API with robust retry mechanism and returns the response content."""
    logging.info(f"Sending request to LLM (model: {model}). Prompt length: {len(prompt)} chars.")
    
    retry_count = 0
    last_error = None
    
    while retry_count <= max_retries:
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are an expert software documentation evaluator providing JSON output."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            logging.info(f"LLM response received successfully (Length: {len(content)} chars).")
            return content
            
        except APIError as e:
            last_error = e
            error_msg = str(e)
            
            # Check for specific error types
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                # Rate limit error
                delay = extract_retry_delay(error_msg) or get_backoff_time(retry_count, base_delay)
                logging.warning(f"Rate limit hit (attempt {retry_count + 1}/{max_retries}). Waiting {delay:.1f}s before retry.")
                time.sleep(delay)
                retry_count += 1
                continue
                
            elif "500" in error_msg or "503" in error_msg:
                # Server error
                delay = get_backoff_time(retry_count, base_delay)
                logging.warning(f"Server error (attempt {retry_count + 1}/{max_retries}). Waiting {delay:.1f}s before retry.")
                time.sleep(delay)
                retry_count += 1
                continue
                
            elif "400" in error_msg:
                # Bad request - don't retry
                logging.error(f"Bad request error: {error_msg}")
                return None
                
            else:
                # Other API errors
                delay = get_backoff_time(retry_count, base_delay)
                logging.warning(f"API error (attempt {retry_count + 1}/{max_retries}): {error_msg}")
                logging.warning(f"Waiting {delay:.1f}s before retry.")
                time.sleep(delay)
                retry_count += 1
                continue
                
        except Exception as e:
            last_error = e
            delay = get_backoff_time(retry_count, base_delay)
            logging.warning(f"Unexpected error (attempt {retry_count + 1}/{max_retries}): {str(e)}")
            logging.warning(f"Waiting {delay:.1f}s before retry.")
            time.sleep(delay)
            retry_count += 1
            continue
    
    # If we get here, we've exhausted all retries
    logging.error(f"Failed after {max_retries} retries. Last error: {str(last_error)}")
    return None

def extract_retry_delay(error_msg: str) -> Optional[float]:
    """Extract retry delay from error message with improved parsing."""
    try:
        # Common rate limit message patterns
        patterns = [
            r'retry after (\d+)',
            r'wait (\d+) seconds',
            r'rate limit exceeded.*?(\d+)',
            r'too many requests.*?(\d+)',
            r'quota exceeded.*?(\d+)',
            r'RESOURCE_EXHAUSTED.*?(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, error_msg.lower())
            if match:
                return float(match.group(1))
                
    except Exception as e:
        logging.warning(f"Error extracting retry delay: {e}")
    
    return None

def get_backoff_time(retry_count: int, base_delay: float = 2.0) -> float:
    """Calculate exponential backoff time with jitter."""
    # Exponential backoff: 2^retry * base_delay
    delay = (2 ** retry_count) * base_delay
    
    # Add jitter: ±25% of delay
    jitter = delay * 0.25
    delay = delay + random.uniform(-jitter, jitter)
    
    # Cap maximum delay at 60 seconds
    return min(delay, 60.0)

def analyze_content_density(content: str) -> tuple[float, str]:
    """Analyze content density and structure of the documentation."""
    # Split content into sections (headers and their content)
    sections = re.split(r'^#{1,6}\s+', content, flags=re.MULTILINE)
    sections = [s.strip() for s in sections if s.strip()]
    
    if len(sections) < MIN_SECTIONS:
        return 0.8, "sparse"  # Penalize very short documents
    
    # Calculate words per section
    words_per_section = [len(s.split()) for s in sections]
    avg_density = sum(words_per_section) / len(words_per_section)
    
    # Determine density category
    if avg_density < DENSITY_THRESHOLDS["very_sparse"]:
        return DENSITY_WEIGHTS["very_sparse"], "very_sparse"
    elif avg_density < DENSITY_THRESHOLDS["sparse"]:
        return DENSITY_WEIGHTS["sparse"], "sparse"
    elif avg_density < DENSITY_THRESHOLDS["balanced"]:
        return DENSITY_WEIGHTS["balanced"], "balanced"
    elif avg_density < DENSITY_THRESHOLDS["dense"]:
        return DENSITY_WEIGHTS["dense"], "dense"
    else:
        return DENSITY_WEIGHTS["very_dense"], "very_dense"

class WeightedScorer:
    """Handles weighted scoring of documentation evaluation metrics."""
    
    def __init__(self, metric_weights=METRIC_WEIGHTS, 
                 hallucination_penalty=HALLUCINATION_PENALTY,
                 density_thresholds=DENSITY_THRESHOLDS,
                 density_weights=DENSITY_WEIGHTS):
        self.metric_weights = metric_weights
        self.hallucination_penalty = hallucination_penalty
        self.density_thresholds = density_thresholds
        self.density_weights = density_weights
    
    def get_content_weight(self, content: str) -> float:
        """Calculate weight based on content density and structure."""
        density_weight, density_category = analyze_content_density(content)
        return density_weight
    
    def calculate_weighted_score(self, scores: dict, content: str) -> float:
        """Calculate weighted score considering all factors."""
        if not scores:
            return 0.0
            
        weighted_sum = 0.0
        total_weight = 0.0
        
        for metric, data in scores.items():
            if metric not in self.metric_weights:
                continue
                
            score = data.get('score')
            if score is None:
                continue
                
            # Normalize score to 0-1 range (assuming input is 1-5)
            normalized_score = (score - 1) / 4.0
            
            # Special handling for hallucination (invert score since lower is better)
            if metric == "Hallucination":
                normalized_score = 1.0 - normalized_score
                # Apply penalty multiplier
                normalized_score = normalized_score * self.hallucination_penalty
            
            weight = self.metric_weights[metric]
            weighted_sum += normalized_score * weight
            total_weight += weight
        
        if total_weight == 0:
            return 0.0
            
        # Get content density weight
        content_weight = self.get_content_weight(content)
        
        # Calculate final score
        base_score = weighted_sum / total_weight
        final_score = base_score * content_weight
        
        # Convert back to 1-5 scale
        return 1 + (final_score * 4)

def evaluate_with_multiple_judges(client, model_list, prompt, max_retries=5, base_delay=2):
    """Evaluate using multiple LLM judges and return consensus scores."""
    all_scores = []
    
    for model in model_list:
        try:
            response = evaluate_with_llm(client, model, prompt, max_retries, base_delay)
            if response:
                scores = parse_llm_response(response, METRICS)
                if scores:
                    all_scores.append(scores)
        except Exception as e:
            logging.warning(f"Failed to get evaluation from model {model}: {str(e)}")
            continue
    
    if not all_scores:
        return None
        
    # Calculate consensus scores
    consensus_scores = {}
    for metric in METRICS:
        metric_scores = []
        metric_justifications = []
        
        for score_dict in all_scores:
            if metric in score_dict and score_dict[metric]['score'] is not None:
                metric_scores.append(score_dict[metric]['score'])
                metric_justifications.append(score_dict[metric]['justification'])
        
        if metric_scores:
            # Calculate average score without rounding
            avg_score = sum(metric_scores) / len(metric_scores)
            
            # Combine justifications
            combined_justification = " | ".join(metric_justifications)
            
            consensus_scores[metric] = {
                "score": avg_score,  # Keep decimal precision
                "justification": combined_justification,
                "raw_scores": metric_scores  # Keep raw scores for analysis
            }
        else:
            consensus_scores[metric] = {
                "score": None,
                "justification": "No valid scores from any judge",
                "raw_scores": []
            }
    
    return consensus_scores

def evaluate_chapter_with_retry(client, model_list, code_context, md_file, doc_content, max_retries=5):
    """Evaluate a single chapter with retry mechanism using multiple judges."""
    prompt = build_evaluation_prompt(METRICS, code_context, md_file, doc_content)
    
    for attempt in range(max_retries):
        try:
            scores = evaluate_with_multiple_judges(client, model_list, prompt)
            if scores:
                return scores
                
            # If we get here, evaluation failed
            if attempt < max_retries - 1:
                delay = get_backoff_time(attempt)
                logging.warning(f"Evaluation failed for {md_file} (attempt {attempt + 1}/{max_retries}). Retrying in {delay:.1f}s...")
                time.sleep(delay)
            else:
                logging.error(f"Failed to evaluate {md_file} after {max_retries} attempts.")
                return None
                
        except Exception as e:
            if attempt < max_retries - 1:
                delay = get_backoff_time(attempt)
                logging.warning(f"Error evaluating {md_file} (attempt {attempt + 1}/{max_retries}): {str(e)}")
                logging.warning(f"Retrying in {delay:.1f}s...")
                time.sleep(delay)
            else:
                logging.error(f"Failed to evaluate {md_file} after {max_retries} attempts. Last error: {str(e)}")
                return None
    
    return None

def parse_llm_response(response_text, metrics):
    """Parses the JSON response from the LLM."""
    if not response_text:
        return None
    try:
        # Clean potential markdown code block fences
        if response_text.strip().startswith("```json"):
            response_text = response_text.strip()[7:-3].strip()
        elif response_text.strip().startswith("```"):
             response_text = response_text.strip()[3:-3].strip()
             
        data = json.loads(response_text)
        
        # Validate structure
        parsed_scores = {}
        for metric in metrics:
            if metric in data and isinstance(data[metric], dict) and 'score' in data[metric]:
                 # Allow score to be None (for N/A cases like diagrams/code examples)
                score = data[metric]['score']
                if score is not None and not isinstance(score, int):
                    logging.warning(f"Invalid score type for {metric}: {score}. Setting to None.")
                    score = None
                elif isinstance(score, int) and not (1 <= score <= 5):
                    logging.warning(f"Score out of range for {metric}: {score}. Clamping to 1-5.")
                    score = max(1, min(5, score))
                    
                parsed_scores[metric] = {
                    "score": score,
                    "justification": data[metric].get('justification', 'N/A')
                }
            else:
                logging.warning(f"Metric '{metric}' missing or invalid in LLM response: {data.get(metric)}")
                parsed_scores[metric] = {"score": None, "justification": "Error parsing response"}
                
        return parsed_scores
    except json.JSONDecodeError as e:
        logging.error(f"Failed to parse LLM JSON response: {e}")
        logging.error(f"Raw response: {response_text}")
        return None
    except Exception as e:
        logging.error(f"Error processing LLM response: {e}")
        logging.error(f"Raw response: {response_text}")
        return None

def generate_markdown_report(results, report_file):
    """Generates a Markdown report from the evaluation results."""
    logging.info(f"Generating Markdown report: {report_file}")
    report_content = "# Documentation Evaluation Report\n\n"
    report_content += "This report summarizes the automated evaluation of generated documentation sets against the source code using multiple LLM judges.\n\n"

    # Initialize weighted scorer
    scorer = WeightedScorer()

    # --- Overall Summary Table ---
    report_content += "## Overall Scores Summary\n\n"
    # Update header to indicate decimal scores
    report_content += "| Documentation Set | Weighted Score | Avg. Raw Score | Avg. Length Weight | Avg. Completeness | Avg. Clarity | Avg. Code Quality | Avg. Mermaid Quality | Avg. Coherence | Avg. Faithfulness | Avg. Hallucination | Avg. Accuracy | Avg. Relevance |\n"
    report_content += "|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"

    # Calculate overall averages for the table (using consensus raw scores)
    summary_data = []
    for doc_set_path, data in results.items():
        doc_set_name = os.path.basename(doc_set_path)
        all_consensus_raw_scores = defaultdict(list)
        weighted_scores = []
        length_weights_list = []
        valid_chapters = 0

        for chapter_filename, chapter_data in data['chapters'].items():
            if not chapter_data or not chapter_data.get('individual_evaluations'):
                continue

            chapter_path = os.path.join(doc_set_path, chapter_filename)
            chapter_content = read_file(chapter_path)
            if not chapter_content:
                continue

            valid_chapters += 1
            individual_evals = chapter_data['individual_evaluations']

            # Calculate chapter-level consensus scores for weighted score calculation
            chapter_consensus_scores = {}
            metric_raw_scores_collector = defaultdict(list)
            for eval in individual_evals:
                for metric, score_data in eval['scores'].items():
                    if score_data and score_data.get('score') is not None:
                        metric_raw_scores_collector[metric].append(score_data['score'])

            for metric in METRICS:
                if metric_raw_scores_collector[metric]:
                    # Keep decimal precision in consensus scores
                    chapter_consensus_scores[metric] = {"score": statistics.mean(metric_raw_scores_collector[metric])}
                else:
                    chapter_consensus_scores[metric] = {"score": None}

            # Calculate weighted score for the chapter (already handles decimal scores)
            weighted_score = scorer.calculate_weighted_score(chapter_consensus_scores, chapter_content)
            weighted_scores.append(weighted_score)

            length_weight = scorer.get_content_weight(chapter_content)
            length_weights_list.append(length_weight)

            # Collect consensus raw scores for overall average calculation
            for metric in METRICS:
                raw_scores_for_metric = [e['scores'][metric]['score'] for e in individual_evals if e['scores'].get(metric) and e['scores'][metric].get('score') is not None]
                if raw_scores_for_metric:
                    # Keep decimal precision in averages
                    all_consensus_raw_scores[metric].append(statistics.mean(raw_scores_for_metric))

        if not valid_chapters:
            avg_weighted = "N/A"
            avg_raw_overall = "N/A"
            avg_length_weight = "N/A"
            avg_metrics = {m: "N/A" for m in METRIC_WEIGHTS.keys()}
        else:
            # Format with 2 decimal places for readability
            avg_weighted = f"{statistics.mean(weighted_scores):.2f}" if weighted_scores else "N/A"
            avg_length_weight = f"{statistics.mean(length_weights_list):.2f}" if length_weights_list else "N/A"

            avg_metrics = {}
            raw_scores_for_avg_raw = []
            for m in METRICS:
                m_scores_across_chapters = all_consensus_raw_scores.get(m, [])
                # Format with 2 decimal places for readability
                avg_metrics[m] = f"{statistics.mean(m_scores_across_chapters):.2f}" if m_scores_across_chapters else "N/A"
                raw_scores_for_avg_raw.extend(m_scores_across_chapters)

            avg_raw_overall = f"{statistics.mean(raw_scores_for_avg_raw):.2f}" if raw_scores_for_avg_raw else "N/A"

        summary_data.append({
            "name": doc_set_name,
            "avg_weighted": avg_weighted,
            "avg_raw": avg_raw_overall,
            "avg_length_weight": avg_length_weight,
            "avg_metrics": avg_metrics
        })

    # Sort summary table by weighted average score (handle N/A values)
    summary_data.sort(key=lambda x: float(x['avg_weighted']) if x['avg_weighted'] != "N/A" else -1, reverse=True)

    for item in summary_data:
        report_content += f"| {item['name']} | {item['avg_weighted']} | {item['avg_raw']} | {item['avg_length_weight']} | {item['avg_metrics'].get('Completeness', 'N/A')} | {item['avg_metrics'].get('Clarity', 'N/A')} | {item['avg_metrics'].get('Code Example Quality', 'N/A')} | {item['avg_metrics'].get('Mermaid Diagram Quality', 'N/A')} | {item['avg_metrics'].get('Coherence', 'N/A')} | {item['avg_metrics'].get('Faithfulness', 'N/A')} | {item['avg_metrics'].get('Hallucination', 'N/A')} | {item['avg_metrics'].get('Accuracy', 'N/A')} | {item['avg_metrics'].get('Relevance', 'N/A')} |\n"

    # Update note about scoring to reflect decimal scores
    report_content += "\n*Note: All scores are shown with 2 decimal places for precision. Hallucination score: 1.00=High Hallucination, 5.00=No Hallucination. N/A indicates no valid score could be obtained.*\n"
    report_content += "\n*Scoring System:*\n"
    report_content += "- Weighted Score: Considers metric importance and chapter length, based on the average raw scores from judges.\n"
    report_content += "- Avg. Raw Score: Simple average of all metric scores across all evaluated chapters and judges.\n"
    report_content += "- Avg. Length Weight: Average weight applied based on content density/structure (higher is better).\n\n"
    report_content += "*Metric Weights:*\n"
    for metric, weight in METRIC_WEIGHTS.items():
        report_content += f"- {metric}: {weight*100:.0f}%\n"

    # --- Detailed Results per Documentation Set ---
    report_content += "\n## Detailed Evaluation Results\n"

    for doc_set_path, data in results.items():
        doc_set_name = os.path.basename(doc_set_path)
        report_content += f"\n### Documentation Set: `{doc_set_name}`\n\n"

        # Check if the evaluation results contain the new structure
        chapters_data = data.get('chapters', {})

        if not chapters_data:
            report_content += "No Markdown chapters found or processed for this set.\n"
            continue

        # Updated table header to show individual judge scores in a renamed column
        report_content += "| Chapter | Word Count | Length Weight | Weighted Score | Avg. Raw Score | Metric | Individual Judge Raw Scores | Justification |\n"
        report_content += "|---|---|---|---|---|---|---|---|\n"

        num_evaluated_chapters = 0
        for chapter_filename, chapter_data in sorted(chapters_data.items()):
            # Check if the evaluation was successful and contains individual evaluations
            if not chapter_data or not chapter_data.get('individual_evaluations'):
                report_content += f"| {chapter_filename} | - | - | - | - | - | *Evaluation failed or skipped* | - |\n"
                continue

            # Get chapter content for length weighting
            chapter_path = os.path.join(doc_set_path, chapter_filename)
            chapter_content = read_file(chapter_path)
            if not chapter_content:
                 report_content += f"| {chapter_filename} | - | - | - | - | - | *Failed to read chapter content* | - |\n"
                 continue

            num_evaluated_chapters += 1
            word_count = len(chapter_content.split())
            length_weight = scorer.get_content_weight(chapter_content)

            individual_evals = chapter_data['individual_evaluations']

            # Calculate chapter-level consensus scores for the header row
            chapter_consensus_raw_scores = {}
            metric_raw_scores_collector = defaultdict(list)
            for eval in individual_evals:
                for metric, score_data in eval['scores'].items():
                    if score_data and score_data.get('score') is not None:
                        metric_raw_scores_collector[metric].append(score_data['score'])

            for metric in METRICS: # Use METRICS order
                if metric_raw_scores_collector[metric]:
                    chapter_consensus_raw_scores[metric] = {"score": statistics.mean(metric_raw_scores_collector[metric])} # Use mean for weighted calc
                else:
                    chapter_consensus_raw_scores[metric] = {"score": None}

            weighted_score = scorer.calculate_weighted_score(chapter_consensus_raw_scores, chapter_content)

            raw_scores_for_avg_raw_chapter = [score for scores_list in metric_raw_scores_collector.values() for score in scores_list]
            avg_raw_chapter = f"{statistics.mean(raw_scores_for_avg_raw_chapter):.2f}" if raw_scores_for_avg_raw_chapter else "N/A"


            first_metric = True
            for metric in METRICS: # Iterate through metrics in a defined order
                 # Collect scores and justifications for this metric from all judges
                 scores_for_metric = []
                 justifications_for_metric = []
                 for eval in individual_evals:
                      if metric in eval['scores'] and eval['scores'][metric] and eval['scores'][metric].get('score') is not None:
                           scores_for_metric.append(f"{os.path.basename(eval['model'])}: {eval['scores'][metric]['score']}")
                           # Fix: Use a raw string for the replacement pattern and handle escaping separately
                           justification = eval['scores'][metric].get('justification', 'N/A')
                           justification = justification.replace('|', '\\|').replace('\n', ' ')
                           justifications_for_metric.append(f"**{os.path.basename(eval['model'])}:** {justification}")
                      elif metric in eval['scores'] and eval['scores'][metric] and eval['scores'][metric].get('score') is None:
                           scores_for_metric.append(f"{os.path.basename(eval['model'])}: N/A")
                           justification = eval['scores'][metric].get('justification', 'N/A')
                           justification = justification.replace('|', '\\|').replace('\n', ' ')
                           justifications_for_metric.append(f"**{os.path.basename(eval['model'])}:** {justification}")
                      else:
                           scores_for_metric.append(f"{os.path.basename(eval['model'])}: Error")
                           justifications_for_metric.append(f"**{os.path.basename(eval['model'])}:** Error parsing response")


                 judge_scores_str = ", ".join(scores_for_metric)
                 combined_justification_str = "<br>".join(justifications_for_metric)

                 if first_metric:
                     report_content += f"| {chapter_filename} | {word_count} | {length_weight:.2f} | {weighted_score:.2f} | {avg_raw_chapter} | {metric} | {judge_scores_str} | {combined_justification_str} |\n"
                     first_metric = False
                 else:
                     report_content += f"| | | | | | {metric} | {judge_scores_str} | {combined_justification_str} |\n"


        if num_evaluated_chapters == 0:
            report_content += f"| *No chapters evaluated successfully* | - | - | - | - | - | - | - |\n"


    # --- Write Report File ---
    try:
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        logging.info(f"Markdown report successfully generated: {report_file}")
    except Exception as e:
        logging.error(f"Failed to write report file {report_file}: {e}")

# --- Main Execution ---

def main():
    parser = argparse.ArgumentParser(description="Evaluate generated documentation using an LLM judge.")
    parser.add_argument("repo_url", help="URL of the GitHub repository to evaluate against.")
    parser.add_argument("output_dir", help="Path to the directory containing the generated documentation folders.")
    parser.add_argument("report_file", help="Path to save the output Markdown report.")
    # Removed API key, base URL, and model args - they are now hardcoded below
    parser.add_argument("--project-hint", help="Substring to identify relevant documentation folders (e.g., project name).", default=None)
    parser.add_argument("--max-chapters", type=int, help="Maximum number of chapters to evaluate per doc set (for testing).", default=None)

    args = parser.parse_args()

    # --- LLM Configuration (Hardcoded as requested) ---
    # IMPORTANT: Replace "YOUR_API_KEY_HERE" with your actual API key!
    # It is strongly recommended NOT to hardcode keys in production or shared code.
    api_key = "ddc-a4f-5b9d8e874a47430fac839e921332d64e" 
    api_base_url = "https://api.a4f.co/v1" # As specified by user
    model_name = "provider-4/gemini-2.5-flash-preview-04-17" # As specified by user

    if api_key == "YOUR_API_KEY_HERE" or not api_key:
        logging.error("API key not set in the script. Please edit the script and replace 'YOUR_API_KEY_HERE' with your actual key.")
        return
    # ----------------------------------------------------

    # Determine project name hint from repo URL if not provided
    project_hint = args.project_hint
    if not project_hint:
        try:
            project_hint = args.repo_url.split('/')[-1].replace('.git', '')
            logging.info(f"Using project hint derived from repo URL: {project_hint}")
        except Exception:
            logging.error("Could not derive project hint from repo URL. Please provide one using --project-hint.")
            return
            
    # Use a temporary directory for cloning
    with tempfile.TemporaryDirectory() as temp_dir:
        repo_clone_dir = os.path.join(temp_dir, "repo_code")

        try:
            # 1. Clone Repo
            clone_repo(args.repo_url, repo_clone_dir)

            # 2. Get Code Context (Read all .py files)
            code_context = get_code_context(repo_clone_dir)
            if not code_context or code_context.startswith("Error"):
                 logging.error("Failed to get code context. Aborting.")
                 return
                 
            # 3. Initialize OpenAI Client
            try:
                client = OpenAI(
                    api_key=api_key,
                    base_url=api_base_url
                )
                logging.info(f"OpenAI client initialized for multiple models at {api_base_url}")
            except Exception as e:
                logging.error(f"Failed to initialize OpenAI client: {e}")
                return

            # 4. Find Documentation Folders
            doc_folders = find_doc_folders(args.output_dir, project_hint)
            if not doc_folders:
                logging.error(f"No relevant documentation folders found in {args.output_dir} for hint '{project_hint}'. Aborting.")
                return

            # 5. Evaluate Each Documentation Set
            evaluation_results = {}
            for doc_folder_path in doc_folders:
                doc_set_name = os.path.basename(doc_folder_path)
                logging.info(f"--- Evaluating Documentation Set: {doc_set_name} ---")
                evaluation_results[doc_folder_path] = {"chapters": {}}
                
                chapters_evaluated = 0
                failed_chapters = []
                
                try:
                    markdown_files = sorted([f for f in os.listdir(doc_folder_path) if f.endswith(".md") and f != "index.md"])
                except Exception as e:
                    logging.error(f"Could not list files in {doc_folder_path}: {e}")
                    continue
                    
                if not markdown_files:
                    logging.warning(f"No Markdown chapter files found in {doc_folder_path}")
                    continue

                for md_file in markdown_files:
                    if args.max_chapters is not None and chapters_evaluated >= args.max_chapters:
                        logging.info(f"Reached max chapters limit ({args.max_chapters}) for {doc_set_name}. Skipping remaining chapters.")
                        break
                        
                    md_filepath = os.path.join(doc_folder_path, md_file)
                    logging.info(f"Evaluating chapter: {md_file}")
                    doc_content = read_file(md_filepath)

                    if doc_content is None:
                        evaluation_results[doc_folder_path]["chapters"][md_file] = {
                            "scores": None, 
                            "error": "Failed to read file"
                        }
                        failed_chapters.append(md_file)
                        continue

                    # Use the new multi-judge retry mechanism
                    scores = evaluate_chapter_with_retry(client, EVALUATION_MODELS, code_context, md_file, doc_content)
                    
                    if scores:
                        evaluation_results[doc_folder_path]["chapters"][md_file] = {"scores": scores}
                        chapters_evaluated += 1
                    else:
                        evaluation_results[doc_folder_path]["chapters"][md_file] = {
                            "scores": None,
                            "error": "Evaluation failed after all retries"
                        }
                        failed_chapters.append(md_file)

                # Log summary for this documentation set
                if failed_chapters:
                    logging.warning(f"Failed to evaluate {len(failed_chapters)} chapters in {doc_set_name}:")
                    for failed in failed_chapters:
                        logging.warning(f"  - {failed}")
                logging.info(f"Successfully evaluated {chapters_evaluated} chapters in {doc_set_name}")

        except Exception as e:
            logging.error(f"An unexpected error occurred during evaluation: {e}", exc_info=True)
            if evaluation_results:
                logging.warning("Attempting to generate report with partial results...")
            else:
                return

        # 6. Generate Report
        generate_markdown_report(evaluation_results, args.report_file)
        logging.info("Evaluation process completed.")

if __name__ == "__main__":
    main()


