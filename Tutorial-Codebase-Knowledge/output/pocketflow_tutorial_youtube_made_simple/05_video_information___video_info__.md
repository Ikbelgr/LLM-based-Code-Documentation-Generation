# Chapter 5: Video Information (`video_info`)

Welcome back to the tutorial for `PocketFlow-Tutorial-Youtube-Made-Simple`! In the previous chapter, [Chapter 4: Node](04_node.md), we explored the fundamental building blocks of our application's pipeline – the Nodes, and how they use the `prep`, `exec`, and `post` methods to perform specific tasks. We also learned that Nodes communicate by reading from and writing to a central [Shared Memory](02_shared_memory.md) dictionary ([Chapter 2: Shared Memory](02_shared_memory.md)).

Now, let's look at a crucial piece of data that flows through our pipeline: the information about the YouTube video itself.

## The Need for Video Metadata

Our goal is to take a YouTube URL and create a simplified summary page. To do this, the application needs more than just the URL. It needs the core information about the video, such as:

*   What is the video called? (Title)
*   What is being said in the video? (Transcript)
*   What image represents the video? (Thumbnail URL)
*   What's the unique identifier for this video? (Video ID)

This collection of information is the initial input for many of the subsequent processing steps. We need a standardized way to store and access this data within our [Shared Memory](02_shared_memory.md).

## Introducing `video_info`

In our project, we use a specific key in the [Shared Memory](02_shared_memory.md) dictionary, named `"video_info"`, to hold all this essential metadata about the YouTube video.

Think of `video_info` as a dedicated folder within the shared workspace ([Shared Memory](02_shared_memory.md)) where we keep all the important documents related to the video we're processing. Any Node that needs details about the video can go to this folder to find what it needs.

The structure of the `video_info` dictionary is designed to be clear and consistent, as outlined in the project's design documentation (`docs/design.md`). It typically looks like this:

```python
# Conceptual structure of shared["video_info"]
shared = {
    # ... other keys in shared memory ...
    "video_info": {
        "url": str,            # The original YouTube URL
        "title": str,          # The video's title
        "transcript": str,     # The full transcript of the video's audio
        "thumbnail_url": str,  # A URL for the video's thumbnail image
        "video_id": str        # The unique YouTube ID (e.g., "JN3KPFbWCy8")
    },
    # ... other keys in shared memory ...
}
```

This dictionary structure ensures that all Nodes know exactly where to find the video's title, transcript, etc.

## How `video_info` is Created

The `video_info` dictionary is populated by the very first Node in our [Flow](03_flow.md): the `ProcessYouTubeURL` Node.

As we saw in [Chapter 4: Node](04_node.md), the `ProcessYouTubeURL` Node's job is to take the initial YouTube URL (which `main.py` put into `shared["url"]`) and use external tools to fetch the video's metadata and transcript.

Let's revisit the `post` method of `ProcessYouTubeURL` to see how it writes the extracted information into `shared["video_info"]`:

```python
# flow.py (snippet from ProcessYouTubeURL Node)
# ... imports and class definition ...

class ProcessYouTubeURL(Node):
    # ... prep and exec methods above ...

    def post(self, shared, prep_res, exec_res):
        """Store video information in shared"""
        logger.info("ProcessYouTubeURL: Writing video_info to shared memory.")
        
        # The exec_res here is the dictionary returned by the exec() method
        # which contains the title, transcript, thumbnail_url, and video_id.
        
        # We store this dictionary under the "video_info" key in shared memory.
        shared["video_info"] = exec_res

        logger.info(f"Video title: {exec_res.get('title')}")
        logger.info(f"Transcript length: {len(exec_res.get('transcript', ''))}")

        # Return "default" action to proceed to the next node in the flow
        return "default"
```
In this `post` method, the `exec_res` argument contains the dictionary produced by the `exec` method (which calls `get_video_info` from `utils/youtube_processor.py`). The `post` method simply assigns this dictionary to the `"video_info"` key within the `shared` dictionary.

Once this Node completes, the `video_info` is available for all subsequent Nodes in the [Flow](03_flow.md).

## How `video_info` is Used

Most other Nodes in the pipeline will need to read information from the `video_info` dictionary to perform their tasks. They do this in their `prep` method, accessing the `shared` dictionary.

For example, the `ExtractTopicsAndQuestions` Node needs the `transcript` and `title` to send to the LLM for analysis:

```python
# flow.py (snippet from ExtractTopicsAndQuestions Node)
# ... imports and class definition ...

class ExtractTopicsAndQuestions(Node):
    """Extract interesting topics and generate questions from the video transcript"""
    def prep(self, shared):
        """Get transcript and title from video_info"""
        
        # Access the "video_info" dictionary from shared memory
        video_info = shared.get("video_info", {})
        
        # Extract the specific pieces of information needed for this Node's task
        transcript = video_info.get("transcript", "")
        title = video_info.get("title", "")
        
        # Return these as the input (prep_res) for the exec() method
        return {"transcript": transcript, "title": title}

    # ... exec and post methods below ...
```
This `prep` method retrieves the entire `video_info` dictionary, then pulls out just the `transcript` and `title` to return for `exec`.

Similarly, the `GenerateHTML` Node needs the `title` and `thumbnail_url` from `video_info` (along with the processed topics and questions) to build the final HTML page:

```python
# flow.py (snippet from GenerateHTML Node)
# ... imports and class definition ...

class GenerateHTML(Node):
    """Generate HTML output from processed content"""
    def prep(self, shared):
        """Get video info and topics from shared"""
        
        # Access the "video_info" dictionary
        video_info = shared.get("video_info", {})
        
        # Access the "topics" list (which we'll cover in Chapter 6)
        topics = shared.get("topics", [])
        
        # Return everything needed for HTML generation
        return {
            "video_info": video_info,
            "topics": topics
        }

    # ... exec and post methods below ...
```
The `GenerateHTML` Node's `prep` method gets the `video_info` and passes it to its `exec` method, which then uses the `title` and `thumbnail_url` from it.

This demonstrates the pattern: one Node (`ProcessYouTubeURL`) is responsible for creating and populating `video_info`, and other Nodes read from it as needed in their `prep` methods.

## Under the Hood: Data Flow

Let's visualize how the `video_info` data flows through the initial part of our pipeline using a simple diagram:

```mermaid
sequenceDiagram
    participant mainPy as main.py
    participant SharedData as Shared Data (dict)
    participant Flow as Flow Orchestrator
    participant ProcessURLNode as ProcessYouTubeURL Node
    participant ExtractNode as ExtractTopicsAndQuestions Node

    mainPy->>SharedData: Initialize {"url": "..."}
    mainPy->>Flow: run(SharedData)
    Flow->>ProcessURLNode: prep(SharedData)
    ProcessURLNode->>SharedData: Read "url"
    ProcessURLNode-->>Flow: Return url
    Flow->>ProcessURLNode: exec(url)
    ProcessURLNode-->>Flow: Return video_info_dict
    Flow->>ProcessURLNode: post(SharedData, url, video_info_dict)
    ProcessURLNode->>SharedData: Write {"video_info": video_info_dict}
    ProcessURLNode-->>Flow: Return "default"
    Flow->>ExtractNode: prep(SharedData)
    ExtractNode->>SharedData: Read "video_info" (get transcript, title)
    ExtractNode-->>Flow: Return {"transcript":..., "title":...}
    Flow->>ExtractNode: exec({"transcript":..., "title":...})
    ExtractNode-->>Flow: Return topics_list
    Flow->>ExtractNode: post(SharedData, prep_res, topics_list)
    ExtractNode->>SharedData: Write {"topics": topics_list}
    ExtractNode-->>Flow: Return "default"
    Flow-->>Flow: Continue to next Node
```
As shown, `ProcessYouTubeURL` is the Node that adds the `video_info` dictionary to the `SharedData`. Subsequent Nodes, like `ExtractTopicsAndQuestions`, then access the `SharedData` to read from the `video_info` dictionary during their `prep` phase.

## Key Points about `video_info`:

*   `video_info` is a specific dictionary stored within the [Shared Memory](02_shared_memory.md).
*   It holds core metadata about the YouTube video: `url`, `title`, `transcript`, `thumbnail_url`, and `video_id`.
*   The `ProcessYouTubeURL` Node is responsible for fetching this information and writing it to `shared["video_info"]` in its `post` method.
*   Other Nodes that need video details (like `ExtractTopicsAndQuestions` and `GenerateHTML`) read from `shared["video_info"]` in their `prep` methods.
*   It serves as the primary data structure representing the source material as it enters the processing pipeline.

## Conclusion

The `video_info` dictionary is a simple yet crucial data structure in our project. By standardizing where and how video metadata is stored in [Shared Memory](02_shared_memory.md), we make it easy for different [Nodes](04_node.md) to access the information they need to perform their specific tasks within the [Flow](03_flow.md). It's the central hub for all information directly related to the source YouTube video.

With the core video information available, the next step in our pipeline is to analyze the transcript and identify the key concepts and questions that will form the basis of our simplified summary. This data will be stored in the `topics` structure, which we will explore in the next chapter.

[Next Chapter: Topics and Questions (`topics`)](06_topics_and_questions___topics__.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)