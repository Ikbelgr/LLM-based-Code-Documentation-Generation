# Chapter 6: Parallel Processing (AsyncParallelBatchNode / AsyncParallelBatchFlow)

In [Chapter 5: Asynchronous Processing (AsyncNode / AsyncFlow)](05_asynchronous_processing__asyncnode___asyncflow_.md), we learned how `AsyncNode` and `AsyncFlow` help us handle tasks that involve waiting, like API calls, without freezing our application. An `AsyncNode` can start a slow task (like ordering a pizza online) and let other things happen while it waits for the result (the pizza delivery).

But what if you need to order *ten* pizzas from *ten different places*? Even with asynchronous processing, you'd still order them one after another: order pizza 1, wait; order pizza 2, wait; and so on. While the application isn't frozen, it still takes a long time because each order starts only after the previous one is placed.

Wouldn't it be faster to place all ten pizza orders *at the same time*? This is where **Parallel Processing** comes in! PocketFlow provides `AsyncParallelBatchNode` and `AsyncParallelBatchFlow` to run multiple asynchronous tasks concurrently, significantly speeding things up.

## What's the Goal? Doing Many Slow Things Faster

Imagine you have a list of 100 short text snippets, and you want to use an LLM API to summarize each one. Each API call takes about 1 second.

*   **Synchronous:** One call after another. Total time ≈ 100 seconds.
*   **Asynchronous (Sequential):** One call after another, but the app isn't frozen. Total time ≈ 100 seconds.
*   **Asynchronous + Parallel:** Start *all 100 API calls* around the same time. Since they mostly involve waiting for the API, they can overlap. Total time ≈ just over 1 second (plus some overhead)!

This is the power of parallel processing for tasks that spend most of their time waiting for external systems (like network requests or reading files). These are called **I/O-bound** tasks.

**(Note:** Because of how Python works (specifically, the Global Interpreter Lock or GIL), this parallelism is most effective for I/O-bound tasks, not for tasks that require heavy calculations on your computer's processor.)

## The Tools: `AsyncParallelBatchNode` and `AsyncParallelBatchFlow`

PocketFlow provides two main tools for this:

1.  **`AsyncParallelBatchNode`:** For running the *same asynchronous operation* on *multiple data items* concurrently.
2.  **`AsyncParallelBatchFlow`:** For running *multiple instances* of an *entire asynchronous sub-flow* concurrently, often with different starting parameters.

Let's look at each one.

### `AsyncParallelBatchNode`: Multiple Workers on One Batch

Think of `AsyncParallelBatchNode` like having a crate full of items (a "batch") and multiple workers ready. Instead of one worker processing item 1, then item 2, then item 3... you tell *all* workers to grab an item from the crate and start working on it *at the same time*.

This Node is designed to speed up the `exec_async` step when you have a list of inputs. It takes a list of items prepared by `prep_async`, and then runs `exec_async` for *each item* in that list concurrently using `asyncio.gather`.

**Use Case: Summarizing Multiple Texts in Parallel**

Let's create a Node that takes a list of texts and summarizes them concurrently using a (simulated) slow LLM call.

```python
import asyncio
import time
from pocketflow import AsyncParallelBatchNode, AsyncFlow

# Simulate an LLM call that takes 1 second
async def dummy_llm_call(prompt):
    print(f"  ...LLM call started for: '{prompt[:20]}...'")
    await asyncio.sleep(1) # Simulate waiting for the API
    print(f"  ...LLM call finished for: '{prompt[:20]}...'")
    return f"Summary of '{prompt[:20]}...'"

# Node that processes a batch of texts in PARALLEL
class ParallelSummarizer(AsyncParallelBatchNode):
    async def prep_async(self, shared):
        # Get the list of texts from the shared store
        texts_to_summarize = shared.get("texts", [])
        print(f"ParallelSummarizer - Prep: Got {len(texts_to_summarize)} texts.")
        # Return the list of texts for exec_async
        return texts_to_summarize

    async def exec_async(self, text_item):
        # This method runs CONCURRENTLY for each text_item
        prompt = f"Summarize this: {text_item}"
        # Each call waits 1 sec, but they run overlapping!
        summary = await dummy_llm_call(prompt)
        return summary # Return summary for this one item

    async def post_async(self, shared, prep_res, exec_res_list):
        # exec_res_list contains results from ALL concurrent calls
        print(f"ParallelSummarizer - Post: Got {len(exec_res_list)} summaries.")
        shared["summaries"] = exec_res_list
        return "summaries_done"

# --- How to run it ---
async def run_parallel_node():
    summarizer_node = ParallelSummarizer()
    # Use AsyncFlow to run the AsyncParallelBatchNode
    flow = AsyncFlow(start=summarizer_node)
    
    shared_data = {
        "texts": ["PocketFlow is great.", "Async makes things fast.", "Parallelism rules!"]
    }
    
    print("Starting parallel node run...")
    start_time = time.time()
    await flow.run_async(shared_data)
    end_time = time.time()
    print("Parallel node run finished.")
    
    print(f"Summaries: {shared_data.get('summaries')}")
    print(f"Total time: {end_time - start_time:.2f} seconds")

# Run the async function
if __name__ == "__main__":
    asyncio.run(run_parallel_node())
```

**Example Output:**

```
Starting parallel node run...
ParallelSummarizer - Prep: Got 3 texts.
  ...LLM call started for: 'Summarize this: Pock...'
  ...LLM call started for: 'Summarize this: Asyn...'
  ...LLM call started for: 'Summarize this: Paral...'
# <<< PAUSE for ~1 second while ALL calls wait concurrently >>>
  ...LLM call finished for: 'Summarize this: Pock...'
  ...LLM call finished for: 'Summarize this: Asyn...'
  ...LLM call finished for: 'Summarize this: Paral...'
ParallelSummarizer - Post: Got 3 summaries.
Parallel node run finished.
Summaries: ["Summary of 'Summarize this: Pock...'", "Summary of 'Summarize this: Asyn...'", "Summary of 'Summarize this: Paral...'"]
Total time: 1.01 seconds
```

Notice that even though we had 3 "1-second" LLM calls, the total time was only about 1 second! This is because `AsyncParallelBatchNode` ran the `exec_async` calls for each text concurrently.

### `AsyncParallelBatchFlow`: Multiple Assembly Lines Running Together

Now, imagine you have a more complex process (a sub-flow with multiple steps, like Load -> Process -> Save) and you want to run this *entire process* for several different starting conditions (e.g., for different input files) *at the same time*.

`AsyncParallelBatchFlow` acts like a manager overseeing multiple identical assembly lines. It gets a list of parameters from its `prep_async` method. For each set of parameters, it starts an independent run of its underlying `start_node` (which is usually another [AsyncFlow](05_asynchronous_processing__asyncnode___asyncflow_.md) or an [AsyncNode](05_asynchronous_processing__asyncnode___asyncflow_.md)). It runs all these flow instances concurrently using `asyncio.gather`.

**Use Case: Processing Multiple Image Files in Parallel**

Let's adapt the cookbook example (`pocketflow-parallel-batch-flow`) where we apply filters to several images. We want to process `image1.jpg` with `filterA`, `image2.jpg` with `filterB`, etc., all starting concurrently.

**1. Define the base flow (processing one image-filter pair):**

```python
from pocketflow import AsyncNode, AsyncFlow

# Dummy nodes for the image processing steps
class LoadImage(AsyncNode):
    async def prep_async(self, shared): pass
    async def exec_async(self, prep_res):
        # Uses self.params['image_path'] from the batch flow
        path = self.params['image_path']
        print(f"  Load: Loading {path}...")
        await asyncio.sleep(0.1) # Simulate load time
        return f"ImageData({path})"
    async def post_async(self, shared, prep_res, exec_res):
        shared['image_data'] = exec_res
        # Tell flow to go to the 'ApplyFilter' step (not shown)
        # For simplicity, assume it returns "apply_filter"
        return "apply_filter" 
        
# ... (Define dummy ApplyFilter and SaveImage nodes similarly) ...
# Assume ApplyFilter takes self.params['filter']
# Assume they connect like: LoadImage - "apply_filter" >> ApplyFilter - "save" >> SaveImage

# --- Create the sub-flow for ONE image/filter ---
# load_node = LoadImage()
# apply_node = ApplyFilter()
# save_node = SaveImage()
# load_node - "apply_filter" >> apply_node
# apply_node - "save" >> save_node
# single_image_flow = AsyncFlow(start=load_node) # This is the sub-flow
```

**2. Define the `AsyncParallelBatchFlow`:**

```python
from pocketflow import AsyncParallelBatchFlow

# This flow will run multiple instances of 'single_image_flow' in parallel
class ParallelImageProcessor(AsyncParallelBatchFlow):
    async def prep_async(self, shared):
        # Generate parameters for each image-filter combo
        images = shared.get("images", [])
        filters = shared.get("filters", [])
        params_list = []
        for img in images:
            for flt in filters:
                params_list.append({"image_path": img, "filter": flt})
        print(f"ParallelFlow - Prep: Generated {len(params_list)} tasks.")
        # Return list of parameter dicts for the sub-flow runs
        return params_list
        
    async def post_async(self, shared, prep_res, exec_res_list):
        # exec_res_list contains the final action from EACH parallel flow run
        # It's often None or not used if sub-flows modify 'shared' directly.
        print("ParallelFlow - Post: All parallel runs finished.")
        return "all_done"

# --- How to run it ---
async def run_parallel_flow():
    # Assume 'single_image_flow' is the AsyncFlow defined earlier
    # For this demo, let's use a single LoadImage node as the 'sub-flow'
    load_node = LoadImage() 
    
    # Create the parallel batch flow, starting the LoadImage node for each param set
    parallel_flow = ParallelImageProcessor(start=load_node) 
    
    shared_data = {
        "images": ["cat.jpg", "dog.jpg"],
        "filters": ["blur", "sepia"]
    } # This means 4 parallel tasks: (cat, blur), (cat, sepia), (dog, blur), (dog, sepia)
    
    print("Starting parallel flow run...")
    start_time = time.time()
    await parallel_flow.run_async(shared_data)
    end_time = time.time()
    print("Parallel flow run finished.")
    print(f"Total time: {end_time - start_time:.2f} seconds")

# Run the async function
if __name__ == "__main__":
    asyncio.run(run_parallel_flow())
```

**Example Output:**

```
Starting parallel flow run...
ParallelFlow - Prep: Generated 4 tasks.
  Load: Loading cat.jpg...   # Task 1 starts (cat, blur)
  Load: Loading cat.jpg...   # Task 2 starts (cat, sepia)
  Load: Loading dog.jpg...   # Task 3 starts (dog, blur)
  Load: Loading dog.jpg...   # Task 4 starts (dog, sepia)
# <<< PAUSE for ~0.1 second while ALL loads happen concurrently >>>
ParallelFlow - Post: All parallel runs finished.
Parallel flow run finished.
Total time: 0.11 seconds 
```

Again, even though we had 4 tasks, each taking 0.1 seconds to load, the total time was only about 0.1 seconds because `AsyncParallelBatchFlow` started each sub-flow run (in this case, just the `LoadImage` node) concurrently. Each run received different parameters (`{"image_path": "cat.jpg", "filter": "blur"}`, etc.) via `self.params`.

## How Does Parallelism Work Internally? `asyncio.gather`

The magic behind both `AsyncParallelBatchNode` and `AsyncParallelBatchFlow` is `asyncio.gather`.

**Walkthrough (`AsyncParallelBatchNode`):**

1.  **`prep_async`:** Your node prepares a list of items (e.g., `["text1", "text2", "text3"]`).
2.  **`_exec` (Internal):** The node's internal `_exec` method receives this list.
3.  **Create Tasks:** For each `item` in the list, it creates an awaitable "task" by calling `self.exec_async(item)`. So it gets `[task_for_text1, task_for_text2, task_for_text3]`.
4.  **`asyncio.gather`:** It calls `await asyncio.gather(*tasks)`.
5.  **Concurrent Execution:** `asyncio.gather` tells the event loop to start running all these tasks concurrently. When one task hits an `await` (like our `await asyncio.sleep(1)`), it pauses and lets other tasks run.
6.  **Wait for All:** `asyncio.gather` waits until *all* the tasks in the list have finished.
7.  **Collect Results:** It collects the return values from each task into a list (e.g., `["summary1", "summary2", "summary3"]`).
8.  **`post_async`:** This list of results is passed to your `post_async` method.

**Walkthrough (`AsyncParallelBatchFlow`):**

The process is very similar, but instead of running `exec_async` for each item, it runs the *entire sub-flow orchestration* for each parameter set.

1.  **`prep_async`:** Your flow prepares a list of parameter dictionaries (e.g., `[{"file": "a.txt"}, {"file": "b.txt"}]`).
2.  **`_run_async` (Internal):** The flow's internal `_run_async` method receives this list.
3.  **Create Tasks:** For each `params_dict` in the list, it creates an awaitable "task" by calling `self._orch_async(shared, params_dict)` (the method that runs the sub-flow using those specific parameters).
4.  **`asyncio.gather`:** It calls `await asyncio.gather(*tasks)`.
5.  **Concurrent Execution:** `asyncio.gather` runs all these independent sub-flow orchestrations concurrently. Each sub-flow proceeds through its own nodes asynchronously.
6.  **Wait for All:** It waits until *all* the parallel sub-flow runs have completed.
7.  **Collect Results:** It collects the final action returned by each sub-flow run into a list.
8.  **`post_async`:** This list of final actions is passed to your flow's `post_async` method.

**Sequence Diagram (Simplified `AsyncParallelBatchNode`):**

```mermaid
sequenceDiagram
    participant Flow as AsyncFlow
    participant ParNode as AsyncParallelBatchNode
    participant Gather as asyncio.gather
    participant Exec1 as exec_async(item1)
    participant Exec2 as exec_async(item2)

    Flow->>ParNode: await _run_async(shared)
    ParNode->>ParNode: await prep_async()
    ParNode-->>ParNode: Returns items=[item1, item2]
    ParNode->>Gather: await asyncio.gather(exec_async(item1), exec_async(item2))
    Note over Gather: Starts Exec1 and Exec2 concurrently
    Gather->>Exec1: Run task 1
    Exec1-->>Gather: Pauses (e.g., await sleep)
    Gather->>Exec2: Run task 2
    Exec2-->>Gather: Pauses (e.g., await sleep)
    Note over Gather: Waits for tasks to resume and complete
    Exec1-->>Gather: Task 1 completes, returns result1
    Exec2-->>Gather: Task 2 completes, returns result2
    Gather-->>ParNode: Returns results=[result1, result2]
    ParNode->>ParNode: await post_async(shared, items, results)
    ParNode-->>Flow: Returns final action
```

**Code Snippets:**

Here are the relevant pieces from `pocketflow/__init__.py` showing `asyncio.gather`:

```python
# Simplified from pocketflow/__init__.py

class AsyncParallelBatchNode(AsyncNode, BatchNode):
    # Inherits prep_async, exec_async, post_async from AsyncNode
    # Overrides the internal _exec method
    async def _exec(self, items):
        # Creates a list of awaitables by calling the PARENT's _exec 
        # (which eventually calls YOUR exec_async) for each item.
        # Note: super(AsyncParallelBatchNode, self)._exec(i) ensures
        # retries etc. are handled for each parallel task too.
        tasks = [super(AsyncParallelBatchNode, self)._exec(i) for i in (items or [])]
        # Run all these tasks concurrently and gather results
        return await asyncio.gather(*tasks)

class AsyncParallelBatchFlow(AsyncFlow, BatchFlow):
    # Inherits prep_async, post_async from AsyncFlow
    # Overrides the internal _run_async method
    async def _run_async(self, shared): 
        # Prepare the list of parameters for parallel runs
        params_list = await self.prep_async(shared) or []
        # Create a list of awaitables by calling the internal orchestration
        # method (_orch_async) for each parameter set.
        tasks = [self._orch_async(shared, {**self.params, **bp}) for bp in params_list]
        # Run all sub-flow orchestrations concurrently
        # Note: We don't usually need the results of _orch_async directly
        await asyncio.gather(*tasks) 
        # Call the flow's post_async after all parallel runs are done
        return await self.post_async(shared, params_list, None) 
```

## Important Considerations

*   **Rate Limits:** Making dozens or hundreds of API calls in parallel is a great way to hit rate limits imposed by services (like LLM providers). You might need to add delays or use techniques like `asyncio.Semaphore` to limit concurrency if this becomes an issue.
*   **Task Independence:** The items processed by `AsyncParallelBatchNode` or the flows run by `AsyncParallelBatchFlow` should generally be independent. If task 2 needs the result from task 1 *before* it can start, parallel processing isn't the right fit for those specific tasks.
*   **Error Handling:** If one of the parallel tasks fails (e.g., one API call returns an error), `asyncio.gather` will typically raise that exception immediately, potentially cancelling other ongoing tasks. You might need to add error handling within your `exec_async` or sub-flow nodes to manage failures more gracefully if needed (e.g., catching exceptions and returning an error indicator instead of failing).

## Conclusion

You've learned how PocketFlow enables **Parallel Processing** to dramatically speed up I/O-bound batch operations!

*   Parallelism runs multiple asynchronous tasks **concurrently**, overlapping their waiting times.
*   **`AsyncParallelBatchNode`** runs `exec_async` concurrently for each item in a batch, ideal for applying the same async operation (like an API call) to many data points.
*   **`AsyncParallelBatchFlow`** runs multiple instances of an entire sub-flow concurrently with different parameters, ideal for complex processing pipelines applied to different starting conditions (like multiple files).
*   Both rely on `asyncio.gather` internally.
*   This is extremely useful for speeding up workflows that involve many slow, independent, I/O-bound steps like API calls or file operations.

So far, we've explored asynchronous and parallel processing. But what if your tasks aren't necessarily slow or I/O-bound, but you still want to process data in batches for efficiency or logical grouping, perhaps even synchronously?

In the next chapter, we'll look at PocketFlow's tools for purely synchronous batching: [Chapter 7: Batch Processing (BatchNode / BatchFlow)](07_batch_processing__batchnode___batchflow_.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)