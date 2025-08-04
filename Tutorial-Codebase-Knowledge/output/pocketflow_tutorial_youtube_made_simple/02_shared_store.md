# Chapter 2: Shared Store

Welcome back! In the previous chapter, [Main Application Entry](01_main_application_entry.md), we saw how our application starts in `main.py`. We learned that `main.py` takes the YouTube URL and, crucially, creates a Python dictionary called `shared`. This `shared` object is then passed to the `flow.run()` method, kicking off the processing steps.

But what exactly is this `shared` dictionary, and why is it so important? This chapter dives into the concept of the **Shared Store**.

## What Problem Does it Solve?

Imagine you have a series of tasks to complete for a project. Task 1 needs to produce some information that Task 2 requires. Task 2 then processes that information and adds more details that Task 3 needs, and so on.

In our YouTube processing application, this is exactly what happens:
*   The first step needs the URL to get video info.
*   The next step needs the video transcript from the video info to find topics.
*   The next step needs the topics and the transcript to generate answers.
*   The final step needs the video info (title, thumbnail) and the processed topics/answers to create the HTML.

How do these different steps (which we'll call [Nodes](04_node.md) in the next chapters) pass information between them? If each step only knew about the *next* step, passing data would become complicated quickly, like a game of telephone.

The **Shared Store** solves this by acting as a central hub – a shared notebook or whiteboard – where all the steps can read and write information needed for the entire process. Instead of passing data directly from one step to the next, each step simply puts its results into the Shared Store, and any subsequent step can pick up whatever it needs from there.

Think of it like this:

```mermaid
sequenceDiagram
    participant NodeA as Node A
    participant SharedStore as Shared Store
    participant NodeB as Node B
    participant NodeC as Node C

    NodeA->>SharedStore: Write Data 1
    NodeA-->>Flow: Done
    Flow->>NodeB: Start (with Shared Store)
    NodeB->>SharedStore: Read Data 1
    NodeB->>SharedStore: Write Data 2
    NodeB-->>Flow: Done
    Flow->>NodeC: Start (with Shared Store)
    NodeC->>SharedStore: Read Data 1 & Data 2
    NodeC-->>Flow: Done
```

Each [Node](04_node.md) interacts *only* with the Shared Store, not directly with other [Nodes](04_node.md). This makes the system more flexible; you can change or rearrange [Nodes](04_node.md) as long as they put the expected data into the Shared Store and read the data they need from it.

## What's Inside the Shared Store?

The Shared Store in our project is simply a standard Python dictionary. It holds all the relevant data that different parts of the workflow might need.

Based on our project's design (`docs\design.md`), the Shared Store will eventually contain information structured like this:

```python
shared = {
    "url": "...",            # The initial YouTube URL
    "video_info": {          # Information about the video
        "url": str,
        "title": str,
        "transcript": str,
        "thumbnail_url": str,
        "video_id": str
    },
    "topics": [              # A list of extracted topics
        {
            "title": str,
            "rephrased_title": str,
            "questions": [   # Questions related to the topic
                {
                    "original": str,
                    "rephrased": str,
                    "answer": str # The ELI5 answer
                },
                # ... more questions
            ]
        },
        # ... more topics
    ],
    "html_output": str       # The final generated HTML content
}
```

This dictionary starts small (just containing the `"url"` key, as we saw in `main.py`) and gets populated with more and more data as the [Flow](03_flow.md) progresses through its [Nodes](04_node.md).

## How Nodes Use the Shared Store

[Nodes](04_node.md) are the individual steps in our workflow (we'll cover them in detail in [Chapter 4: Node](04_node.md)). Each [Node](04_node.md) has methods like `prep`, `exec`, and `post`. The `prep` and `post` methods are specifically designed to interact with the Shared Store.

*   **`prep(self, shared)`**: This method is called *before* the main work of the [Node](04_node.md) (`exec`) begins. Its job is to look at the current state of the `shared` dictionary and gather any data the `exec` method will need.
*   **`post(self, shared, ...)`**: This method is called *after* the `exec` method has finished. Its job is to take the results from `exec` and save them back into the `shared` dictionary so they are available for subsequent [Nodes](04_node.md).

Let's look at a simplified example from the `ProcessYouTubeURL` [Node](04_node.md) in `flow.py`:

```python
class ProcessYouTubeURL(Node):
    """Process YouTube URL to extract video information"""
    def prep(self, shared):
        """Get URL from shared"""
        # Read the 'url' from the shared dictionary
        url = shared.get("url", "") 
        return url # Return the data needed by exec

    def exec(self, url):
        """Extract video information"""
        # ... (code to fetch video info using the url)
        video_info = {"title": "...", "transcript": "...", ...}
        return video_info # Return the result

    def post(self, shared, prep_res, exec_res):
        """Store video information in shared"""
        # Write the result from exec (exec_res) into the shared dictionary
        shared["video_info"] = exec_res 
        # ... (logging or other cleanup)
        return "default" # Indicate the next node to run
```

In this example:
1.  The `prep` method receives the `shared` dictionary.
2.  It reads the value associated with the key `"url"`.
3.  It returns this URL, which will be automatically passed as input to the `exec` method.
4.  The `exec` method does its work using the URL and returns the fetched `video_info`.
5.  The `post` method receives the *same* `shared` dictionary again, along with the result from `exec` (`exec_res`).
6.  It then updates the `shared` dictionary, adding the `video_info` under the key `"video_info"`.

Now, the next [Node](04_node.md) in the [Flow](03_flow.md) can access `shared["video_info"]` in its own `prep` method.

Here's how the `ExtractTopicsAndQuestions` [Node](04_node.md) uses it:

```python
class ExtractTopicsAndQuestions(Node):
    """Extract interesting topics and generate questions from the video transcript"""
    def prep(self, shared):
        """Get transcript and title from video_info"""
        # Read the 'video_info' dictionary from shared
        video_info = shared.get("video_info", {}) 
        # Extract specific pieces needed for exec
        transcript = video_info.get("transcript", "")
        title = video_info.get("title", "")
        # Return data needed by exec (often as a dictionary)
        return {"transcript": transcript, "title": title} 

    def exec(self, data):
        """Extract topics and generate questions using LLM"""
        # ... (code to call LLM using transcript and title)
        result_topics = [...] # List of topics and questions
        return result_topics # Return the result

    def post(self, shared, prep_res, exec_res):
        """Store topics with questions in shared"""
        # Write the result from exec (exec_res) into shared
        shared["topics"] = exec_res 
        # ... (logging or other cleanup)
        return "default"
```

This pattern repeats for every [Node](04_node.md) in the [Flow](03_flow.md):
*   `prep` reads from `shared` to get inputs for `exec`.
*   `exec` performs the main logic and returns output.
*   `post` writes the output back to `shared` for the next [Nodes](04_node.md).

## Under the Hood: How the Flow Manages the Shared Store

When you call `flow.run(shared)` in `main.py`, the [Flow](03_flow.md) object takes that initial `shared` dictionary and manages its lifecycle through the sequence of [Nodes](04_node.md).

1.  The [Flow](03_flow.md) identifies the starting [Node](04_node.md).
2.  It calls the starting [Node](04_node.md)'s `prep` method, passing the `shared` dictionary.
3.  It calls the [Node](04_node.md)'s `exec` method with the result from `prep`.
4.  It calls the [Node](04_node.md)'s `post` method, passing the *same* `shared` dictionary (which might have been modified by the `post` method of the *previous* [Node](04_node.md) in the sequence), plus the results from `prep` and `exec`.
5.  The `post` method modifies the `shared` dictionary in place.
6.  The [Flow](03_node.md) then identifies the next [Node](04_node.md) in the sequence (based on the connections defined when creating the [Flow](03_flow.md)).
7.  It repeats the process, calling the next [Node](04_node.md)'s `prep` method and passing the *now updated* `shared` dictionary.

This continues until the last [Node](04_node.md) in the sequence finishes its `post` method.

Here's a simplified view of the `Flow` interacting with the Shared Store and two [Nodes](04_node.md):

```mermaid
sequenceDiagram
    participant mainpy as main.py
    participant Flow as Flow
    participant SharedStore as Shared Store
    participant Node1 as Node 1
    participant Node2 as Node 2

    mainpy->>SharedStore: Initialize {"url": ...}
    mainpy->>Flow: run(shared)
    Flow->>Node1: Call prep(shared)
    Node1->>SharedStore: Read "url"
    Node1-->>Flow: Return url
    Flow->>Node1: Call exec(url)
    Node1-->>Flow: Return video_info
    Flow->>Node1: Call post(shared, ..., video_info)
    Node1->>SharedStore: Write "video_info"
    Node1-->>Flow: Return "default" (next node)
    Flow->>Node2: Call prep(shared)
    Node2->>SharedStore: Read "video_info" (now available!)
    Node2-->>Flow: Return transcript/title
    Flow->>Node2: Call exec(transcript/title)
    Node2-->>Flow: Return topics
    Flow->>Node2: Call post(shared, ..., topics)
    Node2->>SharedStore: Write "topics"
    Node2-->>Flow: Return "default" (next node)
    Flow-->>mainpy: Flow finished
```

The key takeaway is that the `shared` dictionary object itself is passed from [Node](04_node.md) to [Node](04_node.md) by the [Flow](03_flow.md), allowing changes made by one [Node](04_node.md) to be immediately visible to the next.

## Summary

In this chapter, we learned about the **Shared Store**, which is the central dictionary (`shared`) used by all parts of our YouTube processing application.

*   It acts as a shared communication space, like a notebook or whiteboard, allowing different [Nodes](04_node.md) in the workflow to exchange data without needing direct connections.
*   It starts with the initial input (the URL) and is progressively populated with more data (video info, topics, answers, HTML) by the [Nodes](04_node.md).
*   [Nodes](04_node.md) interact with the Shared Store primarily in their `prep` (to read needed data) and `post` (to write results) methods.
*   The [Flow](03_flow.md) is responsible for passing the *same* Shared Store dictionary object from one [Node](04_node.md) to the next in the processing sequence.

Understanding the Shared Store is crucial because it's how data flows through the entire system. Now that we know *where* the data lives and how [Nodes](04_node.md) access it, let's look at how these [Nodes](04_node.md) are organized and executed in a sequence – the **Flow**.

[Next Chapter: Flow](03_flow.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)