# Chapter 1: Online Query Processing Flow

Welcome to the first chapter of the `PocketFlow-Tutorial-AI-Paul-Graham`. This chapter introduces the core mechanism responsible for handling user interactions in real-time: the **Online Query Processing Flow**. This flow is the engine that takes a user's question and generates a thoughtful, contextually relevant response in the distinct style of Paul Graham.

## Understanding the Online Query Processing Flow

The Online Query Processing Flow represents the second major phase of the project, following the initial *Offline Processing* (which we will cover in a later chapter). While offline processing prepares the data, the online flow is executed *every time* a user submits a query through the application interface.

At its heart, this flow implements the **Retrieval Augmented Generation (RAG)** pattern. This means it doesn't simply ask a large language model (LLM) to answer a question out of the blue. Instead, it first *retrieves* relevant information from a pre-built knowledge base (in this case, Paul Graham's essays) and then uses this retrieved information to *augment* the LLM's generation process. This approach helps ensure the generated response is grounded in the source material and reduces the likelihood of the model "hallucinating" incorrect information.

The primary goal of this flow is to transform a raw user query into a synthesized, stylistically appropriate answer. This involves a sequence of steps, each building upon the output of the previous one. Conceptually, the steps include:

1.  **Receiving the User Query:** Capturing the question the user has asked.
2.  **Query Preprocessing/Verification:** Initial checks or transformations on the query.
3.  **Query Embedding:** Converting the text query into a numerical vector representation.
4.  **Vector Search:** Using the query embedding to search a vector database (like FAISS) for essay chunks with similar meanings.
5.  **Retrieving Relevant Chunks:** Identifying and fetching the text content of the most relevant essay sections.
6.  **Contextual Relevance Evaluation:** Potentially re-ranking or filtering the retrieved chunks to ensure they are truly useful for answering the specific query.
7.  **Response Synthesis:** Using the user query, the retrieved relevant text, and a prompt designed to elicit a response in Paul Graham's style, an LLM generates the final answer.
8.  **Response Conversion to Speech:** Optionally, transforming the text response into an audio format for playback.

This structured approach, facilitated by the PocketFlow framework's concept of "Flows" and "Nodes" (which we'll explore in subsequent chapters), makes the process modular, observable, and easier to debug.

## Code Structure Overview

The code responsible for implementing this online processing flow is primarily contained within a few key files. The table below provides a high-level summary of these files and their basic characteristics.

| File             | Language | Lines | Classes | Functions | Methods | Imports |
|------------------|----------|-------|---------|-----------|---------|---------|
| `app.py`         | Python   | 318   | 1       | 5         | 0       | 10      |
| `flow.py`        | Python   | 458   | 11      | 33        | 0       | 12      |
| `main.py`        | Python   | 66    | 0       | 2         | 0       | 5       |
| `docs\design.md` | Unknown  | 292   | 0       | 0         | 0       | 0       |

As the table indicates, the online processing logic is distributed across these files. While `main.py` serves as the overall entry point for the application and `docs\design.md` provides design documentation, the core components for the *online query processing flow* reside mainly in `app.py` and `flow.py`.

`app.py` is responsible for the user interface (built using Streamlit) and orchestrating the execution of the flow. It handles user input, displays results, and manages the state of the application. Crucially, it initializes the necessary resources (like the FAISS index containing the essay embeddings) and triggers the processing sequence when a query is submitted.

`flow.py`, on the other hand, contains the definition of the `online_flow` itself. This file defines the sequence of steps (Nodes) that constitute the RAG pipeline. The high number of classes and functions within `flow.py` suggests a modular design, where each step of the processing (embedding, searching, generating, etc.) is likely implemented as a distinct component or "Node" within the PocketFlow framework.

Together, `app.py` and `flow.py` form the backbone of the real-time query response system, connecting the user interface to the underlying RAG logic and the pre-processed knowledge base.

## Relevant Code Snippets

Let's examine some key snippets from `app.py` to see how the online processing flow is initiated and managed within the application.

```python
--- File: app.py ---
import os
import json
import streamlit as st
from flow import online_flow # Import the online_flow object
from utils.vector_search import load_index
import base64
import logging
from PIL import Image
import io
import pandas as pd

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("paul_graham_streamlit")

# Define audio cache directory
AUDIO_CACHE_DIR = "audio_cache"

# Set up page config
st.set_page_config(
    page_title="AI Paul Graham",
    page_icon="📝",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Custom CSS to improve appearance
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        text-align: center;
    }
    .subheader {
        font-size: 1.2rem;
        font-style: italic;
        margin-bottom: 2rem;
    }
    .stSpinner {
        margin-bottom: 10px;
    }
    .log-container {
        background-color: #1E1E1E;
        color: #DCDCDC;
        font-family: monospace;
        padding: 10px;
        border-radius: 5px;
        max-height: 200px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)

def initialize_system(output_dir="output"):
    """Load necessary resources at system startup."""
    with st.spinner("Loading Paul Graham's knowledge base..."):
        # Load FAISS index
        faiss_index_path = os.path.join(output_dir, "essay_index.faiss")
        faiss_index = load_index(faiss_index_path)

        # Load chunk metadata (includes text content)
        metadata_path = os.path.join(output_dir, "chunk_metadata.json")
        with open(metadata_path, "r") as f:
            chunk_metadata = json.load(f)

        # Load essay metadata from CSV
        meta_csv_path = "meta.csv"
        if os.path.exists(meta_csv_path):
            essay_metadata = pd.read_csv(meta_csv_path)
            # Convert to dictionary for easier lookup by essay_id
            essay_metadata_dict = essay_metadata.set_index('text_id').to_dict(orient='index')
        else:
            logger.warning(f"Meta CSV file not found at {meta_csv_path}")
            essay_metadata_dict = {}

        st.session_state.system_resources = {
            "faiss_index": faiss_index,
            "chunk_metadata": chunk_metadata,
            "essay_metadata": essay_metadata_dict
        }

        return st.session_state.system_resources

def get_audio_player(audio_path):
    """Create an HTML5 audio player for the given audio file."""
    with open(audio_path, "rb") as f:
        audio_bytes = f.read()

    audio_base64 = base64.b64encode(audio_bytes).decode()
    audio_player = f"""
        <audio controls autoplay class="stAudio">
            <source src="audio/wav;base64,{audio_base64}" type="audio/wav">
            Your browser does not support the audio element.
        </audio>
    """
    return audio_player

def main():
    # Initialize processing status in session state if not present
    if "is_processing" not in st.session_state:
        st.session_state.is_processing = False

    if "submitted_query" not in st.session_state:
        st.session_state.submitted_query = ""

    # Function to handle form submission
    def handle_submission():
        if not st.session_state.user_query.strip():
            st.error("Please enter your question.")
            return
        elif len(st.session_state.user_query.strip()) < 10:
            st.error("Your question should be at least 10 characters long.")
            return
        else:
            st.session_state.is_processing = True
            st.session_state.submitted_query = st.session_state.user_query

    # Initialize system if not already done
    if 'system_resources' not in st.session_state:
        system_resources = initialize_system()
    else:
        system_resources = st.session_state.system_resources


    # Put text area + submit button together in a form
    with st.form("ask_paul_form"):
        # Display header
        st.markdown('<p class="main-header">Ask AI Paul Graham</p>', unsafe_allow_html=True)

        # Add Paul Graham's image with round corners and shadow
        # Load the image from the assets directory
        image_path = os.path.join("assets", "paul_graham.png")
        if os.path.exists(image_path):
            # Apply custom CSS for the circular image with shadow
            st.markdown("""
            <style>
            .circular-image {
                display: flex;
                justify-content: center;
                margin-bottom: 30px;
            }
            .circular-image img {
                width: 150px;
                height: 150px;
                border-radius: 50%;
                object-fit: cover;
                box-shadow: 0 6px 15px rgba(0, 0, 0, 0.2);
                border: 3px solid #ffffff;
            }
            </style>
            """, unsafe_allow_html=True)

            # Create columns to center the image
            col1, col2, col3 = st.columns([1, 1, 1])
            with col2:
                # Use HTML for the image to maintain styling control
                img = Image.open(image_path)
                img_byte_arr = io.BytesIO()
                img.save(img_byte_arr, format='PNG')
                img_base64 = base64.b64encode(img_byte_arr.getvalue()).decode()

                st.markdown(f"""
                <div class="circular-image">
                    <img src="image/png;base64,{img_base64}" alt="Paul Graham">
                </div>
                """, unsafe_allow_html=True)

        user_query = st.text_area(
            "What would you like to ask Paul Graham?",
            value="I sent 50 cold emails to potential customers, but no one responded. I feel like my life is a failure. What should I do?",
            key="user_query",
            height=100,
            max_chars=500,
            placeholder="e.g., What advice do you have for startup founders?",
        )

        st.markdown('<div style="font-size: 0.8em; color: #666; margin-bottom: 20px;">This project is fully open sourced at: <a href="https://github.com/The-Pocket/Tutorial-YC-Partner">GitHub</a><br>This is an example LLM project for <a href="https://github.com/The-Pocket/PocketFlow">Pocket Flow</a>, a 100-line LLM framework.</div>', unsafe_allow_html=True)

        # This button will submit the form (capturing your most recent text)
        submitted = st.form_submit_button(
            "Ask Paul",
            disabled=st.session_state.is_processing,
            type="primary",
            use_container_width=True,
            on_click=handle_submission
        )

    # Process the query if we're in processing state
    if st.session_state.is_processing and st.session_state.submitted_query:
        # Preserve the submitted query for display
        user_query = st.session_state.submitted_query

        # Create shared data for this query
        shared = {
            # System resources
            "faiss_index": system_resources["faiss_index"],
            "chunk_metadata": system_resources["chunk_metadata"],
            "essay_metadata": system_resources["essay_metadata"],

            # Query
            "query": user_query
        }

        # Show progress with live logging
        with st.spinner("Paul is thinking..."):
            # Create a status area and log area
            status_area = st.empty()
            log_area = st.empty()

            # Create a custom log handler to display logs in real-time
            log_messages = []
            class StreamlitLogHandler(logging.Handler):
                def emit(self, record):
                    log_messages.append(self.format(record))
                    log_text = "\n".join(log_messages[-10:])  # Show last 10 messages
                    log_area.markdown(f'<div class="log-container">{log_text}</div>', unsafe_allow_html=True)

            # Add the custom handler to the logger
            streamlit_handler = StreamlitLogHandler()
            streamlit_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
            logging.getLogger().addHandler(streamlit_handler)

            try:
                # Run the online processing flow
                online_flow.run(shared) # <<< This line triggers the flow
                # Don't show "Processing completed" message
                status_area.empty()

                # Store a copy of the shared data for debugging
                st.session_state.last_query_data = shared.copy()

                # Remove the custom handler
                logging.getLogger().removeHandler(streamlit_handler)

            except Exception as e:
                status_area.error(f"An error occurred: {str(e)}")
                logging.getLogger().removeHandler(streamlit_handler)
                st.error(f"Failed to generate response: {str(e)}")
                # Clear submitted query to prevent reprocessing on page refresh
                st.session_state.submitted_query = ""
                return

            # Clear the live log display after processing
            log_area.empty()

        # Get the response
        if not shared.get("is_valid_query", True):
            response = shared['final_response']
        else:
            if isinstance(shared['final_response'], dict) and 'content' in shared['final_response']:
                # Extract just the content if it's a dictionary
                response = shared['final_response']['content']
            else:
                response = shared['final_response']
[Content truncated due to length]
```

Let's break down the relevant parts of this `app.py` snippet:

1.  **Import `online_flow`:** The line `from flow import online_flow` is crucial. It imports the pre-defined flow object from the `flow.py` file, making it available for execution in the user interface logic.
2.  **`initialize_system` Function:** This function demonstrates loading the necessary resources *before* any query processing begins. It loads the `faiss_index` (the vector database built during offline processing), the `chunk_metadata` (which links vector indices back to the actual text content and other details), and `essay_metadata`. These resources are stored in `st.session_state.system_resources` and are essential inputs for various steps within the online flow.
3.  **`main` Function - User Interface:** The `main` function sets up the Streamlit application. It includes the text area for user input (`st.text_area`) and the submit button (`st.form_submit_button`). It also manages session state variables like `is_processing` and `submitted_query` to control the application's behavior during query handling.
4.  **Triggering the Flow:** The core logic for processing a query is within the `if st.session_state.is_processing and st.session_state.submitted_query:` block. When the user submits a query and the `is_processing` state is set to `True`, this block executes.
5.  **Creating the `shared` Dictionary:** Inside the processing block, a dictionary named `shared` is created. This dictionary serves as the **Shared Store** (a concept we'll detail in a later chapter). It's the central data structure that carries information throughout the flow. It's populated with the loaded system resources (`faiss_index`, `chunk_metadata`, `essay_metadata`) and the user's `query`.
6.  **Executing the Flow:** The line `online_flow.run(shared)` is where the magic happens. This calls the `run` method of the imported `online_flow` object, passing the `shared` dictionary. This initiates the sequence of nodes defined within `flow.py`. Each node in the flow will access data from and potentially add or modify data in this `shared` dictionary as it performs its specific task (e.g., adding the query embedding, adding the retrieved chunks, adding the final response).
7.  **Handling Output:** After `online_flow.run(shared)` completes, the `app.py` code retrieves the final response (expected to be stored in `shared['final_response']`) and displays it to the user. The snippet also shows basic error handling and logging integration.

In summary, `app.py` acts as the application's entry point and user interface, loading the necessary pre-computed assets and then invoking the `online_flow` (defined in `flow.py`) via the `run` method, passing all required data through the `shared` dictionary. This structure cleanly separates the UI concerns from the core processing logic.

## Conclusion

This chapter introduced the Online Query Processing Flow as the real-time engine of the AI Paul Graham project. We learned that it implements the RAG pattern to generate contextually relevant responses based on Paul Graham's essays. We examined the code structure, highlighting `app.py` for the user interface and flow orchestration, and `flow.py` for the detailed RAG pipeline definition. The provided code snippet from `app.py` illustrated how system resources are loaded and how the `online_flow` is triggered with a `shared` data dictionary.

In the next chapter, we will delve deeper into the **RAG (Retrieval Augmented Generation)** pattern itself, exploring why it's a powerful approach for building knowledge-grounded language model applications and how it is conceptually applied within this project's online processing flow.

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)