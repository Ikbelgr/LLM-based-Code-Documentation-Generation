# Chapter 9: LLM API Call

Welcome back to the tutorial for `PocketFlow-Tutorial-Youtube-Made-Simple`! In [Chapter 8: YouTube URL Parser](08_youtube_url_parser.md), we looked at a specific utility function (`extract_video_id`) that helps process the initial input URL. We saw how utility functions encapsulate specific pieces of logic to keep our [Nodes](04_node.md) clean.

Now, let's explore one of the most critical utility functions in our project: the one that allows different parts of our application to "talk" to a Large Language Model (LLM), like Claude.

## The Need to Talk to AI

Our goal is to simplify complex YouTube video content. The most powerful tool for this task is an AI model that can understand text (the transcript) and generate new text (simplified explanations, questions, answers).

Several steps in our processing [Flow](03_flow.md) ([Chapter 3: Flow](03_flow.md)) require interaction with an LLM:

1.  Extracting the main **topics** and generating initial **questions** from the full video transcript.
2.  Taking those original topics and questions and getting the LLM to **rephrase** them simply and provide **answers** suitable for a five-year-old.

Calling an external AI service involves technical details: setting up a connection, formatting the request correctly (including API keys, model names, prompt structure), sending the request over the internet, waiting for the response, and parsing the result.

If every [Node](04_node.md) that needed to talk to the LLM had to handle all these details itself, the Node code would become complicated and repetitive.

## Introducing the LLM API Call Abstraction (`call_llm`)

To solve this, we use a dedicated **Utility Function** ([Chapter 7: Utility Functions](07_utility_functions.md)) that acts as an abstraction layer for talking to the LLM. This function is named `call_llm`, and it lives in `utils/call_llm.py`.

Think of `call_llm` as the dedicated "AI communicator" in our application. Instead of each [Node](04_node.md) knowing the specifics of the AI service, they just hand their request (the "prompt") to `call_llm`, and `call_llm` handles the conversation with the AI.

Its purpose is simple:
*   **Input:** Takes a `prompt` (a string containing the instructions or question for the AI).
*   **Output:** Returns the AI's response (a string containing the generated text).

This hides all the complex API interaction logic inside the `call_llm` function, making the [Nodes](04_node.md) that use it much simpler.

## How to Use `call_llm`

A [Node](04_node.md) that needs to interact with the LLM simply imports the `call_llm` function from `utils.call_llm` and calls it within its `exec` method, passing the necessary prompt.

Let's look at a simplified example from the `ExtractTopicsAndQuestions` Node's `exec` method:

```python
# flow.py (simplified snippet from ExtractTopicsAndQuestions Node)
from pocketflow import Node
from utils.call_llm import call_llm # Import the utility function
import yaml # Used to parse LLM response (example)

class ExtractTopicsAndQuestions(Node):
    # ... prep method gathers transcript and title ...

    def exec(self, data):
        """Extract topics and generate questions using LLM via call_llm"""
        transcript = data["transcript"]
        title = data["title"]

        # Create the specific prompt for the LLM
        prompt = f"""
        Analyze the following YouTube video transcript titled "{title}"
        and extract up to 5 main topics. For each topic, generate up to 3
        original questions a viewer might have. Format the response as YAML.

        TRANSCRIPT:
        {transcript[:2000]} # Using a snippet to keep prompt size down

        YAML Output:
        """

        # Call the utility function to get the LLM's response
        llm_response_text = call_llm(prompt)

        # Process the LLM's response (e.g., parse the YAML)
        # This part depends on how you instruct the LLM to format its output
        try:
            # Simple attempt to extract YAML block if LLM wraps it in ```yaml
            yaml_content = llm_response_text.split("```yaml")[1].split("```")[0].strip() if "```yaml" in llm_response_text else llm_response_text
            parsed_data = yaml.safe_load(yaml_content)
            topics = parsed_data.get("topics", []) # Expecting a "topics" key in the YAML
        except Exception as e:
            logger.error(f"Failed to parse LLM response: {e}\nResponse:\n{llm_response_text}")
            # Handle parsing errors, maybe return empty list or raise exception
            topics = []

        # Return the extracted topics data structure
        return topics

    # ... post method stores topics in shared["topics"] ...
```

In this snippet, the `exec` method constructs the specific `prompt` based on the input data (`transcript`, `title`) it received from `prep`. It then simply calls `call_llm(prompt)` to get the AI's generated text. The complexity of *how* that text was obtained (API endpoints, authentication, request format) is hidden within `call_llm`. The `exec` method then focuses on processing the `llm_response_text` into the desired data structure (`topics`).

The `ProcessContent` Node uses `call_llm` in a similar way within its `exec` method (which is called for each item in the batch), creating a prompt for rephrasing questions and generating answers.

## Under the Hood: Inside `call_llm`

The `call_llm` function is where the actual interaction with the AI service happens. In our project, it's configured to use the Anthropic Claude model via the Google Cloud Vertex AI platform.

Here's the code from `utils/call_llm.py`:

```python
# utils/call_llm.py
from anthropic import AnthropicVertex # Import the specific client library
import os # To read environment variables

def call_llm(prompt: str) -> str:
    """
    Calls the LLM (Anthropic Claude on Vertex AI) with a given prompt.
    Returns the text response.
    """
    # 1. Configure and create the client
    # This client handles the connection and authentication
    client = AnthropicVertex(
        region=os.getenv("ANTHROPIC_REGION", "us-east5"), # Get region from env var, default if not set
        project_id=os.getenv("ANTHROPIC_PROJECT_ID", "") # Get project ID from env var
    )

    # 2. Send the message to the model
    # The messages list contains the conversation history (here, just one user message)
    # max_tokens limits the length of the AI's response
    # model specifies which Claude model to use
    response = client.messages.create(
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}], # The prompt goes here
        model="claude-3-7-sonnet@20250219" # Specify the model name
    )

    # 3. Extract the text content from the response
    # The response object has a structured format; we need the actual text
    # response.content is a list of content blocks; the first one is the text
    return response.content[0].text

# Example usage (optional, for testing the utility directly)
if __name__ == "__main__":
    test_prompt = "What is the capital of France?"
    print(f"Calling LLM with: {test_prompt}")
    response = call_llm(test_prompt)
    print(f"LLM Response: {response}")

```

Explanation of the `call_llm` code:

1.  **Import necessary libraries:** `AnthropicVertex` for the client, and `os` to read configuration from environment variables (like region and project ID, which are needed for Vertex AI).
2.  **Define the function `call_llm(prompt)`:** It takes the `prompt` string as input.
3.  **Create the `AnthropicVertex` client:** This object manages the connection to the Vertex AI service. It's configured with the geographical `region` and your Google Cloud `project_id`. These are often read from environment variables (`os.getenv`) so you don't hardcode sensitive info or region details directly in the code.
4.  **Call `client.messages.create()`:** This is the core API call.
    *   `max_tokens`: Limits how long the AI's response can be.
    *   `messages`: This is a list representing the conversation. For a single turn, it's just one dictionary indicating the user's `role` and their `content` (the `prompt`).
    *   `model`: Specifies which version of the Claude model on Vertex AI to use.
5.  **Extract response text:** The API returns a complex object. `response.content` is a list containing the AI's output blocks. For a simple text response, the first block (`[0]`) contains the `text`.

This function encapsulates all the details of connecting to the specific LLM service (Anthropic Claude on Vertex AI), authenticating (handled implicitly by the environment setup), formatting the request, sending it, and extracting the plain text response. Any [Node](04_node.md) calling `call_llm` doesn't need to know any of this; it just provides the prompt and gets the text result back.

## Data Flow with `call_llm`

Let's see how the `call_llm` utility fits into the data flow within a Node:

```mermaid
sequenceDiagram
    participant Flow as Flow Orchestrator
    participant Node as Current Node (e.g., ExtractTopicsAndQuestions)
    participant SharedData as Shared Data (dict)
    participant CallLLMUtil as call_llm()
    participant LLMService as LLM Service (Vertex AI)

    Flow->>Node: run(SharedData)
    Node->>SharedData: Call prep(SharedData)
    SharedData-->>Node: Return prep_res (e.g., transcript, title)
    Node->>Node: Prepare prompt using prep_res
    Node->>CallLLMUtil: Call call_llm(prompt)
    CallLLMUtil->>LLMService: Send API Request (prompt, model, etc.)
    LLMService-->>CallLLMUtil: Return API Response (structured object)
    CallLLMUtil->>CallLLMUtil: Extract text from response
    CallLLMUtil-->>Node: Return llm_response_text
    Node-->>Node: (Store llm_response_text as exec_res)
    Node->>Node: Process exec_res (e.g., parse YAML)
    Node-->>Flow: Return processed_result (from exec)
    Flow->>Node: Call post(SharedData, prep_res, processed_result)
    Node->>SharedData: Write processed_result (e.g., topics)
    Node-->>Flow: Return Action String
```
The diagram shows that the `call_llm` utility is invoked by the Node's `exec` method. The utility is responsible for the communication with the external `LLMService` and returns the raw text response back to the Node's `exec` for further processing.

## Key Points about LLM API Call (`call_llm`):

*   It is a **Utility Function** ([Chapter 7](07_utility_functions.md)) located in `utils/call_llm.py`.
*   It **abstracts away** the technical details of calling an external LLM service.
*   Its simple interface is `call_llm(prompt)` -> `llm_response_text`.
*   It is used by [Nodes](04_node.md) that need to interact with the AI (e.g., `ExtractTopicsAndQuestions`, `ProcessContent`).
*   The internal implementation handles client setup, API request formatting (messages, model, parameters), sending the request, and extracting the response text.
*   In this project, it's specifically configured for Anthropic Claude on Google Cloud Vertex AI, reading configuration like region and project ID from environment variables.

## Conclusion

The `call_llm` utility function is a powerful abstraction that centralizes our application's interaction with the AI model. By providing a clean, simple interface, it allows [Nodes](04_node.md) to leverage the power of LLMs without needing to manage complex API details. This makes the pipeline logic clearer and easier to maintain.

We've now covered how our project gets started, manages data, orchestrates steps, defines tasks, and handles external interactions with YouTube and LLMs. The final steps involve presenting the processed information. The next chapter will introduce the **HTML Page Template** used to structure the final output.

[Next Chapter: HTML Page Template](10_html_page_template.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)