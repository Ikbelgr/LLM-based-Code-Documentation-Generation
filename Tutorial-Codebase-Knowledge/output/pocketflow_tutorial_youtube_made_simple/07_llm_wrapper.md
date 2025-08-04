# Chapter 7: LLM Wrapper

Welcome back! In the previous chapter, [YouTube Processor](06_youtube_processor.md), we saw how our application fetches the raw material – the video's title, thumbnail, and most importantly, its transcript. Now that we have the text content of the video, the core task of this project is to analyze and simplify it using the power of a Large Language Model (LLM).

But how does our application talk to an LLM? How does it send the transcript and ask questions, and how does it receive the AI's generated topics and answers? This is where the **LLM Wrapper** comes in.

## What Problem Does it Solve?

Imagine you need to send a letter to someone far away. You don't need to know *how* the postal service works internally – how the mail is sorted, transported by trucks or planes, and delivered. You just need to know how to write the address on the envelope, put on a stamp, and drop it in a mailbox. The postal service is the "wrapper" around the complex process of getting your letter delivered.

Interacting with LLM APIs (like those for GPT, Claude, etc.) is similar. Each provider might have slightly different ways of sending prompts, different parameters (like `max_tokens`, `temperature`), different authentication methods (API keys), and different ways of formatting the response. If every part of our application that needed to use an LLM had to handle all these details directly, the code would become messy and hard to manage. Changing from one LLM provider to another would require changing code in many places.

The **LLM Wrapper** solves this by acting as a simple, consistent interface for talking to the AI. It hides the complexity of the specific LLM provider behind a single function call. Your application code just needs to prepare the message (the prompt) and give it to the wrapper, and the wrapper handles sending it to the AI and returning the response.

Think of the LLM Wrapper as the designated "AI Communicator" for your application.

```mermaid
sequenceDiagram
    participant App as Application Code (e.g., Node)
    participant LLMWrapper as LLM Wrapper (call_llm function)
    participant LLMAPIService as LLM API Service (e.g., Anthropic)

    App->>LLMWrapper: Call wrapper with prompt
    LLMWrapper->>LLMWrapper: Add API key, set parameters, format request
    LLMWrapper->>LLMAPIService: Send request to API endpoint
    LLMAPIService->>LLMAPIService: Process prompt, generate response
    LLMAPIService-->>LLMWrapper: Send response back
    LLMWrapper->>LLMWrapper: Extract text from response
    LLMWrapper-->>App: Return AI's text response
```

The application code (the [Node](04_node.md)) only interacts with the `LLM Wrapper`. The `LLM Wrapper` handles the complex communication with the actual `LLM API Service`.

## What is the LLM Wrapper in Our Project?

In our `PocketFlow-Tutorial-Youtube-Made-Simple` project, the LLM Wrapper is a simple Python function located in `utils\call_llm.py`. This function is named `call_llm`.

Its purpose is singular:
*   Take a text string representing the prompt (your request to the AI) as input.
*   Send this prompt to the configured LLM service.
*   Receive the AI's response.
*   Extract the main text content from the response.
*   Return the AI's text response as a simple string.

## How Our Nodes Use the LLM Wrapper

The [Nodes](04_node.md) in our [Flow](03_flow.md) that require AI processing use the `call_llm` function. These are:

1.  `ExtractTopicsAndQuestions` [Node](04_node.md): This Node takes the video transcript and title and asks the LLM to identify key topics and generate questions about them.
2.  `ProcessContent` [BatchNode](05_batchnode.md): This Node processes each extracted topic and its questions, asking the LLM to rephrase titles/questions and generate ELI5 answers.

Let's look at a simplified snippet from the `exec` method of the `ExtractTopicsAndQuestions` Node (located in `flow.py`) to see how it uses `call_llm`:

```python
# --- Snippet from flow.py ---
# ... (imports)
from utils.call_llm import call_llm # <-- Import the wrapper function

class ExtractTopicsAndQuestions(Node):
    # ... (prep method)
    
    def exec(self, data):
        """Extract topics and generate questions using LLM"""
        transcript = data["transcript"]
        title = data["title"]
        
        # --- 1. Prepare the prompt ---
        prompt = f"""
You are an expert content analyzer... (instructions and transcript) ...
Format your response in YAML: ...
```yaml
...
```
        """
        
        # --- 2. Call the LLM Wrapper ---
        # The Node simply calls the function with the prompt
        response = call_llm(prompt) 
        # -----------------------------
        
        # --- 3. Process the response ---
        # Extract YAML content and parse it
        yaml_content = response.split("```yaml")[1].split("```")[0].strip() if "```yaml" in response else response
        parsed = yaml.safe_load(yaml_content)
        raw_topics = parsed.get("topics", [])
        
        # ... (further processing of raw_topics)
        
        return result_topics # Return the structured data
    
    # ... (post method)
```

In this snippet:
1.  The `exec` method constructs a detailed `prompt` string, including instructions for the AI, the video title, and the transcript.
2.  It then calls `call_llm(prompt)`. Notice how simple this call is from the Node's perspective. The Node doesn't need to worry about API keys, endpoints, or request formats.
3.  The `call_llm` function handles the communication and returns the AI's generated text as a simple string `response`.
4.  The `exec` method then takes this `response` string and parses it (in this case, it expects YAML format) to extract the structured topic and question data.

The `ProcessContent` [BatchNode](05_batchnode.md) uses `call_llm` in a very similar way within its own `exec` method, just with a different prompt tailored for rephrasing and answering questions.

This demonstrates the power of the wrapper: the core logic in the [Nodes](04_node.md) is focused only on *what* to ask the AI (the prompt) and *how* to handle the AI's plain text answer. The complex *how* of talking to the AI is abstracted away.

## Under the Hood: Inside `call_llm`

Now, let's look at the actual implementation of the `call_llm` function in `utils\call_llm.py`. This is where the specific LLM provider details live.

```python
# --- Snippet from utils\call_llm.py ---
from anthropic import AnthropicVertex # <-- Import the specific LLM library
import os # <-- Used to read environment variables

def call_llm(prompt: str) -> str:
    """
    Calls the configured LLM with the given prompt.
    Currently uses Anthropic via Google Cloud Vertex AI.
    """
    logger.info("Calling LLM...") # Add logging here for visibility
    try:
        # --- 1. Configure the specific LLM client ---
        # This setup depends on the chosen provider (Anthropic via Vertex AI)
        client = AnthropicVertex(
            # Get region and project ID from environment variables
            region=os.getenv("ANTHROPIC_REGION", "us-east5"),
            project_id=os.getenv("ANTHROPIC_PROJECT_ID", "") 
        )
        # ------------------------------------------

        # --- 2. Make the API call ---
        # The specific method and parameters depend on the provider's library
        response = client.messages.create(
            max_tokens=1024, # Limit the response length
            messages=[{"role": "user", "content": prompt}], # The prompt itself
            model="claude-3-7-sonnet@20250219" # Specify the model to use
        )
        # ----------------------------

        # --- 3. Extract the response text ---
        # How the response text is accessed depends on the provider's response format
        response_text = response.content[0].text
        # ----------------------------------
        
        logger.info("LLM call successful.")
        return response_text # Return the clean text response
        
    except Exception as e:
        # --- Basic error handling ---
        logger.error(f"Error calling LLM: {e}")
        # Return an error message in the response
        return f"ERROR: Failed to call LLM - {e}"
        # ----------------------------

# --- Example usage when run directly (for testing) ---
if __name__ == "__main__":
    test_prompt = "Hello, how are you?"
    response = call_llm(test_prompt)
    print(f"Test successful. Response: {response}")
# ---------------------------------------------------
```

Let's walk through the `call_llm` function:

1.  **Import Specific Library:** It imports `AnthropicVertex` from the `anthropic` library. This shows that this specific implementation is tied to using Anthropic's models via Google Cloud Vertex AI. If we wanted to switch to OpenAI, we would change this import (e.g., `from openai import OpenAI`) and the subsequent client setup and API call logic.
2.  **Configure Client:** It initializes the `AnthropicVertex` client. This requires configuration details like the region and project ID. Crucially, these are read from environment variables (`os.getenv`). This is a standard practice to keep sensitive information (like project IDs or API keys, although AnthropicVertex handles authentication differently via gcloud) out of the code itself and configurable in the environment where the application runs.
3.  **Make API Call:** It calls `client.messages.create()`. This is the method provided by the `anthropic` library to send a prompt and get a response. The arguments (`max_tokens`, `messages`, `model`) are specific to how Anthropic's API works. The `messages` list contains the actual `prompt` text.
4.  **Extract Response:** The result from the API call (`response`) is an object with a specific structure defined by the `anthropic` library. We need to navigate this structure (`response.content[0].text`) to get the plain text of the AI's response.
5.  **Return Text:** The extracted plain text is returned.
6.  **Error Handling:** A `try...except` block is included to catch any errors that occur during the API call and return an error message.

The `if __name__ == "__main__":` block is just a standard Python way to make the script executable for simple testing purposes.

This `call_llm` function is the single point in our codebase that knows the specifics of interacting with *one* particular LLM provider (Anthropic via Vertex AI). All other parts of the application just call `call_llm(prompt)` and receive a string back.

If we wanted to use a different LLM (say, OpenAI's GPT-4), we would only need to modify the code *inside* the `call_llm` function (changing imports, client setup, and the API call method) while keeping the function signature (`def call_llm(prompt: str) -> str:`) the same. The [Nodes](04_node.md) calling `call_llm` would not need to change at all, as long as the function still takes a prompt string and returns a response string. This is the core benefit of the LLM Wrapper pattern.

## Summary

In this chapter, we explored the **LLM Wrapper**, which in our project is the `call_llm` function in `utils\call_llm.py`.

*   It serves as a clean, simple interface for the rest of the application to communicate with an LLM.
*   It hides the complexities of specific LLM providers, API calls, authentication, and response parsing.
*   [Nodes](04_node.md) like `ExtractTopicsAndQuestions` and `ProcessContent` call `call_llm(prompt)` without needing to know the underlying AI technology.
*   The `call_llm` function handles the details of configuring the client (using environment variables for sensitive info), making the API request to a specific provider (Anthropic via Vertex AI in this case), and extracting the plain text response.
*   This pattern makes it easier to switch LLM providers in the future by only modifying the `call_llm` function.

With the video processed and the topics/questions/answers generated by the LLM, the final step is to present this information in a user-friendly format.

[Next Chapter: HTML Generator](08_html_generator.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)