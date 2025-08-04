# Chapter 6: YouTube Processor

Welcome back! In the previous chapters, we've built a solid understanding of the core structure of our `PocketFlow-Tutorial-Youtube-Made-Simple` project. We know how the [Main Application Entry](01_main_application_entry.md) starts the process, how the [Shared Store](02_shared_store.md) keeps all the data in one place, how the [Flow](03_flow.md) orchestrates the sequence of steps, and how individual tasks are encapsulated in [Nodes](04_node.md) and [BatchNodes](05_batchnode.md).

Now, it's time to look at the first piece of *actual work* that needs to happen: getting the raw material from the YouTube video itself. This is the job of the **YouTube Processor**.

## What Problem Does it Solve?

Before we can analyze a YouTube video's content, find topics, or generate summaries, we need the basic information about the video. Specifically, given just a YouTube URL, we need:
*   The unique video ID.
*   The video's title.
*   A thumbnail image URL.
*   The video's transcript (everything that was said).

Getting this information isn't something the core [Flow](03_flow.md) or [Node](04_node.md) structure should worry about. It's a specific technical task related to YouTube.

The **YouTube Processor** solves this by providing a dedicated utility function that knows how to interact with YouTube (or libraries designed for YouTube) to fetch this crucial initial data. It acts as a specialized tool that our first processing [Node](04_node.md) can use.

## What is the YouTube Processor?

In our project, the "YouTube Processor" isn't a [Node](04_node.md) itself, but rather a utility module (`utils\youtube_processor.py`) containing functions to perform the specific task of extracting information from a YouTube URL. The main function it provides is `get_video_info(url)`.

Think of it as a specialized assistant whose *only* job is to go to YouTube (given a link) and come back with the title, transcript, thumbnail, and ID.

## How Our First Node Uses the YouTube Processor

The very first step in our [Flow](03_flow.md) is handled by the `ProcessYouTubeURL` [Node](04_node.md). As we saw in [Chapter 4: Node](04_node.md), this Node is responsible for taking the initial URL from the [Shared Store](02_shared_store.md) and getting the video's core information.

Let's revisit the `ProcessYouTubeURL` Node from `flow.py` and see how it uses the `get_video_info` utility:

```python
# --- Snippet from flow.py ---
from pocketflow import Node
from utils.youtube_processor import get_video_info # <-- Import the utility

class ProcessYouTubeURL(Node):
    """Process YouTube URL to extract video information"""
    
    def prep(self, shared):
        """Get URL from shared"""
        # Reads the URL from the Shared Store
        url = shared.get("url", "") 
        logger.info(f"Prep: Getting URL from shared: {url}")
        # Returns the URL, which will be passed to exec
        return url 
    
    def exec(self, url):
        """Extract video information using the YouTube Processor utility"""
        logger.info(f"Exec: Processing YouTube URL: {url}")
        if not url:
            raise ValueError("No YouTube URL provided")
        
        # --- KEY STEP: Call the YouTube Processor utility function ---
        video_info = get_video_info(url)
        # -----------------------------------------------------------
        
        if "error" in video_info:
            raise ValueError(f"Error processing video: {video_info['error']}")
        
        # Returns the dictionary containing video info
        return video_info
    
    def post(self, shared, prep_res, exec_res):
        """Store video information in shared"""
        logger.info(f"Post: Storing video_info in shared")
        # Takes the result from exec (exec_res) and puts it into the Shared Store
        shared["video_info"] = exec_res 
        logger.info(f"Video title: {exec_res.get('title')}")
        logger.info(f"Transcript length: {len(exec_res.get('transcript', ''))}")
        return "default" # Tells the Flow to go to the next Node
```

As you can see, the `ProcessYouTubeURL` Node follows the standard [Node](04_node.md) pattern:
1.  `prep` gets the necessary input (`url`) from the [Shared Store](02_shared_store.md).
2.  `exec` performs the core task: it calls `get_video_info(url)`. It doesn't need to know *how* `get_video_info` works, just that it takes a URL and returns a dictionary of video information.
3.  `post` takes the result from `exec` (`video_info`) and saves it back into the [Shared Store](02_shared_store.md) under the key `"video_info"`. This makes the video information available for all subsequent [Nodes](04_node.md), such as `ExtractTopicsAndQuestions`.

The `video_info` dictionary that `get_video_info` is expected to return looks like this, matching the structure needed in the [Shared Store](02_shared_store.md):

```python
video_info = {
    "url": str,            # The original YouTube URL
    "title": str,          # The video's title
    "transcript": str,     # The video's transcript as a single string
    "thumbnail_url": str,  # URL for a thumbnail image
    "video_id": str        # The unique YouTube video ID
}
```

If the utility function encounters an error (e.g., invalid URL, no transcript available), it's designed to return a dictionary with an `"error"` key, which the `ProcessYouTubeURL` Node checks for to raise an exception, stopping the flow gracefully.

## Under the Hood: Inside `get_video_info`

Now, let's peek into the `utils\youtube_processor.py` file to see how the `get_video_info` function actually gets the job done.

```python
# --- Snippet from utils\youtube_processor.py ---
import re
import requests
from bs4 import BeautifulSoup
from youtube_transcript_api import YouTubeTranscriptApi # Library for transcripts

def extract_video_id(url):
    """Extract YouTube video ID from URL"""
    # Uses a regular expression to find the video ID part of the URL
    pattern = r'(?:v=|\/)([0-9A-Za-z_-]{11})'
    match = re.search(pattern, url)
    return match.group(1) if match else None

def get_video_info(url):
    """Get video title, transcript and thumbnail"""
    # 1. Get the video ID
    video_id = extract_video_id(url)
    if not video_id:
        return {"error": "Invalid YouTube URL"}
    
    try:
        # 2. Get the title (by fetching the page and parsing HTML)
        response = requests.get(url)
        soup = BeautifulSoup(response.text, 'html.parser')
        title_tag = soup.find('title')
        title = title_tag.text.replace(" - YouTube", "")
        
        # 3. Construct the thumbnail URL (using a standard pattern)
        thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
        
        # 4. Get the transcript (using the youtube_transcript_api library)
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        transcript = " ".join([entry["text"] for entry in transcript_list])
        
        # 5. Return all the collected information
        return {
            "url": url, # Include original URL
            "title": title,
            "transcript": transcript,
            "thumbnail_url": thumbnail_url,
            "video_id": video_id
        }
    except Exception as e:
        # Handle any errors during the process
        return {"error": str(e)}
```

The `get_video_info` function performs these steps:
1.  It first calls a helper function `extract_video_id` to parse the URL and find the unique 11-character video ID.
2.  It then uses the `requests` library to download the HTML content of the YouTube page and `BeautifulSoup` to parse that HTML and find the `<title>` tag, extracting the video title.
3.  It constructs a standard URL pattern for the thumbnail image, embedding the `video_id`.
4.  Crucially, it uses the `youtube_transcript_api` library to fetch the video's transcript. This library handles the complexities of interacting with YouTube's transcript services. It returns a list of transcript entries, each with text and timestamp; we join the text parts together into a single string.
5.  Finally, it packages all this information into the `video_info` dictionary and returns it.

If any step fails (e.g., the URL is bad, no transcript is available for the video), the `try...except` block catches the error and returns a dictionary indicating the failure.

Here's a simple sequence showing how the `ProcessYouTubeURL` Node interacts with the `youtube_processor` utility:

```mermaid
sequenceDiagram
    participant Flow as Flow Object
    participant SharedStore as Shared Store
    participant Node as ProcessYouTubeURL Node
    participant Utility as youtube_processor.py

    Flow->>Node: Call prep(shared)
    Node->>SharedStore: Read "url"
    Node-->>Flow: Return url
    Flow->>Node: Call exec(url)
    Node->>Utility: Call get_video_info(url)
    Utility->>Utility: Extract ID, Fetch Title, Get Thumbnail, Fetch Transcript
    Utility-->>Node: Return video_info dict
    Node-->>Flow: Return video_info dict
    Flow->>Node: Call post(shared, ..., video_info)
    Node->>SharedStore: Write "video_info" = video_info dict
    Node-->>Flow: Return "default"
    Flow->>Flow: Determine next node (ExtractTopicsAndQuestions)
```

The `ProcessYouTubeURL` Node acts as the bridge between the `pocketflow` framework ([Flow](03_flow.md), [Shared Store](02_shared_store.md)) and the specific task handled by the `youtube_processor` utility.

## Summary

In this chapter, we looked at the **YouTube Processor**, which in our project is the `utils\youtube_processor.py` module and its `get_video_info` function.

*   It's a specialized utility responsible for fetching key information (ID, title, thumbnail, transcript) from a YouTube URL.
*   The `ProcessYouTubeURL` [Node](04_node.md) is the first Node in our [Flow](03_flow.md) and is the one that uses the `get_video_info` utility in its `exec` method.
*   The results from the YouTube Processor are then stored in the [Shared Store](02_shared_store.md) under the `"video_info"` key, making them available for all subsequent steps in the workflow.

This utility provides the essential raw data that the rest of the application will process. With the video information now available in the [Shared Store](02_shared_store.md), the next steps will involve analyzing this data, particularly the transcript, using an AI model.

[Next Chapter: LLM Wrapper](07_llm_wrapper.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)