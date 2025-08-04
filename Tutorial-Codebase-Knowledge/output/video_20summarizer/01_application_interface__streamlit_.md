# Chapter 1: Application Interface (Streamlit)

Welcome to the tutorial for the `Video Summarizer` project! In this first chapter, we'll explore the gateway through which users interact with our AI system: the **Application Interface**, built using **Streamlit**.

## Motivation

Imagine you have a video and you want to quickly find specific information or get a summary without watching the entire thing. Manually scrubbing through hours of footage is tedious. Our project aims to solve this by using an AI agent that can "watch" the video, understand its content, and answer your questions.

However, not everyone wants to interact with an AI by writing code. A user-friendly graphical interface is essential to make this powerful tool accessible. This is where the Application Interface comes in. It provides a simple web page where you can upload your video, type your question, click a button, and see the AI's response presented clearly. Think of it as the dashboard or control panel for our video analysis system.

This chapter will guide you through understanding how this interface works, what components it uses, and how it facilitates the interaction between you and the AI agent.

## Code Overview

The core of our application interface resides in a single Python file (`app.py`). Here's a quick look at the code structure:

| Language | Total Lines | Classes | Functions | Methods | Imports |
| :------- | :---------- | :------ | :-------- | :------ | :------ |
| Python   | 114         | 0       | 1         | 0       | 11      |

As you can see, it's a relatively small and straightforward script, primarily consisting of one function (`initialize_agent`) and the main Streamlit application logic.

## What is Streamlit?

Streamlit is an open-source Python library that makes it easy to create and share beautiful, custom web apps for machine learning and data science. You write your Python script, and Streamlit turns it into a web application without requiring you to know web development frameworks like Flask or Django. It's ideal for building interactive dashboards, data visualizations, and, in our case, user interfaces for AI models.

In essence, Streamlit allows us to use familiar Python code to define how our web page looks and behaves.

## Key Interface Components

The Streamlit interface in `app.py` uses several components to build the user experience:

1.  **Page Configuration (`st.set_page_config`)**: Sets the browser tab title and icon.
2.  **Titles and Headers (`st.title`, `st.header`)**: Displays the main title and a sub-header on the page.
3.  **File Uploader (`st.file_uploader`)**: A widget that allows users to select and upload files from their computer. We configure it to accept common video formats.
4.  **Video Player (`st.video`)**: Once a video is uploaded and processed, this widget displays it directly in the web page.
5.  **Text Area (`st.text_area`)**: A multi-line input field where the user can type their specific question or query about the video.
6.  **Button (`st.button`)**: A clickable element that triggers the video analysis process when the user is ready.
7.  **Status Messages (`st.spinner`, `st.warning`, `st.error`, `st.info`)**: Provides feedback to the user during different stages (processing, warnings, errors, initial state).
8.  **Markdown (`st.markdown`)**: Used to display formatted text, including the final analysis result from the AI agent.

Let's see how these pieces come together.

## Solving the Use Case: User Interaction Flow

Here's how a user interacts with the application interface to get insights from a video:

1.  **Open the App:** The user navigates to the web address where the Streamlit application is running. They see the main title and instructions.
2.  **Upload Video:** The user clicks the "Browse files" button within the `st.file_uploader` component and selects a video file (e.g., `.mp4`, `.mov`, `.avi`) from their computer.
    ```python
    # --- Code Snippet 1.1: File Uploader ---
    import streamlit as st

    # ... other imports and initializations ...

    # File uploader
    video_file = st.file_uploader(
        "Upload a video file", type=['mp4', 'mov', 'avi'], help="Upload a video for AI analysis"
    )

    if video_file:
        # ... handle the uploaded file ...
        st.video(video_path, format="video/mp4", start_time=0) # Display video
        # ... show query area and button ...
    else:
        st.info("Upload a video file to begin analysis.")
    ```
    *Explanation:* This code creates the upload area. `st.file_uploader` returns the uploaded file object if a file is selected, otherwise it's `None`. The `if video_file:` block ensures that the rest of the interface elements (like the query box and button) only appear *after* a video has been uploaded.
3.  **Enter Query:** Once the video is uploaded (and displayed using `st.video`), a text area appears. The user types their question, like "What are the main topics discussed?" or "When was the product announced?".
    ```python
    # --- Code Snippet 1.2: Text Area for Query ---
    # ... code after video_file is uploaded ...

    user_query = st.text_area(
        "What insights are you seeking from the video?",
        placeholder="Ask anything about the video content. The AI agent will analyze and gather additional context if needed.",
        help="Provide specific questions or insights you want from the video."
    )
    # ... show button ...
    ```
    *Explanation:* `st.text_area` creates the multi-line input box for the user's query. The `placeholder` text guides the user on what to type.
4.  **Initiate Analysis:** The user clicks the "Analyze Video" button.
    ```python
    # --- Code Snippet 1.3: Analyze Button ---
    # ... code after text area ...

    if st.button("🔍 Analyze Video", key="analyze_video_button"):
        # ... trigger analysis process ...
        pass # Analysis logic goes here
    ```
    *Explanation:* `st.button` creates the clickable button. The code inside the `if st.button(...)` block is executed *only* when the button is clicked.
5.  **View Results:** While the AI agent processes the video and query, a spinner (`st.spinner`) is shown. Once the analysis is complete, the result (formatted using Markdown) is displayed on the page using `st.markdown`.
    ```python
    # --- Code Snippet 1.4: Displaying Results ---
    # ... inside the st.button block ...
    try:
        with st.spinner("Processing video and gathering insights..."):
            # ... AI agent processing happens here ...
            response = multimodal_Agent.run(analysis_prompt, videos=[processed_video])

        # Display the result
        st.subheader("Analysis Result")
        st.markdown(response.content)

    except Exception as error:
        st.error(f"An error occurred during analysis: {error}")
    # ... cleanup ...
    ```
    *Explanation:* The `with st.spinner(...)` block shows a processing message. The `st.subheader` adds a small heading, and `st.markdown(response.content)` renders the AI's response, which is expected to be in Markdown format. Error handling is included using a `try...except` block.

This simple flow, orchestrated by Streamlit components, provides an intuitive way for users to leverage the AI agent's capabilities.

## Internal Implementation Flow

When the user clicks the "Analyze Video" button, here's a simplified view of what happens behind the scenes within the `app.py` script:

```mermaid
sequenceDiagram
    participant User
    participant App as Streamlit App (app.py)
    participant FileSys as File System
    participant Agent as AI Agent (Covered in Chapter 2)
    participant GeminiAPI as Gemini API (Covered in Chapter 3)

    User->>App: Uploads Video File
    App->>FileSys: Reads File Data
    App->>FileSys: Writes to Temporary File
    App->>User: Displays Video Player
    User->>App: Enters Query & Clicks "Analyze"
    App->>User: Shows "Processing..." Spinner
    App->>GeminiAPI: Uploads Temporary Video File
    GeminiAPI-->>App: Returns Processed File Handle
    App->>Agent: Calls Agent.run() with Query & Video Handle
    Agent->>GeminiAPI: Sends Prompt & Video Handle
    Agent->>GeminiAPI: (May use Tools e.g. Web Search - Covered in Chapter 5)
    GeminiAPI-->>Agent: Returns Analysis Response
    Agent-->>App: Returns Analysis Response
    App->>User: Hides Spinner
    App->>User: Displays Analysis Result
    App->>FileSys: Deletes Temporary File
```

Let's look at the code snippets that handle these steps.

### Handling the Uploaded File

Streamlit provides the uploaded file data as an in-memory object. For processing, especially with APIs that require file paths, it's often necessary to save this data temporarily to disk.

```python
# --- Code Snippet 1.5: Saving Temporary File ---
import streamlit as st
import tempfile
from pathlib import Path # For easy path handling and cleanup

# ... inside the 'if video_file:' block ...
if video_file:
    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_video:
        temp_video.write(video_file.read())
        video_path = temp_video.name

    st.video(video_path, format="video/mp4", start_time=0)
    # ... rest of the UI ...

    if st.button("🔍 Analyze Video", key="analyze_video_button"):
        # ... analysis logic ...
        try:
            # ... processing with AI agent ...
            pass
        finally:
            # Clean up temporary video file
            Path(video_path).unlink(missing_ok=True) # Ensure cleanup
```
*Explanation:* `tempfile.NamedTemporaryFile` creates a unique temporary file on the system. `delete=False` is crucial because we need the file to exist *after* the `with` block finishes so we can pass its path or handle to the AI model. We write the content read from `video_file` into this temporary file and store its path in `video_path`. The `finally` block ensures the temporary file is deleted using `Path(video_path).unlink()` whether the analysis succeeds or fails.

### Calling the AI Agent

The core intelligence comes from the AI agent. The interface's job is to get the inputs (the processed video handle and the user query) and pass them to the agent's `run` method. We'll dive deep into the [Agent](02_agent.md) in the next chapter, but for now, understand that it's the component that orchestrates the AI model call and potentially uses [Tools](05_tools.md) like web search.

```python
# --- Code Snippet 1.6: Initializing and Calling the Agent ---
import streamlit as st
from phi.agent import Agent # Import the Agent class
from phi.model.google import Gemini # Assuming Gemini model

# ... other imports and setup ...

@st.cache_resource # Cache the agent to avoid re-initializing
def initialize_agent():
    # This function creates and returns our AI agent
    return Agent(
        name="Video AI Summarizer",
        model=Gemini(id="gemini-2.0-flash-exp"), # Specifies the model
        # tools=[DuckDuckGo()], # Example tool (covered in Chapter 5)
        markdown=True, # Agent should return markdown
    )

## Initialize the agent (only runs once due to @st.cache_resource)
multimodal_Agent = initialize_agent()

# ... inside the st.button block, after video is uploaded to Gemini API ...
# Assume processed_video is the handle obtained after uploading to Gemini
response = multimodal_Agent.run(analysis_prompt, videos=[processed_video])
```
*Explanation:*
*   `@st.cache_resource` is a Streamlit decorator that caches the result of the `initialize_agent` function. This means the agent object is created only the *first* time the app runs or the function is called, and subsequent interactions reuse the same agent instance, which is efficient.
*   `initialize_agent()` creates an `Agent` instance, configured with a name and an AI [Model](03_model.md) (here, Gemini).
*   `multimodal_Agent.run(analysis_prompt, videos=[processed_video])` is the key call. It sends the user's request (formatted into `analysis_prompt`) and the processed video file handle (`processed_video`) to the agent. The agent then uses the underlying AI model to generate a response.

### Displaying the Result

Finally, the response received from the agent is displayed back to the user.

```python
# --- Code Snippet 1.7: Displaying Agent Response ---
import streamlit as st

# ... inside the st.button block, after multimodal_Agent.run() ...

# Display the result
st.subheader("Analysis Result")
st.markdown(response.content)
```
*Explanation:* The `response` object returned by `multimodal_Agent.run()` contains the AI's output, typically in a `content` attribute. `st.markdown()` renders this content, respecting any Markdown formatting (like headings, lists, bold text) included in the AI's response, making the result easy to read.

## Conclusion

In this chapter, we've explored the **Application Interface** built with Streamlit. We learned how it provides a simple, graphical way for users to upload videos, ask questions, and receive structured answers from the AI agent. We saw the key Streamlit components used and walked through the user interaction flow and the basic internal steps involved when analysis is triggered. This interface acts as the user's window into the complex AI system.

Now that we understand how the user interacts with the system, let's delve into the core intelligence component that processes the user's request and the video: the **Agent**.

[Chapter 2: Agent](02_agent.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)