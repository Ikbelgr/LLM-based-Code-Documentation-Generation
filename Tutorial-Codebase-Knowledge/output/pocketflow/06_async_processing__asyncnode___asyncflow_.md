# Chapter 6: Async Processing (AsyncNode / AsyncFlow)

In [Chapter 5: Batch Processing (BatchNode / BatchFlow)](05_batch_processing__batchnode___batchflow_.md), we learned how to efficiently process multiple items using `BatchNode` and `BatchFlow`. Those techniques are great for handling large volumes of data.

But what about tasks that involve *waiting*? Imagine your workflow needs to:
1.  Call an external service (like an AI model or a weather API) and wait for the response.
2.  Ask the user for input and wait for them to type something.
3.  Read a large file from a slow disk or network drive.

In a standard workflow, when a [Node](02_node.md) hits one of these waiting points, the *entire program* stops and waits. If the wait is long, your application becomes unresponsive. This is like a chef stopping everything in the kitchen just to wait for water to boil. It's inefficient!

This is the problem **Asynchronous Processing** solves. It allows your program to start a waiting task, and while waiting, switch to doing other useful work, coming back only when the waiting task is complete. It's like the chef starting the water boiling, then chopping vegetables while waiting.

In this chapter, you'll learn:

*   What `AsyncNode` is and how it handles waiting without blocking.
*   How `AsyncFlow` orchestrates these non-blocking nodes.
*   How to use Python's `async` and `await` keywords within PocketFlow.

Let's make our workflows more responsive!

## The Problem: Waiting Blocks Everything

Consider a simple workflow:

1.  **`FetchWeatherNode`**: Calls an online weather service (takes ~2 seconds).
2.  **`GenerateReportNode`**: Uses the weather data to create a report (takes ~0.1 seconds).
3.  **`DisplayReportNode`**: Shows the report to the user (takes ~0.1 seconds).

If we use regular [Nodes](02_node.md), the total time is roughly 2 + 0.1 + 0.1 = 2.2 seconds. During the 2 seconds the `FetchWeatherNode` is waiting for the network response, the entire program is idle. It can't do anything else, like respond to user clicks or process other requests in the background.

<div align="center">
  <img src="https://github.com/the-pocket/.github/raw/main/assets/sync-process.png?raw=true" width="400"/>
  <p><i>Figure: Synchronous (blocking) process. The whole system waits.</i></p>
</div>

We need a way for `FetchWeatherNode` to say, "Okay, I've sent the request, I'll wait for the reply now. In the meantime, system, feel free to do other things!"

## Meet `AsyncNode`: The Multitasking Worker

An **`AsyncNode`** is a special type of [Node](02_node.md) designed exactly for this purpose. It uses Python's built-in `asyncio` library and the `async`/`await` keywords.

Think of an `AsyncNode` as a worker who is excellent at multitasking. When they start a task that involves waiting (like waiting for a delivery), they don't just stand around idly. They make a note to check back later and immediately switch to another pending task (like organizing their tools). When the delivery finally arrives, they can pause the other task and handle the delivery.

How does an `AsyncNode` achieve this? Instead of the standard `prep`, `exec`, and `post` methods, it uses their `async` counterparts:

*   **`async def prep_async(self, shared)`**: Prepares data, potentially involving `await` for asynchronous operations (like reading from an async database).
*   **`async def exec_async(self, prep_res)`**: Performs the main task, often involving `await` for things like API calls (`await call_llm_async(...)`) or I/O (`await read_file_async(...)`).
*   **`async def post_async(self, shared, prep_res, exec_res)`**: Processes results and decides the next [Action](04_action.md), possibly involving `await` (like waiting for user confirmation: `await get_user_input(...)`).

The `async def` marks the method as asynchronous, and the `await` keyword tells Python, "This operation might take time; pause *this specific task* here, let the system do other things, and come back when it's done."

## Meet `AsyncFlow`: The Multitasking Manager

Just like a regular `Flow` manages regular `Nodes`, an **`AsyncFlow`** is needed to manage `AsyncNodes`.

Think of `AsyncFlow` as the manager who understands how to work with these multitasking `AsyncNode` workers. It knows how to run their `async` methods correctly and handle the `await` pauses efficiently.

An important feature is that an `AsyncFlow` can orchestrate *both* `AsyncNode`s and regular `Node`s. When it encounters an `AsyncNode`, it uses `await` to run its `_run_async` method. When it encounters a regular `Node`, it runs its standard `_run` method synchronously. This allows you to mix and match blocking and non-blocking tasks in your workflow.

## Example: Fetching Data Asynchronously

Let's build a simple workflow with an `AsyncNode` that simulates waiting for data.

```python
import asyncio # Python's library for async operations
from pocketflow import AsyncNode, AsyncFlow, Node

# Node 1: Simulates fetching data with a delay (Async)
class FetchDataAsyncNode(AsyncNode):
    async def exec_async(self, _): # No prep needed
        print("  FetchDataAsync: Starting to fetch data...")
        # Simulate waiting for a network request (non-blocking)
        await asyncio.sleep(1) # Pause this task for 1 sec
        print("  FetchDataAsync: ...Data received!")
        return {"data": "Weather is sunny!"}

    async def post_async(self, shared, _, fetch_result):
        print("  FetchDataAsync: Storing data.")
        shared["fetched_data"] = fetch_result
        return "default" # Go to next node

# Node 2: Processes data normally (Sync)
class ProcessDataNode(Node):
    def exec(self, _): # No prep needed
        print("  ProcessData: Processing the fetched data...")
        data = shared.get("fetched_data", {})
        processed = data.get("data", "Unknown").upper()
        return processed # Result for post

    def post(self, shared, _, processed_result):
        print(f"  ProcessData: Storing '{processed_result}'.")
        shared["processed_data"] = processed_result
        return "default"

# --- Create Nodes and Flow ---
fetch_node = FetchDataAsyncNode()
process_node = ProcessDataNode()

# Connect them
fetch_node >> process_node

# Use AsyncFlow because we have an AsyncNode
async_workflow = AsyncFlow(start=fetch_node)

# --- Run the AsyncFlow ---
shared_data = {}
print("Starting Async Workflow...")

# Running an AsyncFlow requires await or asyncio.run()
async def run_main():
    await async_workflow.run_async(shared_data)

# Use asyncio.run() to execute the async function
asyncio.run(run_main())

print("\nAsync Workflow Finished.")
print(f"Final shared data: {shared_data}")

# Expected Output:
# Starting Async Workflow...
#   FetchDataAsync: Starting to fetch data...
#   (Program pauses here for ~1 second, but could do other async work)
#   FetchDataAsync: ...Data received!
#   FetchDataAsync: Storing data.
#   ProcessData: Processing the fetched data...
#   ProcessData: Storing 'WEATHER IS SUNNY!'.
#
# Async Workflow Finished.
# Final shared data: {'fetched_data': {'data': 'Weather is sunny!'}, 'processed_data': 'WEATHER IS SUNNY!'}
```

Key things to notice:
1.  `FetchDataAsyncNode` inherits from `AsyncNode` and uses `async def` for its methods.
2.  `await asyncio.sleep(1)` simulates waiting without blocking the whole program.
3.  `ProcessDataNode` is a *regular* `Node`, but `AsyncFlow` can still run it after the `AsyncNode`.
4.  We needed to create an `AsyncFlow` to manage the `AsyncNode`.
5.  Running the `AsyncFlow` requires using its `run_async` method, typically called with `await` inside an `async def` function, which is then executed using `asyncio.run()`.

## Under the Hood: How Async Execution Works

When you `await` an operation inside an `async def` function, Python's `asyncio` event loop takes over.

1.  **Pause:** The event loop pauses the current task (e.g., your `exec_async` method) at the `await` point.
2.  **Switch:** It then looks for other asynchronous tasks that are ready to run and executes them.
3.  **Resume:** When the awaited operation (e.g., the `asyncio.sleep`, network call, or user input) completes, the event loop gets notified.
4.  **Continue:** At the next opportunity, the event loop resumes the original task right after the `await` statement where it paused.

<div align="center">
  <img src="https://github.com/the-pocket/.github/raw/main/assets/async-process.png?raw=true" width="500"/>
  <p><i>Figure: Asynchronous process. Tasks yield control while waiting.</i></p>
</div>

How does PocketFlow manage this with `AsyncFlow` and `AsyncNode`?

### Step-by-Step: `AsyncFlow` Running an `AsyncNode`

1.  **`_orch_async` Loop:** The `AsyncFlow`'s internal `_orch_async` method starts, identifying the current node.
2.  **Check Node Type:** It checks if the current node is an instance of `AsyncNode`.
3.  **Call `_run_async`:** If it *is* an `AsyncNode`, the `AsyncFlow` calls `await current_node._run_async(shared)`.
4.  **Inside `_run_async`:** The `AsyncNode`'s `_run_async` method executes:
    *   `prep_res = await self.prep_async(shared)`
    *   `exec_res = await self._exec(prep_res)` (Note: `_exec` internally handles retries and calls `await self.exec_async` or `await self.exec_fallback_async`)
    *   `action = await self.post_async(shared, prep_res, exec_res)`
    *   It returns the `action`.
5.  **Get Action:** The `AsyncFlow` receives the `action` returned by `_run_async`.
6.  **Find Next Node:** It uses the `action` to find the next node, just like a regular `Flow`.
7.  **Loop:** It continues the loop with the next node. If the next node is a *regular* `Node`, the `AsyncFlow` calls its standard `current_node._run(shared)` method instead of `_run_async`.

### Sequence Diagram

This diagram shows `AsyncFlow` running an `AsyncNode` followed by a regular `Node`:

```mermaid
sequenceDiagram
    participant AF as AsyncFlow
    participant AN as AsyncNode
    participant RN as RegularNode

    AF->>AF: Start _orch_async() loop (Node AN)
    AF->>AN: await _run_async(shared)
    AN->>AN: await prep_async()
    AN->>AN: await _exec() -> await exec_async()
    AN->>AN: await post_async()
    AN-->>AF: return Action "next"

    AF->>AF: Find next node for "next" (Node RN)
    AF->>RN: _run(shared) # Calls sync method
    RN->>RN: prep()
    RN->>RN: exec()
    RN->>RN: post()
    RN-->>AF: return Action "done"

    AF->>AF: Find next node for "done" (None)
    AF->>AF: End _orch_async() loop
```

### Code Dive: `AsyncFlow` and `AsyncNode` Internals

Let's look at simplified code from `pocketflow/__init__.py`:

```python
# Inside pocketflow/__init__.py (Simplified)

# --- AsyncNode ---
class AsyncNode(Node):
    # Defines the async methods (default implementations do nothing)
    async def prep_async(self, shared): pass
    async def exec_async(self, prep_res): pass
    async def exec_fallback_async(self, prep_res, exc): raise exc
    async def post_async(self, shared, prep_res, exec_res): pass

    # Internal _exec handles retries for async execution
    async def _exec(self, prep_res):
        for i in range(self.max_retries):
            try:
                return await self.exec_async(prep_res) # Await user's exec
            except Exception as e:
                if i == self.max_retries - 1:
                    return await self.exec_fallback_async(prep_res, e) # Await fallback
                if self.wait > 0:
                    await asyncio.sleep(self.wait) # Async wait

    # Internal run method for async nodes
    async def _run_async(self, shared):
        p = await self.prep_async(shared)    # Await prep
        e = await self._exec(p)              # Await exec (with retries)
        return await self.post_async(shared, p, e) # Await post

    # Prevent calling the sync _run on an AsyncNode
    def _run(self, shared): raise RuntimeError("Use run_async.")

# --- AsyncFlow ---
class AsyncFlow(Flow, AsyncNode): # Inherits from Flow and AsyncNode

    # Internal orchestration method for async flows
    async def _orch_async(self, shared, params=None):
        curr = copy.copy(self.start_node)
        p = (params or {**self.params})
        last_action = None

        while curr:
            curr.set_params(p)
            # *** Key difference: Check node type ***
            if isinstance(curr, AsyncNode):
                # Run async node using await _run_async
                last_action = await curr._run_async(shared)
            else:
                # Run regular node using sync _run
                last_action = curr._run(shared)

            # Find next node (same logic as Flow)
            curr = copy.copy(self.get_next_node(curr, last_action))
        return last_action

    # Public run method for async flows
    async def run_async(self, shared):
        # Simplified: Calls internal orchestration
        return await self._orch_async(shared)

    # Inherits post_async from AsyncNode if needed (for nested flows)
    async def post_async(self, shared, prep_res, exec_res): return exec_res
```

This shows how `AsyncFlow` checks the node type and calls either `await _run_async` or the regular `_run` method, allowing seamless integration of synchronous and asynchronous tasks.

## Conclusion

You've now unlocked the power of **Asynchronous Processing** in PocketFlow!

*   Use **`AsyncNode`** when your task involves **waiting** (network calls, I/O, user input) to prevent blocking the entire application.
*   Define `async def` methods (`prep_async`, `exec_async`, `post_async`) and use `await` for potentially long-running operations.
*   Use **`AsyncFlow`** to orchestrate workflows containing `AsyncNode`s (it can also run regular `Node`s).
*   Run your `AsyncFlow` using `await my_flow.run_async(shared_data)`.

Async processing makes your PocketFlow applications more responsive and efficient, especially when dealing with external services or user interactions.

We've covered the fundamental building blocks and patterns in PocketFlow. Now, how can we apply these concepts to build more complex, AI-driven applications?

Let's explore how PocketFlow can help structure sophisticated AI logic in [Chapter 7: Agentic Coding](07_agentic_coding.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)