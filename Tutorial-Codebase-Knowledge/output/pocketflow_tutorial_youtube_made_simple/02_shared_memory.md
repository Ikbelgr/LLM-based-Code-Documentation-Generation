# Chapter 2: Shared Memory

Welcome back to the tutorial for `PocketFlow-Tutorial-Youtube-Made-Simple`! In [Chapter 1: Entry Point (main.py)](01_entry_point__main_py_.md), we saw how `main.py` gets our application started, receives the YouTube URL, and prepares to hand off the work. But how does the URL, and later the results of processing that URL (like the transcript, topics, or the final HTML), get from one step of the process to the next?

This is where the concept of **Shared Memory** comes in.

## The Need for Shared Data

Imagine you have a team working on a project. Each person has a specific task, but they all need access to the same project documents and need to leave their results somewhere for the next person to pick up. You wouldn't pass a physical document from hand to hand for every small change. Instead, you'd use a shared workspace – maybe a shared folder on a computer or a whiteboard – where everyone can read the latest information and add their contributions.

In our YouTube processing application, the "team members" are the different processing steps (called **Nodes** in PocketFlow, which we'll explore in [Chapter 4: Node](04_node.md)). These Nodes need to share information:

*   The Node that extracts video info needs the URL from `main.py`.
*   The Node that extracts topics needs the video transcript from the previous Node.
*   The Node that generates HTML needs the video title, thumbnail URL, topics, and processed questions/answers from all previous steps.

PocketFlow uses a **Shared Memory** mechanism to facilitate this communication between Nodes.

## What is Shared Memory?

In PocketFlow, the **Shared Memory** is typically represented as a standard Python dictionary. It's a central place where all [Nodes](04_node.md) within a [Flow](03_flow.md) can store and retrieve data. Think of it as the "shared workspace" for your application's processing pipeline.

*   **Nodes can read** information they need from this shared dictionary.
*   **Nodes can write** the results of their processing into this shared dictionary.

This allows data to flow through the application pipeline, even though the Nodes themselves don't directly pass data to each other after execution (unlike the `prep_res` and `exec_res` which are passed *within* a Node's lifecycle).

## How Shared Memory is Used in Our Project

Let's look at how our `Youtube-Made-Simple` project uses shared memory (represented by the `shared` dictionary) throughout its [Flow](03_flow.md).

1.  **`main.py` Initializes Shared Memory:**
    As seen in [Chapter 1](01_entry_point__main_py_.md), `main.py` creates the initial `shared` dictionary and puts the YouTube URL into it.

    ```python
    # main.py (simplified)
    # ... imports and setup ...

    def main():
        # ... argument parsing ...
        url = args.url # Get URL from arguments

        logger.info(f"Starting for URL: {url}")

        # Create flow (we'll cover this in Chapter 3)
        flow = create_youtube_processor_flow()

        # Initialize shared memory
        shared = {
            "url": url # Put the URL into shared memory
        }

        # Run the flow, giving it access to shared memory
        flow.run(shared)

        logger.info("Processing completed.")

    # ... rest of main.py ...
    ```
    The `shared` dictionary starts with just the `"url"` key.

2.  **Nodes Read from Shared Memory (`prep` method):**
    Each [Node](04_node.md) has a `prep(shared)` method. This method is called before the Node's main execution logic (`exec`). Its purpose is to gather any necessary input data from the `shared` dictionary.

    For example, the `ProcessYouTubeURL` Node needs the URL:

    ```python
    # flow.py (simplified)
    from pocketflow import Node
    # ... other imports ...

    class ProcessYouTubeURL(Node):
        """Process YouTube URL to extract video information"""
        def prep(self, shared):
            """Get URL from shared"""
            logger.info("ProcessYouTubeURL: Reading URL from shared memory.")
            # Read the URL from the 'url' key in the shared dictionary
            return shared.get("url", "")

        # ... exec and post methods ...
    ```
    The `prep` method reads the URL from `shared["url"]` and returns it. This returned value (`prep_res`) is then automatically passed to the Node's `exec` method.

3.  **Nodes Write to Shared Memory (`post` method):**
    Each [Node](04_node.md) has a `post(shared, prep_res, exec_res)` method. This method is called after the Node's main execution logic (`exec`) has finished. Its purpose is to store the results of the Node's processing back into the `shared` dictionary for subsequent Nodes to use.

    The `ProcessYouTubeURL` Node, after getting the video information, stores it:

    ```python
    # flow.py (simplified)
    # ... imports and class definition ...

    class ProcessYouTubeURL(Node):
        # ... prep and exec methods ...

        def post(self, shared, prep_res, exec_res):
            """Store video information in shared"""
            logger.info("ProcessYouTubeURL: Writing video_info to shared memory.")
            # Write the video_info dictionary returned by exec into shared memory
            shared["video_info"] = exec_res
            # Return the action for the flow (default is implied if None)
            return "default"
    ```
    The `post` method takes the result from `exec` (`exec_res`) and writes it to `shared["video_info"]`.

This pattern repeats throughout the [Flow](03_flow.md):
*   `ExtractTopicsAndQuestions` reads `shared["video_info"]` in its `prep`.
*   `ExtractTopicsAndQuestions` writes the extracted topics and questions to `shared["topics"]` in its `post`.
*   `ProcessContent` (a [BatchNode](04_batch.md)) reads `shared["topics"]` and `shared["video_info"]` in its `prep` to prepare batch items.
*   `ProcessContent` updates `shared["topics"]` with the processed (rephrased and answered) data in its `post`.
*   `GenerateHTML` reads `shared["video_info"]` and `shared["topics"]` in its `prep`.
*   `GenerateHTML` writes the final HTML output to `shared["html_output"]` in its `post`.

The `shared` dictionary acts as the central nervous system, holding all the state and data as it progresses through the pipeline.

## Under the Hood: How it Works

Conceptually, the `shared` dictionary is created once at the beginning of the [Flow](03_flow.md) execution (in `main.py`) and then passed by reference to every Node's `prep` and `post` method as the `shared` argument.

When you call `flow.run(shared_data)`, the PocketFlow framework manages the execution:

1.  It starts with the designated start [Node](04_node.md).
2.  It calls the `prep` method of the current Node, passing the `shared_data` dictionary.
3.  It calls the `exec` method of the current Node, passing the result from `prep`.
4.  It calls the `post` method of the current Node, passing the `shared_data` dictionary, the result from `prep`, and the result from `exec`.
5.  The `post` method might modify the `shared_data` dictionary.
6.  The `post` method returns an "Action" string.
7.  The framework looks up which Node is connected to the current Node via that Action.
8.  It repeats the process with the next Node, again passing the *same*, potentially modified, `shared_data` dictionary.

```mermaid
sequenceDiagram
    participant mainPy as main.py
    participant SharedData as Shared Data (dict)
    participant MainFlow as Main Flow
    participant NodeA as Node A
    participant NodeB as Node B

    mainPy->>SharedData: Create {} & Add initial data (e.g., "url")
    mainPy->>MainFlow: run(SharedData)
    MainFlow->>NodeA: Call prep(SharedData)
    NodeA->>SharedData: Read data (e.g., "url")
    NodeA-->>MainFlow: Return prep_res
    MainFlow->>NodeA: Call exec(prep_res)
    NodeA-->>MainFlow: Return exec_res
    MainFlow->>NodeA: Call post(SharedData, prep_res, exec_res)
    NodeA->>SharedData: Write results (e.g., "video_info")
    NodeA-->>MainFlow: Return Action ("default")
    MainFlow->>NodeB: Call prep(SharedData)
    NodeB->>SharedData: Read data (e.g., "video_info")
    NodeB-->>MainFlow: Return prep_res
    MainFlow->>NodeB: Call exec(prep_res)
    NodeB-->>MainFlow: Return exec_res
    MainFlow->>NodeB: Call post(SharedData, prep_res, exec_res)
    NodeB->>SharedData: Write results (e.g., "topics")
    NodeB-->>MainFlow: Return Action ("default")
    MainFlow-->>mainPy: (Execution continues/ends)
```

This diagram illustrates how the `SharedData` dictionary is accessible to `prep` and `post` in each Node, allowing data written by one Node to be read by the next. The `exec` method is deliberately kept separate and only receives the prepped data, emphasizing the separation of concerns between data access (`prep`, `post`) and pure computation (`exec`).

## Key Points about Shared Memory:

*   It's the primary way [Nodes](04_node.md) communicate and pass data in a [Flow](03_flow.md).
*   It's typically a simple Python dictionary passed by reference.
*   Nodes read from `shared` in their `prep(shared)` method.
*   Nodes write to `shared` in their `post(shared, prep_res, exec_res)` method.
*   `exec` methods do **not** have direct access to `shared`, encouraging pure computation logic.
*   The structure of the `shared` dictionary (`shared["video_info"]`, `shared["topics"]`, etc.) is something you design based on your application's needs, as outlined in the `docs/design.md` file.

## Conclusion

Shared Memory provides a simple yet powerful mechanism for managing data flow within a PocketFlow application. By using a central dictionary, Nodes can easily access the information they need and contribute their results to the overall process. This design keeps the Nodes focused on their specific tasks while the shared memory handles the state management across the pipeline.

Now that we understand how data is shared, we're ready to look at how these individual [Nodes](04_node.md) are connected and orchestrated into a complete processing pipeline. This is the role of the [Flow](03_flow.md), which we will explore in the next chapter.

[Next Chapter: Flow](03_flow.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)