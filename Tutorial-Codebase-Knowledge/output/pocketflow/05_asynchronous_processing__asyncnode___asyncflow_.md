# Chapter 5: Asynchronous Processing (AsyncNode / AsyncFlow)

In [Chapter 4: Design Patterns (Agent, RAG, Workflow, etc.)](04_design_patterns__agent__rag__workflow__etc__.md), we saw how to combine [Nodes](02_node.md) and [Flows](01_flow.md) to build common application structures. However, all the examples we've seen so far have been *synchronous*. This means each step in the [Flow](01_flow.md) must fully complete before the next one can start.

But what if a step involves waiting for something slow? Imagine a [Node](02_node.md) that needs to:
*   Call an external API (like fetching weather data or asking an LLM a question).
*   Query a database.
*   Wait for a user to type something.

In a normal synchronous flow, the entire application would *freeze* during these waits. Nothing else could happen. It's like a chef who puts a cake in the oven and then just stands there watching it bake for an hour, instead of preparing the frosting while waiting.

Wouldn't it be better if our application could start a slow task, and then work on something else (or be ready for other requests) while waiting for the slow task to finish? This is where **Asynchronous Processing** comes in, enabled by `AsyncNode` and `AsyncFlow`.

## What's the Problem with Waiting?

Let's consider a simple task:
1.  Fetch some data from a website (this might take a few seconds).
2.  Process the data.

If we use a regular [Node](02_node.md) for step 1, the whole PocketFlow application will pause during the fetch. If this was part of a larger system (like a web server handling multiple users), this pause would prevent it from handling other requests.

## The Solution: `AsyncNode` and `AsyncFlow`

PocketFlow provides special versions of [Node](02_node.md) and [Flow](01_flow.md) designed for these waiting scenarios:

*   **`AsyncNode`**: A Node that can perform waiting tasks (like network requests or pauses) using Python's `async` and `await` keywords. It knows how to "yield" control while waiting, allowing other things to run.
*   **`AsyncFlow`**: A Flow specifically designed to manage and run `AsyncNode`s. It understands how to handle the "yielding" and ensures the flow continues correctly when the waiting task is done.

**Analogy:** Think of a regular `Node` as a worker who, when given a slow task (like waiting for a delivery), just stands at the door doing nothing else until it arrives. An `AsyncNode` is like a worker who orders the delivery, gets a notification promise, and then goes back to doing other paperwork until the delivery driver actually rings the bell. The `AsyncFlow` is the manager who knows how to handle these workers who might pause and resume their tasks.

## Introducing `AsyncNode`: The Non-Blocking Worker

An `AsyncNode` looks very similar to a regular [Node](02_node.md), but its core methods (`prep`, `exec`, `post`) are defined using `async def` and can use the `await` keyword.

*   **`async def prep_async(self, shared)`**: Asynchronously prepares data.
*   **`async def exec_async(self, prep_res)`**: Asynchronously performs the main task.
*   **`async def post_async(self, shared, prep_res, exec_res)`**: Asynchronously processes results and determines the next action.

The key is `await`. When an `AsyncNode` `await`s something (like `await asyncio.sleep(2)` to wait for 2 seconds, or `await fetch_data_from_api()`), it signals to the `AsyncFlow`, "I'm going to wait here for a bit. Feel free to run something else while I wait!"

**Use Case: Fetching Data Asynchronously**

Let's create a simple `AsyncNode` that simulates fetching data by waiting for 1 second.

```python
import asyncio
from pocketflow import AsyncNode

class FetchDataAsync(AsyncNode):
    # Use async def for methods
    async def prep_async(self, shared):
        print("FetchDataAsync - Prep: Getting ready to fetch...")
        # Simulate getting parameters if needed
        return "http://example.com/data" # Dummy URL

    async def exec_async(self, url):
        print(f"FetchDataAsync - Exec: Starting fetch from {url}...")
        # Use await to pause without blocking!
        # This simulates a 1-second network call
        await asyncio.sleep(1)
        print("FetchDataAsync - Exec: ...Fetch finished!")
        # Return the fetched data (dummy data here)
        return {"data": "some valuable info"}

    async def post_async(self, shared, prep_res, exec_res):
        print("FetchDataAsync - Post: Storing fetched data...")
        # Store the result in the shared store
        shared['fetched_data'] = exec_res
        # Return the action for the flow
        return "data_fetched"
```

*   Notice the `async def` for all methods.
*   `await asyncio.sleep(1)` pauses the `exec_async` method for 1 second, but crucially, it *allows other asynchronous tasks* to run during this pause if the `AsyncFlow` manages them.
*   It still uses the [Shared Store](03_shared_store.md) (`shared`) just like a regular [Node](02_node.md).

## Introducing `AsyncFlow`: The Async-Aware Manager

You cannot run an `AsyncNode` directly within a regular [Flow](01_flow.md). You need an `AsyncFlow` to manage the `async`/`await` mechanics.

An `AsyncFlow`:
*   Can contain both `AsyncNode`s and regular `Node`s.
*   Must be run using its `run_async(shared)` method (not `run()`).
*   Typically, you call `asyncio.run(flow.run_async(shared))` to start the whole asynchronous process.

Let's create a simple flow with our `FetchDataAsync` node and a regular `Node` to process the result.

**1. Define the Nodes:**

```python
# (FetchDataAsync node from above)

# A REGULAR (synchronous) Node to process the data
from pocketflow import Node

class ProcessData(Node):
    def prep(self, shared):
        print("ProcessData - Prep: Getting data from shared store")
        # Read data fetched by the previous async node
        return shared.get('fetched_data', {})

    def exec(self, data_dict):
        print("ProcessData - Exec: Processing the data...")
        processed = f"Processed: {data_dict.get('data', 'N/A').upper()}"
        return processed

    def post(self, shared, prep_res, exec_res):
        print("ProcessData - Post: Storing processed result")
        shared['processed_result'] = exec_res
        # No specific action needed, end of flow
        return None
```

**2. Connect Nodes in an `AsyncFlow`:**

```python
# Create instances
fetch_node = FetchDataAsync()
process_node = ProcessData() # Can be a regular Node!

# Connect them using the action returned by fetch_node's post_async
fetch_node - "data_fetched" >> process_node

# Create the AsyncFlow
async_workflow = AsyncFlow(start=fetch_node)
```

*   Notice we use `AsyncFlow`.
*   The connection logic (`- "action" >>`) is the same as for a regular `Flow`. `AsyncFlow` knows how to handle transitions from `AsyncNode`s.

**3. Run the `AsyncFlow`:**

Running an asynchronous flow requires using Python's `asyncio` library.

```python
# Create the shared store
shared_data = {}

# Define an async function to run the flow
async def run_my_flow():
    print("Starting AsyncFlow...")
    # Use await with run_async()
    await async_workflow.run_async(shared_data)
    print("AsyncFlow finished.")

# Use asyncio.run() to execute the async function
if __name__ == "__main__":
    asyncio.run(run_my_flow())

# Check the final shared data
print(f"Final shared_data: {shared_data}")
```

*   We define an `async def run_my_flow()` function.
*   Inside it, we call `await async_workflow.run_async(shared_data)`. This starts the flow and waits *asynchronously* for it to complete.
*   `asyncio.run(run_my_flow())` is the standard way to kick off the main asynchronous task.

**Example Output:**

```
Starting AsyncFlow...
FetchDataAsync - Prep: Getting ready to fetch...
FetchDataAsync - Exec: Starting fetch from http://example.com/data...
# <<<--- PAUSE for 1 second here, but other async tasks COULD run --->>>
FetchDataAsync - Exec: ...Fetch finished!
FetchDataAsync - Post: Storing fetched data...
ProcessData - Prep: Getting data from shared store
ProcessData - Exec: Processing the data...
ProcessData - Post: Storing processed result
AsyncFlow finished.
Final shared_data: {'fetched_data': {'data': 'some valuable info'}, 'processed_result': 'Processed: SOME VALUABLE INFO'}
```

The flow executed correctly! The `FetchDataAsync` node paused during its simulated fetch, and then the regular `ProcessData` node ran afterwards using the data placed in the `shared_data` by the `AsyncNode`. If there were other unrelated async tasks managed by `asyncio`, they could have made progress during that 1-second sleep.

## How Does It Work Internally? (A Peek Under the Hood)

The magic behind asynchronous processing lies in Python's `asyncio` library and how `AsyncFlow` interacts with it.

**Conceptual Walkthrough:**

1.  **Event Loop:** `asyncio` runs on an "event loop." Think of this as a coordinator that keeps track of tasks. Some tasks are ready to run, while others are waiting (e.g., waiting for network data, a timer).
2.  **`asyncio.run()`:** Starts the event loop and tells it to run your main async function (`run_my_flow` in our example).
3.  **`flow.run_async()`:** The `AsyncFlow` starts orchestrating. It finds the first node (`FetchDataAsync`).
4.  **`await node._run_async()`:** The `AsyncFlow` calls the `_run_async` method of the `AsyncNode`.
5.  **`await prep_async()`:** The `AsyncNode` calls `await self.prep_async()`. If this method itself uses `await` (like `await asyncio.sleep(0.1)`), it yields control back to the event loop.
6.  **`await exec_async()`:** The node calls `await self.exec_async()`. In our example, this hits `await asyncio.sleep(1)`.
7.  **Yielding Control:** When `await asyncio.sleep(1)` is encountered, the `exec_async` method pauses. It tells the event loop, "Wake me up in 1 second." Control returns *all the way back* to the event loop.
8.  **Event Loop Checks:** The event loop can now run other ready tasks (if any). If not, it waits until something is ready (like our 1-second timer expiring).
9.  **Resuming:** After 1 second, the event loop wakes up the paused `exec_async` method right where it left off.
10. **Execution Continues:** `exec_async` finishes, then `await post_async()` runs.
11. **Next Node:** The `AsyncFlow` gets the action ("data_fetched") and finds the next node (`ProcessData`).
12. **Handling Sync Nodes:** Since `ProcessData` is a *regular* `Node`, `AsyncFlow` simply calls its synchronous `_run(shared)` method directly. This runs `prep`, `exec`, `post` synchronously.
13. **Flow Ends:** The flow finishes, `run_async` completes, and `asyncio.run()` closes the event loop.

**Sequence Diagram:**

This diagram shows how the `AsyncFlow` awaits the `AsyncNode`'s execution, which involves awaiting its internal async methods.

```mermaid
sequenceDiagram
    participant User
    participant AsyncIOLoop as Event Loop
    participant MyFlow as AsyncFlow
    participant FetchNode as FetchDataAsync
    participant ProcessNode as ProcessData

    User->>AsyncIOLoop: asyncio.run(run_my_flow())
    AsyncIOLoop->>MyFlow: await run_async(shared)
    MyFlow->>FetchNode: await _run_async(shared)
    FetchNode->>FetchNode: await prep_async()
    FetchNode->>FetchNode: await exec_async()
    Note over FetchNode: contains 'await asyncio.sleep(1)'
    FetchNode-->>AsyncIOLoop: Yields control (pauses)
    AsyncIOLoop-->>AsyncIOLoop: (Runs other tasks or waits)
    AsyncIOLoop-->>FetchNode: Resumes after 1 sec
    FetchNode->>FetchNode: Finishes exec_async()
    FetchNode->>FetchNode: await post_async()
    FetchNode-->>MyFlow: Returns action="data_fetched"
    MyFlow->>ProcessNode: _run(shared) # Calls sync node directly
    Note over ProcessNode: Runs prep, exec, post synchronously
    ProcessNode-->>MyFlow: Returns action=None
    MyFlow-->>AsyncIOLoop: Flow finished, returns last action (None)
    AsyncIOLoop-->>User: asyncio.run() completes
```

**Code Snippets:**

Let's look at simplified code from `pocketflow/__init__.py` showing the `await` usage.

```python
# Simplified from pocketflow/__init__.py

class AsyncNode(Node):
    async def prep_async(self, shared): pass
    async def exec_async(self, prep_res): pass
    async def post_async(self, shared, prep_res, exec_res): pass

    # Internal run method for async nodes
    async def _run_async(self, shared):
        # Use await when calling the async methods
        p = await self.prep_async(shared)
        # _exec internally calls exec_async with retries
        e = await self._exec(p)
        return await self.post_async(shared, p, e)

    # Prevent calling the synchronous run method
    def _run(self, shared):
        raise RuntimeError("Use run_async for AsyncNode.")
    # Need run_async() for direct node testing
    async def run_async(self, shared):
        return await self._run_async(shared)


class AsyncFlow(Flow, AsyncNode): # Inherits from Flow and AsyncNode
    # Internal orchestrator for async flows
    async def _orch_async(self, shared, params=None):
        curr = self.start_node
        last_action = None
        while curr:
            # ... parameter handling ...
            # Check if the current node is async or sync
            if isinstance(curr, AsyncNode):
                # Use await for AsyncNodes
                last_action = await curr._run_async(shared)
            else:
                # Call sync nodes directly
                last_action = curr._run(shared)
            curr = self.get_next_node(curr, last_action)
        return last_action

    # Public method to run the async flow
    async def _run_async(self, shared):
        p = await self.prep_async(shared) # Flow's own prep
        o = await self._orch_async(shared) # Run the orchestration
        return await self.post_async(shared, p, o) # Flow's own post

    # Prevent calling the synchronous run method
    def run(self, shared):
        raise RuntimeError("Use run_async for AsyncFlow.")
    # Need run_async() to match Node API
    async def run_async(self, shared):
         return await self._run_async(shared)
```

The key parts are:
*   `AsyncNode._run_async` uses `await` to call `prep_async`, `_exec` (which calls `exec_async`), and `post_async`.
*   `AsyncFlow._orch_async` checks `isinstance(curr, AsyncNode)` to decide whether to `await curr._run_async(shared)` or just call `curr._run(shared)`.
*   The public interface is `flow.run_async(shared)`, which needs to be awaited.

## Conclusion

You've learned about asynchronous processing in PocketFlow!

*   It's crucial for handling tasks that involve **waiting** (like API calls, DB queries, user input) without freezing your application.
*   **`AsyncNode`** uses `async def` methods (`prep_async`, `exec_async`, `post_async`) and `await` to perform non-blocking operations.
*   **`AsyncFlow`** orchestrates `AsyncNode`s (and regular `Node`s) and must be run using `await flow.run_async()`.
*   This allows your application to remain responsive and potentially handle multiple things concurrently.

Using `AsyncNode` and `AsyncFlow` is essential when building interactive applications, agents that need to wait for tools, or workflows that interact heavily with external services.

Now, what if you have multiple *independent* tasks that could potentially run *at the same time* to speed things up even more? In the next chapter, we'll explore how PocketFlow handles this with [Parallel Processing (AsyncParallelBatchNode / AsyncParallelBatchFlow)](06_parallel_processing__asyncparallelbatchnode___asyncparallelbatchflow_.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)