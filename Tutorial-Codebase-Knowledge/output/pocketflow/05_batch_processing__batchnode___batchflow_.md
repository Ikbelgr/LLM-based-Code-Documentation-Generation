# Chapter 5: Batch Processing (BatchNode / BatchFlow)

In [Chapter 4: Action](04_action.md), we learned how a [Node](02_node.md) uses an **Action** (a simple string) to tell the [Flow](01_flow.md) where to go next, enabling branching and decision-making.

Now, let's tackle a common challenge: what if you need to perform the same task on *many* pieces of data? Imagine you have 100 text files, and you want to count the words in each one. Or maybe you have a list of 50 user requests to process.

Doing this one by one would be tedious. This is where **Batch Processing** comes in handy! PocketFlow provides two ways to handle this efficiently:

1.  **`BatchNode`**: Processes a collection of items *within a single Node's execution*.
2.  **`BatchFlow`**: Runs an entire [Flow](01_flow.md) *multiple times*, once for each set of input parameters.

In this chapter, you'll learn:

*   How `BatchNode` works like a worker processing a whole box of items.
*   How `BatchFlow` works like running the entire assembly line repeatedly for different orders.
*   How to use them to process multiple items efficiently.

Let's dive into streamlining repetitive tasks!

## The Problem: Processing Many Things

Imagine you have a list of short text messages, and you want to check each one for positive or negative sentiment using an AI model.

```python
messages = [
    "What a beautiful day!",
    "I am feeling very happy.",
    "This is quite disappointing.",
    "The weather is terrible."
]
```

Without batch processing, you might think about creating a [Flow](01_flow.md) that processes one message, and then manually running that [Flow](01_flow.md) four times, changing the input message each time. That's inefficient and doesn't scale well if you have hundreds or thousands of messages.

PocketFlow offers better solutions using `BatchNode` and `BatchFlow`.

## Meet `BatchNode`: The Bulk Processor

Think of a regular [Node](02_node.md) as a worker who takes *one* item, processes it, and puts it down. A **`BatchNode`** is like a worker who gets a whole *box* of items.

Here's how it works differently from a regular `Node`:

1.  **`prep(shared)`**: Instead of preparing for one item, `prep` now gathers *all* the items to be processed and returns them as a **list or iterator** (like our list of messages). Think of this as getting the box of items ready.
2.  **`exec(item)`**: This method is called **repeatedly**, once for *each individual item* in the list returned by `prep`. It performs the core task on that single item (e.g., analyze sentiment for one message).
3.  **`post(shared, prep_res, exec_res_list)`**: After `exec` has been called for *all* items, `post` receives the original list from `prep` (`prep_res`) and, crucially, a **list containing the results** from *all* the individual `exec` calls (`exec_res_list`). It can then process these combined results (e.g., calculate average sentiment, store all results).

Let's create a `BatchNode` to analyze the sentiment of our messages:

```python
from pocketflow import BatchNode
import random # To simulate sentiment analysis

# Dummy function to simulate sentiment analysis
def analyze_sentiment(text):
    print(f"    Analyzing: '{text}'")
    # Simulate positive/negative based on keywords (very basic!)
    if "beautiful" in text or "happy" in text: return "POSITIVE"
    if "disappointing" in text or "terrible" in text: return "NEGATIVE"
    return "NEUTRAL"

class SentimentBatchAnalyzer(BatchNode):
    def prep(self, shared):
        # 1. PREPARE: Get the list of messages from the shared store
        messages_to_process = shared.get("messages", [])
        print(f"  SentimentBatch: Preparing {len(messages_to_process)} messages.")
        # Return the list (our "box of items")
        return messages_to_process

    def exec(self, single_message):
        # 2. EXECUTE: This runs FOR EACH message in the list from prep()
        print(f"  SentimentBatch: Executing on '{single_message}'")
        # Call our analysis function for this one message
        sentiment = analyze_sentiment(single_message)
        # Return the result for THIS message
        return sentiment

    def post(self, shared, messages_from_prep, sentiments_from_exec):
        # 3. POST-PROCESS: Gets the list of results from all exec() calls
        print(f"  SentimentBatch: Posting results: {sentiments_from_exec}")
        # Store the list of sentiment results back into shared data
        shared["sentiments"] = sentiments_from_exec
        # Maybe calculate a summary
        positive_count = sentiments_from_exec.count("POSITIVE")
        print(f"  SentimentBatch: Found {positive_count} positive messages.")
        # Return the action for the Flow
        return "default"

# --- How you might run this (usually within a Flow) ---
sentiment_analyzer_node = SentimentBatchAnalyzer()
shared_data = {
    "messages": [
        "What a beautiful day!",
        "I am feeling very happy.",
        "This is quite disappointing.",
        "The weather is terrible."
    ]
}

print("Running SentimentBatchAnalyzer...")
sentiment_analyzer_node.run(shared_data) # Calls prep -> exec (for each) -> post
print("\nFinal shared data:")
print(shared_data)

# Expected Output:
# Running SentimentBatchAnalyzer...
#   SentimentBatch: Preparing 4 messages.
#   SentimentBatch: Executing on 'What a beautiful day!'
#     Analyzing: 'What a beautiful day!'
#   SentimentBatch: Executing on 'I am feeling very happy.'
#     Analyzing: 'I am feeling very happy.'
#   SentimentBatch: Executing on 'This is quite disappointing.'
#     Analyzing: 'This is quite disappointing.'
#   SentimentBatch: Executing on 'The weather is terrible.'
#     Analyzing: 'The weather is terrible.'
#   SentimentBatch: Posting results: ['POSITIVE', 'POSITIVE', 'NEGATIVE', 'NEGATIVE']
#   SentimentBatch: Found 2 positive messages.
#
# Final shared data:
# {'messages': ['What a beautiful day!', 'I am feeling very happy.', 'This is quite disappointing.', 'The weather is terrible.'], 'sentiments': ['POSITIVE', 'POSITIVE', 'NEGATIVE', 'NEGATIVE']}
```

See how `exec` ran four times, once for each message, and `post` received a list `['POSITIVE', 'POSITIVE', 'NEGATIVE', 'NEGATIVE']` containing all the results? `BatchNode` handles the looping for you!

## Meet `BatchFlow`: The Assembly Line Re-Runner

Now, what if your processing involves *multiple steps* (multiple [Nodes](02_node.md)), and you want to run that *entire sequence* for different inputs? For example, processing several different files, where each file needs to be loaded, analyzed, and then saved?

This is where **`BatchFlow`** comes in. Think of it like taking your entire assembly line ([Flow](01_flow.md)) and running it completely, from start to finish, multiple times – once for each "order" or set of starting parameters.

Here’s how `BatchFlow` works:

1.  **`prep(shared)`**: This method returns a **list of dictionaries**. Each dictionary in the list represents a set of **parameters** for *one complete run* of the underlying [Flow](01_flow.md). For example, `[{"filename": "file1.txt"}, {"filename": "file2.txt"}]`.
2.  **Execution Loop**: `BatchFlow` then iterates through this list of parameter dictionaries. For each dictionary:
    *   It takes the underlying [Flow](01_flow.md) (the one you provide when creating the `BatchFlow`).
    *   It sets the parameters for that run using the current dictionary.
    *   It executes the *entire* underlying [Flow](01_flow.md) from its start node to its end.
3.  **`post(shared, prep_res, exec_res_list)`**: This method runs *after all* the individual [Flow](01_flow.md) runs are completed. Note: In `BatchFlow`, `exec_res_list` is typically `None` because the results are usually handled within each individual run of the sub-flow by writing to the `shared` store.

Let's adapt our example: Imagine we have separate files containing messages, and we want to run a simple `Load -> Analyze -> SaveResult` flow for each file.

```python
from pocketflow import Node, Flow, BatchFlow

# --- Define Nodes for processing ONE message source (e.g., a file) ---
class LoadMessageNode(Node):
    def exec(self, _):
        # Get source from parameters injected by BatchFlow
        source = self.params.get("message_source")
        print(f"  LoadMessageNode: Loading from '{source}'...")
        # Simulate loading (content depends on source)
        if source == "source1": return "PocketFlow is great!"
        if source == "source2": return "This is challenging."
        return "Unknown source"
    def post(self, shared, _, content):
        shared["current_message"] = content
        return "default"

class AnalyzeSingleMessageNode(Node):
    def exec(self, _):
        message = shared.get("current_message", "")
        print(f"  AnalyzeSingleMessageNode: Analyzing '{message}'...")
        # Use the same dummy analysis function
        sentiment = analyze_sentiment(message)
        return sentiment
    def post(self, shared, _, sentiment):
        source = self.params.get("message_source")
        # Store result in shared, keyed by the source
        shared.setdefault("all_sentiments", {})[source] = sentiment
        print(f"  AnalyzeSingleMessageNode: Stored sentiment '{sentiment}' for {source}")
        return "default"

# --- Create the Flow for processing ONE message source ---
load_node = LoadMessageNode()
analyze_node = AnalyzeSingleMessageNode()
load_node >> analyze_node
single_message_flow = Flow(start=load_node)

# --- Create the BatchFlow to run the above Flow for multiple sources ---
class ProcessSourcesBatch(BatchFlow):
    def prep(self, shared):
        # Return a LIST of parameter dictionaries
        sources = shared.get("input_sources", []) # e.g., ["source1", "source2"]
        params_list = [{"message_source": src} for src in sources]
        print(f"\nProcessSourcesBatch: Preparing runs for sources: {sources}")
        return params_list # e.g., [{'message_source': 'source1'}, {'message_source': 'source2'}]

    def post(self, shared, param_list_from_prep, _):
        # This runs ONCE after ALL the sub-flow runs are done
        print("\nProcessSourcesBatch: All sources processed.")
        return "default"

# --- Put it together: Wrap the single_message_flow in the BatchFlow ---
process_all_sources_flow = ProcessSourcesBatch(start=single_message_flow)

# --- Run it ---
shared_data = {"input_sources": ["source1", "source2"]}
print("Running ProcessSourcesBatch Flow...")
process_all_sources_flow.run(shared_data)
print("\nFinal shared data:")
print(shared_data)

# Expected Output:
# Running ProcessSourcesBatch Flow...
#
# ProcessSourcesBatch: Preparing runs for sources: ['source1', 'source2']
#
# --- Start Run 1 (params={'message_source': 'source1'}) ---
#   LoadMessageNode: Loading from 'source1'...
#   AnalyzeSingleMessageNode: Analyzing 'PocketFlow is great!'...
#     Analyzing: 'PocketFlow is great!'
#   AnalyzeSingleMessageNode: Stored sentiment 'NEUTRAL' for source1
# --- End Run 1 ---
#
# --- Start Run 2 (params={'message_source': 'source2'}) ---
#   LoadMessageNode: Loading from 'source2'...
#   AnalyzeSingleMessageNode: Analyzing 'This is challenging.'...
#     Analyzing: 'This is challenging.'
#   AnalyzeSingleMessageNode: Stored sentiment 'NEUTRAL' for source2
# --- End Run 2 ---
#
# ProcessSourcesBatch: All sources processed.
#
# Final shared data:
# {'input_sources': ['source1', 'source2'], 'all_sentiments': {'source1': 'NEUTRAL', 'source2': 'NEUTRAL'}}
```

Notice how the `LoadMessageNode -> AnalyzeSingleMessageNode` sequence ran twice? The first time, the `params` dictionary available to the nodes was `{'message_source': 'source1'}`, and the second time it was `{'message_source': 'source2'}`. The `BatchFlow` managed these repeated runs based on the list returned by its `prep` method.

## Under the Hood: How Batching Works

Let's peek behind the curtain to see how PocketFlow handles these batch operations.

### `BatchNode` Internals

When a `BatchNode`'s `_run` method is called (usually by a [Flow](01_flow.md)), the magic happens primarily in its `_exec` method:

1.  **`prep` Called:** First, your `prep(shared)` method is called to get the list (or iterator) of items.
2.  **Looping `_exec`:** The `BatchNode`'s internal `_exec` method then iterates through each `item` in the list returned by `prep`.
3.  **Call Base `_exec`:** For *each item*, it calls the `_exec` method of its parent class (usually the standard `Node`'s `_exec`, which handles retries and fallbacks for that single item).
4.  **Collect Results:** It collects the return value from each of these individual base `_exec` calls into a new list (`exec_res_list`).
5.  **Return List:** Finally, the `BatchNode`'s `_exec` returns the complete list of results.
6.  **`post` Called:** Your `post(shared, prep_res, exec_res_list)` method is then called with the original items and the collected list of results.

Here's a simplified sequence diagram:

```mermaid
sequenceDiagram
    participant Runner as Flow or node.run()
    participant BatchNodeInstance as BatchNode
    participant Prep as prep()
    participant ExecInternal as _exec() (BatchNode)
    participant BaseExec as super()._exec() (Node)
    participant Post as post()

    Runner->>BatchNodeInstance: _run(shared)
    BatchNodeInstance->>Prep: prep(shared)
    Prep-->>BatchNodeInstance: returns item_list [item1, item2]
    BatchNodeInstance->>ExecInternal: _exec(item_list) # Internal BatchNode logic
    loop For Each Item
        ExecInternal->>BaseExec: _exec(item) # Call Node's exec for one item
        BaseExec-->>ExecInternal: returns result_item
    end
    ExecInternal-->>BatchNodeInstance: returns result_list [result1, result2]
    BatchNodeInstance->>Post: post(shared, item_list, result_list)
    Post-->>BatchNodeInstance: returns action
    BatchNodeInstance-->>Runner: returns action
```

The relevant code in `pocketflow/__init__.py` shows this loop:

```python
# Inside pocketflow/__init__.py (Simplified)
class BatchNode(Node):
    # This overrides the Node's _exec method
    def _exec(self, items):
        # 'items' is the list returned by prep()
        # It calls the parent's _exec (super()._exec) for each item
        # using a list comprehension to build the result list.
        return [super(BatchNode, self)._exec(i) for i in (items or [])]

# class Node(BaseNode):
#     ... has its own _exec that handles retries/fallback for one item ...
```

### `BatchFlow` Internals

When a `BatchFlow`'s `run` (or internal `_run`) method is called:

1.  **`prep` Called:** Your `BatchFlow`'s `prep(shared)` method is called to get the list of parameter dictionaries (e.g., `[p1, p2]`).
2.  **Looping `_orch`:** The `BatchFlow` then iterates through each `params_dict` (`p1`, `p2`, ...) in the list.
3.  **Call `_orch`:** For *each* `params_dict`, it calls the underlying `Flow`'s orchestration method (`_orch`). Crucially, it passes the current `params_dict` along. The `_orch` method (which we saw in [Chapter 1: Flow](01_flow.md)) is responsible for running the sequence of nodes in the sub-flow, making sure those nodes have access to the parameters for *this specific run*.
4.  **`post` Called:** After the loop finishes (meaning the sub-flow has executed once for each parameter set), the `BatchFlow`'s `post(shared, prep_res, None)` method is called.

Here's a simplified sequence diagram:

```mermaid
sequenceDiagram
    participant Client
    participant BatchFlowInstance as BatchFlow
    participant Prep as prep()
    participant Orch as _orch() (Flow logic)
    participant SubFlowNodes as Underlying Flow Nodes

    Client->>BatchFlowInstance: run(shared)
    BatchFlowInstance->>Prep: prep(shared)
    Prep-->>BatchFlowInstance: returns params_list [p1, p2]

    loop For Each Params (p) in params_list
        BatchFlowInstance->>Orch: _orch(shared, p) # Call sub-flow orchestrator with specific params
        Note over Orch,SubFlowNodes: Sub-Flow runs start-to-finish for params 'p'
        Orch-->>BatchFlowInstance: returns final_action_for_run
    end

    BatchFlowInstance->>BatchFlowInstance: post(shared, params_list, None) # Post after all runs
    BatchFlowInstance-->>Client: final action from post
```

The relevant code in `pocketflow/__init__.py`:

```python
# Inside pocketflow/__init__.py (Simplified)
class BatchFlow(Flow):
    # This overrides the Flow's _run method
    def _run(self, shared):
        # 1. Call BatchFlow's prep to get the list of param dicts
        param_dicts_list = self.prep(shared) or []

        # 2. Loop through each parameter dictionary
        for batch_params in param_dicts_list:
            # Merge flow's base params with batch-specific params
            current_run_params = {**self.params, **batch_params}
            # 3. Call the core orchestration method (_orch) for the sub-flow
            #    passing the specific parameters for this run.
            self._orch(shared, current_run_params)

        # 4. Call BatchFlow's post after all runs are done
        #    (exec_res is None as results are usually in 'shared')
        return self.post(shared, param_dicts_list, None)

# class Flow(BaseNode):
#     ... has the _orch method that runs nodes sequentially ...
```

## Conclusion

You've now learned about **Batch Processing** in PocketFlow, a powerful way to handle repetitive tasks efficiently!

*   **`BatchNode`** is ideal when a *single node* needs to process a list of items. Its `prep` returns the list, `exec` runs for each item, and `post` gets all the results. (Think: One worker, one box of items).
*   **`BatchFlow`** is used when you need to run an *entire multi-step flow* multiple times with different starting parameters. Its `prep` returns a list of parameter dictionaries, and the underlying flow executes once for each dictionary. (Think: Running the whole assembly line multiple times for different orders).

These tools help you write cleaner, more scalable workflows when dealing with multiple data points.

So far, our flows have run sequentially – one step after another. But what if some steps, like calling external APIs, take a long time? Waiting for them can slow everything down. How can we perform tasks concurrently?

Get ready for the next step in optimizing your workflows: [Chapter 6: Async Processing (AsyncNode / AsyncFlow)](06_async_processing__asyncnode___asyncflow_.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)