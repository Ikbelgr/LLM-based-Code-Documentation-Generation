# Chapter 5: BatchNode

Welcome back! In our journey through the `PocketFlow-Tutorial-Youtube-Made-Simple` project, we've covered the [Main Application Entry](01_main_application_entry.md), the central [Shared Store](02_shared_store.md), the orchestrating [Flow](03_flow.md), and the fundamental unit of work, the [Node](04_node.md). We saw how a standard Node takes some input from the Shared Store, performs a single task in its `exec` method, and puts the result back into the Shared Store.

But what if a single step in your workflow needs to perform the *same* task on a *list* of items? For example, our project extracts multiple topics from the video transcript, and we need to process *each* topic to rephrase its title, clarify its questions, and generate an ELI5 answer. Running a standard Node sequentially for each topic would require extra logic *outside* the Node to loop through the list and manage the results.

This is where the **BatchNode** comes in. It's a specialized type of Node designed specifically for handling lists of items.

## What Problem Does it Solve?

Imagine you have a list of emails you need to process (e.g., categorize, summarize). You have the logic to process *one* email. If you used a standard [Node](04_node.md), its `prep` might get the list of emails, its `exec` would get the *entire list*, and its `post` would have to figure out how to iterate through the list, apply the processing logic itself, and collect the results. This mixes the "looping" logic with the "single-item processing" logic within the Node.

The **BatchNode** provides a cleaner pattern for this. It handles the iteration for you. You define the list of items in `prep`, the logic for a *single* item in `exec`, and the logic for processing the *collected results* in `post`. The BatchNode infrastructure (provided by `pocketflow`) takes care of running `exec` for each item and gathering all the individual results before calling `post`.

In our YouTube processor, the perfect use case for a BatchNode is processing the list of extracted topics and their questions. We have a list of topics, and for each topic, we need to call the LLM to rephrase and answer the questions. The `ProcessContent` step in our [Flow](03_flow.md) handles this.

## What is a BatchNode?

A BatchNode is a class that inherits from `pocketflow.BatchNode` instead of `pocketflow.Node`. Like a standard [Node](04_node.md), it has `prep`, `exec`, and `post` methods, but their roles are slightly different:

1.  **`prep(self, shared)`**: Similar to a standard Node, this method reads from the [Shared Store](02_shared_store.md). However, its primary job is to return a **list of items** that need to be processed in the batch. Each item in this list will be passed individually to the `exec` method.
2.  **`exec(self, item)`**: This method defines the logic for processing a **single item** from the list returned by `prep`. The `pocketflow` framework will call this `exec` method *once for each item* in the list. This method should return the result of processing that single item.
3.  **`post(self, shared, prep_res, exec_res_list)`**: This method is called *after* the `exec` method has been run for *all* items in the batch. It receives the `shared` dictionary, the result from `prep` (`prep_res`, which is the original list of items), and crucially, a **list of results** (`exec_res_list`), where each element corresponds to the output of one `exec` call. This method is typically used to consolidate the results and write them back into the [Shared Store](02_shared_store.md).

This structure cleanly separates:
*   Getting the list of items (`prep`)
*   Processing one item (`exec`)
*   Handling all the results (`post`)

The BatchNode infrastructure handles the iteration and result collection.

## How to Use It: Defining a BatchNode

In our project, the `ProcessContent` class in `flow.py` is defined as a BatchNode. Let's look at its definition:

```python
# --- Snippet from flow.py ---
from pocketflow import BatchNode # Import the BatchNode class
# ... (other imports)

class ProcessContent(BatchNode):
    """Process each topic for rephrasing and answering"""
    
    def prep(self, shared):
        """Return list of topics for batch processing"""
        topics = shared.get("topics", [])
        video_info = shared.get("video_info", {})
        transcript = video_info.get("transcript", "")
        
        batch_items = []
        for topic in topics:
            # Prepare the input data needed by exec for THIS specific topic
            batch_items.append({
                "topic": topic,
                "transcript": transcript # Include transcript as context for LLM
            })
        
        # Return the list of items to be processed
        logger.info(f"Prep: Preparing {len(batch_items)} items for batch processing")
        return batch_items
    
    def exec(self, item):
        """Process a single topic using LLM"""
        # 'item' is ONE element from the 'batch_items' list returned by prep
        topic = item["topic"]
        transcript = item["transcript"]
        
        topic_title = topic["title"]
        questions = [q["original"] for q in topic["questions"]]
        
        logger.info(f"Exec: Processing topic: {topic_title}")
        
        # --- Code to construct LLM prompt and call call_llm ---
        # (Simplified for brevity - see full code in flow.py)
        prompt = f"""... Use {topic_title}, {questions}, and {transcript} ..."""
        response = call_llm(prompt)
        # --- End of LLM call snippet ---
        
        # --- Code to parse LLM response (YAML) ---
        # (Simplified for brevity)
        parsed = yaml.safe_load(response)
        rephrased_title = parsed.get("rephrased_title", topic_title)
        processed_questions = parsed.get("questions", [])
        # --- End of parsing snippet ---
        
        # Return the result for THIS single item
        result = {
            "title": topic_title, # Keep original title for mapping
            "rephrased_title": rephrased_title,
            "questions": processed_questions # This is a list of dictionaries
        }
        
        return result

    
    def post(self, shared, prep_res, exec_res_list):
        """Update topics with processed content in shared"""
        # 'exec_res_list' is a LIST of all results returned by the exec calls
        logger.info(f"Post: Processing results for {len(exec_res_list)} items")
        
        topics = shared.get("topics", []) # Get the original topics list
        
        # Create a mapping for easy lookup of processed results by original title
        title_to_processed = {
            result["title"]: result
            for result in exec_res_list # Iterate through the list of results
        }
        
        # Update the original topics list in shared memory
        for topic in topics:
            topic_title = topic["title"]
            if topic_title in title_to_processed:
                processed_topic_data = title_to_processed[topic_title]
                
                # Update the topic object in the shared list
                topic["rephrased_title"] = processed_topic_data["rephrased_title"]
                
                # Update questions within the topic
                orig_q_to_processed_q = {
                     q["original"]: q
                     for q in processed_topic_data["questions"]
                }
                for q in topic["questions"]:
                     original_q_text = q["original"]
                     if original_q_text in orig_q_to_processed_q:
                         processed_q_data = orig_q_to_processed_q[original_q_text]
                         q["rephrased"] = processed_q_data.get("rephrased", original_q_text)
                         q["answer"] = processed_q_data.get("answer", "")
        
        # Update shared with the modified topics list
        shared["topics"] = topics
        
        logger.info(f"Updated shared['topics'] with processed content.")
        return "default" # Tell the flow to proceed
```

Let's examine the key parts:

*   `class ProcessContent(BatchNode):`: Inheriting from `BatchNode` signals to the `pocketflow` framework that this Node should be treated as a batch processor.
*   `prep(self, shared)`: This method reads the `topics` list (put there by the previous Node) and the `transcript` from `shared`. It then constructs a *new list* called `batch_items`. Each element in `batch_items` is a dictionary containing the data needed to process *one* topic (the topic data itself and the full transcript for context). This list `batch_items` is what `prep` returns.
*   `exec(self, item)`: This method takes a single `item` as input. This `item` will be one of the dictionaries from the `batch_items` list returned by `prep`. The `exec` method contains the logic to process *that single item* (call the LLM with the specific topic's data and the transcript). It returns a dictionary containing the processed results for just that one topic.
*   `post(self, shared, prep_res, exec_res_list)`: This method receives the `shared` dictionary, the original list returned by `prep` (`prep_res`, which is `batch_items`), and a *list* containing all the dictionaries returned by the individual `exec` calls (`exec_res_list`). The `post` method then iterates through the *original* topics list from `shared` and updates each topic object with the corresponding processed data from `exec_res_list`, using the original title as a key for mapping. Finally, it ensures the `shared["topics"]` entry is updated with the modified list.

This structure clearly separates the concerns: `prep` prepares the list, `exec` processes one item, and `post` consolidates the results from all items.

## How to Use It: Running a BatchNode

Just like a standard [Node](04_node.md), a BatchNode is simply added to the [Flow](03_flow.md) sequence using the `>>` operator in `flow.py`:

```python
# --- Snippet from flow.py ---
# ... (create node instances)
process_url = ProcessYouTubeURL(...)
extract_topics_and_questions = ExtractTopicsAndQuestions(...)
process_content = ProcessContent(...) # This is our BatchNode
generate_html = GenerateHTML(...)

# Connect nodes, including the BatchNode
process_url >> extract_topics_and_questions >> process_content >> generate_html

# Create flow
flow = Flow(start=process_url)
# ...
```

The [Flow](03_flow.md) object doesn't need special instructions to handle a BatchNode. When the Flow reaches `process_content`, it recognizes it's a `BatchNode` and executes it according to the BatchNode's specific lifecycle (`prep` -> loop `exec` -> `post`).

## Under the Hood: BatchNode Execution

When the [Flow](03_flow.md) runs and encounters a BatchNode (like `ProcessContent`), here's what happens internally:

1.  The [Flow](03_flow.md) calls the BatchNode's `prep` method, passing the current `shared` dictionary. `prep` returns a list of items (e.g., `batch_items`).
2.  The `pocketflow` framework receives this list. It then enters a loop.
3.  For *each* item in the list returned by `prep`, the framework calls the BatchNode's `exec` method, passing that single item as the input.
4.  The result of each `exec` call is collected into a new list.
5.  Once the `exec` method has been called for *all* items in the list from `prep`, the loop finishes.
6.  The framework then calls the BatchNode's `post` method, passing the `shared` dictionary, the original list from `prep` (`prep_res`), and the list of all collected results from the `exec` calls (`exec_res_list`).
7.  The `post` method executes, updates the `shared` dictionary, and returns the next action string (e.g., `"default"`).
8.  The [Flow](03_flow.md) uses this action string and its connections to determine the next Node to execute.

Here's a simplified sequence diagram illustrating the BatchNode's execution managed by the Flow:

```mermaid
sequenceDiagram
    participant Flow as Flow Object
    participant SharedStore as Shared Store
    participant BatchNode as Batch Node
    participant ExecCall as Batch Exec Calls

    Flow->>BatchNode: Call prep(shared)
    BatchNode->>SharedStore: Read data
    BatchNode-->>Flow: Return list_of_items
    Flow->>BatchNode: Start Batch Processing Loop
    loop For each item in list_of_items
        Flow->>ExecCall: Call exec(item)
        ExecCall-->>Flow: Return item_result
        Flow->>Flow: Collect item_result
    end
    Flow->>BatchNode: Call post(shared, list_of_items, list_of_results)
    BatchNode->>SharedStore: Write consolidated data
    BatchNode-->>Flow: Return next_action_string
    Flow->>Flow: Determine next node
```

The key difference from a standard [Node](04_node.md) is that the `exec` method is called multiple times, and the `post` method receives a list of all those results. This makes `BatchNode` ideal for parallelizing execution later, although in our simple example, the batch processing is still sequential within the Flow's execution of this specific node.

## Summary

In this chapter, we explored the **BatchNode**, a powerful variation of the standard [Node](04_node.md) designed for processing lists of items.

*   A BatchNode is used when the same logic needs to be applied to multiple pieces of data (like processing each topic extracted from a video).
*   Its `prep` method returns a list of items to process.
*   Its `exec` method defines the logic for processing a *single* item.
*   Its `post` method receives a list of all the individual results from the `exec` calls and consolidates them, typically updating the [Shared Store](02_shared_store.md).
*   The `pocketflow` framework handles the iteration over the batch items between the `prep` and `post` calls.

Understanding BatchNodes is crucial for handling repetitive tasks on collections of data within your workflow. We've now covered the core abstractions: how the application starts, where data is stored, how the steps are sequenced, and how individual (and batched) tasks are defined. Next, we'll look at the specific implementations of these Nodes that interact with external services like YouTube and LLMs.

[Next Chapter: YouTube Processor](06_youtube_processor.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)