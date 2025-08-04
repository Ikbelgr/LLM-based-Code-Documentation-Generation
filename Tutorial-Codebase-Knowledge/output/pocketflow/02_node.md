# Chapter 2: Node - The Specialized Worker

In [Chapter 1: Flow](01_flow.md), we learned about the `Flow` – the director that orchestrates our multi-step projects. But who actually *does* the work in each step? Meet the **Node**!

Think back to our automated greeter example:

1.  Get Name
2.  Generate Greeting
3.  Display Greeting

Each of these individual tasks needs a dedicated worker. In PocketFlow, that worker is called a `Node`.

In this chapter, you'll learn:

*   What a `Node` is and why it's the core building block.
*   The three essential steps every `Node` performs: `prep`, `exec`, and `post`.
*   How to create your own simple `Node`.
*   How to make your `Nodes` more robust with retries and error handling.

Let's get to know these essential workers!

## The Problem: Performing a Single Task

Imagine a factory assembly line. The factory manager (`Flow`) tells everyone what to do, but each station has a specialized worker performing one specific job – maybe one worker attaches a wheel, another paints the door, and another installs the engine.

In PocketFlow, we need a similar concept: a self-contained unit that performs *one specific task* within the larger workflow. This unit needs to know:

1.  What information does it need to start? (e.g., the user's name)
2.  What is the core task it performs? (e.g., creating a greeting message)
3.  What should it do with the result? (e.g., save the message)
4.  What should happen next in the overall workflow? (e.g., proceed to display the message)

This is exactly what a `Node` is designed for.

## Meet the Node: The Assembly Line Worker

A `Node` is the **smallest unit of work** in PocketFlow. It's like that specialized worker on the assembly line. Each `Node` focuses on doing one job well.

To keep things organized and predictable, every `Node` breaks its job down into three distinct steps:

1.  **`prep` (Prepare / Gather Materials):** Before starting work, the `Node` gathers everything it needs. This usually involves reading data from a shared space that all workers can access (we'll call this the [Shared Store](03_shared_store.md) in the next chapter).
2.  **`exec` (Execute / Do the Work):** This is where the main task happens. It could be processing data, calling an external service like a Large Language Model (LLM), or performing a calculation. Importantly, this step focuses *only* on the computation and doesn't directly interact with the shared data space.
3.  **`post` (Post-process / Put Away & Decide):** After the work is done, the `Node` takes the result, maybe cleans it up, and puts it back into the [Shared Store](03_shared_store.md). Crucially, it also decides what should happen next in the overall workflow by returning an instruction called an [Action](04_action.md) (which the `Flow` uses, as we saw in Chapter 1).

Here's a visual:

<div align="center">
  <img src="https://github.com/the-pocket/.github/raw/main/assets/node.png?raw=true" width="400"/>
</div>

This `prep -> exec -> post` structure helps keep your code clean and separates data handling (`prep`, `post`) from the core logic (`exec`).

## Creating Your First Node: The Greeter

Let's build a simple `Node` for our greeter example: one that generates the greeting message. We'll assume the user's name is already available in the shared data space.

```python
# Import the base Node class from PocketFlow
from pocketflow import Node

# Assume we have a function to call an LLM (or just format a string)
def generate_greeting_message(name):
    # In a real app, this might call OpenAI, Anthropic, etc.
    # For simplicity, we'll just create a string.
    print(f"  (Generating greeting for {name}...)")
    if not name:
        return "Hello there!"
    return f"Hello, {name}! Welcome to PocketFlow."

# Define our Node by inheriting from pocketflow.Node
class GenerateGreetingNode(Node):

    def prep(self, shared):
        # 1. PREPARE: Get the user's name from the shared data.
        # We'll learn more about 'shared' in the next chapter.
        user_name = shared.get("user_name", None) # Get name, default to None
        print(f"  GreetingNode: Preparing with name='{user_name}'")
        return user_name # Pass the name to the exec step

    def exec(self, user_name_from_prep):
        # 2. EXECUTE: Call our function to create the greeting.
        #    'user_name_from_prep' is whatever 'prep' returned.
        print(f"  GreetingNode: Executing...")
        greeting = generate_greeting_message(user_name_from_prep)
        return greeting # Pass the result to the post step

    def post(self, shared, user_name_from_prep, greeting_from_exec):
        # 3. POST-PROCESS: Store the result back in the shared data.
        #    'greeting_from_exec' is whatever 'exec' returned.
        print(f"  GreetingNode: Posting result='{greeting_from_exec}'")
        shared["greeting_message"] = greeting_from_exec

        # Decide what happens next. Returning "default" or None means
        # the Flow should follow the standard '>>' path.
        return "default" # Or just 'return None'

# --- How you might use it (often within a Flow) ---

# Create an instance of our Node
greeting_node = GenerateGreetingNode()

# Imagine we have our shared data dictionary
shared_data = {"user_name": "Alice"}

# You *can* run a node directly (prep->exec->post)
# but usually a Flow runs it for you.
print("Running GreetingNode directly...")
action_result = greeting_node.run(shared_data)
print(f"Node finished, returned action: '{action_result}'")
print(f"Shared data now: {shared_data}")

# Example Output:
# Running GreetingNode directly...
#   GreetingNode: Preparing with name='Alice'
#   GreetingNode: Executing...
#     (Generating greeting for Alice...)
#   GreetingNode: Posting result='Hello, Alice! Welcome to PocketFlow.'
# Node finished, returned action: 'default'
# Shared data now: {'user_name': 'Alice', 'greeting_message': 'Hello, Alice! Welcome to PocketFlow.'}
```

In this example:
1.  We define `GenerateGreetingNode` inheriting from `pocketflow.Node`.
2.  `prep` reads `"user_name"` from the `shared` dictionary.
3.  `exec` takes the name from `prep`'s return value and calls our helper function.
4.  `post` takes the greeting from `exec`'s return value and stores it in `shared` under `"greeting_message"`. It then returns `"default"`, telling the `Flow` (if one were running it) to proceed normally.

You don't have to implement all three methods (`prep`, `exec`, `post`). If a step isn't needed, just skip defining that method in your class.

## Making Nodes Robust: Handling Failures

What happens if the `exec` step fails? Maybe the LLM service is down, or there's a network glitch. By default, your `Flow` would crash. PocketFlow `Node`s have built-in ways to handle this gracefully:

*   **Retries:** You can tell a `Node` to automatically retry its `exec` step if it fails.
*   **Fallback:** If all retries fail, you can define a backup plan (`exec_fallback`) instead of just crashing.

Let's make our `GenerateGreetingNode` more robust. Imagine `generate_greeting_message` might sometimes fail randomly.

```python
import time
import random
from pocketflow import Node

# Simulate a sometimes-failing function
def generate_greeting_message_unreliable(name):
    print(f"  (Attempting to generate greeting for {name}...)")
    if random.random() < 0.6: # 60% chance of failure
        print("  (Oops! Failed to generate greeting this time.)")
        raise ConnectionError("Failed to connect to LLM service")
    print("  (Successfully generated greeting!)")
    return f"Hello, {name}! Glad the connection worked."

class RobustGreetingNode(Node):
    # Inherits from Node, methods prep/post are the same as before...
    def prep(self, shared):
        user_name = shared.get("user_name", "Guest")
        print(f"  RobustGreetingNode: Preparing with name='{user_name}'")
        return user_name

    def exec(self, user_name_from_prep):
        # This is the step that might fail and will be retried.
        # We know which retry attempt we're on via self.cur_retry (0-based)
        print(f"  RobustGreetingNode: Executing (Attempt {self.cur_retry + 1}/{self.max_retries})")
        greeting = generate_greeting_message_unreliable(user_name_from_prep)
        return greeting

    def exec_fallback(self, user_name_from_prep, exception_that_occurred):
        # This runs ONLY if all retries in exec() fail.
        print(f"  RobustGreetingNode: All retries failed! Error: {exception_that_occurred}")
        print("  Executing fallback plan...")
        # Return a safe default value instead of crashing
        return f"Sorry {user_name_from_prep}, we couldn't generate a custom greeting right now."

    def post(self, shared, prep_res, exec_res):
        # This runs regardless of whether exec() or exec_fallback() produced the result.
        print(f"  RobustGreetingNode: Posting result='{exec_res}'")
        shared["greeting_message"] = exec_res
        return "default"

# --- Create an instance with retries ---

# Try the exec step up to 3 times.
# If it fails, wait 1 second before the next try.
robust_node = RobustGreetingNode(max_retries=3, wait=1)

# --- Run it ---
shared_data = {"user_name": "Bob"}
print("\nRunning RobustGreetingNode...")
action_result = robust_node.run(shared_data) # This will now retry on failure!
print(f"Robust node finished, returned action: '{action_result}'")
print(f"Shared data now: {shared_data}")

# Example Output (if it fails twice then succeeds):
# Running RobustGreetingNode...
#   RobustGreetingNode: Preparing with name='Bob'
#   RobustGreetingNode: Executing (Attempt 1/3)
#     (Attempting to generate greeting for Bob...)
#     (Oops! Failed to generate greeting this time.)
#   RobustGreetingNode: Executing (Attempt 2/3)
#     (Attempting to generate greeting for Bob...)
#     (Oops! Failed to generate greeting this time.)
#   RobustGreetingNode: Executing (Attempt 3/3)
#     (Attempting to generate greeting for Bob...)
#     (Successfully generated greeting!)
#   RobustGreetingNode: Posting result='Hello, Bob! Glad the connection worked.'
# Robust node finished, returned action: 'default'
# Shared data now: {'user_name': 'Bob', 'greeting_message': 'Hello, Bob! Glad the connection worked.'}

# Example Output (if it fails all 3 times):
# Running RobustGreetingNode...
#   RobustGreetingNode: Preparing with name='Bob'
#   RobustGreetingNode: Executing (Attempt 1/3)
#     (Attempting to generate greeting for Bob...)
#     (Oops! Failed to generate greeting this time.)
#   RobustGreetingNode: Executing (Attempt 2/3)
#     (Attempting to generate greeting for Bob...)
#     (Oops! Failed to generate greeting this time.)
#   RobustGreetingNode: Executing (Attempt 3/3)
#     (Attempting to generate greeting for Bob...)
#     (Oops! Failed to generate greeting this time.)
#   RobustGreetingNode: All retries failed! Error: Failed to connect to LLM service
#   Executing fallback plan...
#   RobustGreetingNode: Posting result='Sorry Bob, we couldn't generate a custom greeting right now.'
# Robust node finished, returned action: 'default'
# Shared data now: {'user_name': 'Bob', 'greeting_message': "Sorry Bob, we couldn't generate a custom greeting right now."}
```

By setting `max_retries` when creating the `Node` instance, PocketFlow automatically handles the retry logic around your `exec` method. If all attempts fail, it then calls your `exec_fallback` method (if you defined one) to allow for a graceful failure.

## How Nodes Fit into a Flow (Recap)

Remember from [Chapter 1: Flow](01_flow.md) how we connected steps?

```python
# From Chapter 1
get_data_node >> process_data_node
review_node - "approved" >> payment_node
```

The `Flow` runs a `Node` (like our `GenerateGreetingNode`). When the `Node`'s `post` method finishes, it returns an [Action](04_action.md) string (e.g., `"default"`, `"approved"`, `"needs_revision"`). The `Flow` then uses this action string to look up the connections (`>>` or `- "action" >>`) you defined and determines which `Node` to run next.

## Under the Hood: How `node.run()` Works

You usually won't call `my_node.run()` directly; the `Flow` does it for you. But understanding what happens inside is helpful. When a `Node` is run, PocketFlow orchestrates the `prep -> exec -> post` sequence, including the retry logic.

Here's a simplified step-by-step:

1.  **Call `_run`:** The process starts (either by you calling `run` or the `Flow` calling `_run`).
2.  **Execute `prep`:** The `node.prep(shared)` method is called. Its return value (`prep_res`) is saved.
3.  **Execute `_exec` (Internal):** This is PocketFlow's internal method that manages retries and fallbacks.
    *   It enters a loop that runs up to `max_retries` times.
    *   Inside the loop, it calls *your* `node.exec(prep_res)`.
    *   If `exec` succeeds, the loop breaks, and the result (`exec_res`) is saved.
    *   If `exec` raises an exception:
        *   If retries are left, it waits (`time.sleep(wait)`) and tries again.
        *   If no retries are left, it calls *your* `node.exec_fallback(prep_res, exception)`. The return value of `exec_fallback` becomes the `exec_res`. If you didn't define `exec_fallback`, the original exception is raised.
4.  **Execute `post`:** The `node.post(shared, prep_res, exec_res)` method is called with the results from `prep` and the final result from `_exec`.
5.  **Return Action:** The value returned by `post` is the final result of the `_run` call (this is the [Action](04_action.md) string the `Flow` uses).

Here's a sequence diagram showing the flow with retries and fallback:

```mermaid
sequenceDiagram
    participant Runner as Flow or node.run()
    participant NodeInstance as Node
    participant Prep as prep()
    participant ExecInternal as _exec() (PocketFlow)
    participant ExecUser as exec() / exec_fallback() (Your Code)
    participant Post as post()

    Runner->>NodeInstance: _run(shared)
    NodeInstance->>Prep: prep(shared)
    Prep-->>NodeInstance: returns prep_res
    NodeInstance->>ExecInternal: _exec(prep_res)
    ExecInternal->>ExecUser: exec(prep_res) # Attempt 1
    alt Execution Fails & Retries Left
        ExecUser-->>ExecInternal: raises Exception
        ExecInternal->>ExecInternal: Wait if self.wait > 0
        ExecInternal->>ExecUser: exec(prep_res) # Attempt 2..N
    else Execution Succeeds
        ExecUser-->>ExecInternal: returns exec_res_ok
    else Execution Fails & No Retries Left
        ExecUser-->>ExecInternal: raises Exception
        ExecInternal->>ExecUser: exec_fallback(prep_res, exception)
        ExecUser-->>ExecInternal: returns fallback_res
    end
    ExecInternal-->>NodeInstance: returns final exec_res
    NodeInstance->>Post: post(shared, prep_res, final exec_res)
    Post-->>NodeInstance: returns action
    NodeInstance-->>Runner: returns action
```

The core logic for this lives in the `BaseNode` and `Node` classes within PocketFlow's source code (`pocketflow/__init__.py`):

```python
# Inside pocketflow/__init__.py (Simplified view)

class BaseNode:
    # ... other methods ...
    def prep(self, shared): pass # Default: do nothing
    def exec(self, prep_res): pass # Default: do nothing
    def post(self, shared, prep_res, exec_res): pass # Default: do nothing

    # Internal method that PocketFlow uses (simplified)
    def _run(self, shared):
        prep_result = self.prep(shared)
        # Calls the potentially retrying _exec method (defined in Node)
        exec_result = self._exec(prep_result)
        action = self.post(shared, prep_result, exec_result)
        # Default action is "default" if post returns None
        return action if action is not None else "default"

    # Public method you could call (usually Flow calls _run)
    def run(self, shared):
        # ... (may have checks, like warning if successors exist) ...
        return self._run(shared)

class Node(BaseNode):
    def __init__(self, max_retries=1, wait=0):
        super().__init__()
        self.max_retries = max_retries
        self.wait = wait
        self.cur_retry = 0 # Track current retry count

    def exec_fallback(self, prep_res, exc):
        # Default fallback: just raise the error that occurred
        raise exc

    # Internal execution wrapper that handles retries/fallback
    def _exec(self, prep_res):
        for self.cur_retry in range(self.max_retries):
            try:
                # Try running the user's exec method
                return self.exec(prep_res)
            except Exception as e:
                # If it's the last attempt, call fallback
                if self.cur_retry == self.max_retries - 1:
                    return self.exec_fallback(prep_res, e)
                # Otherwise, wait if needed before the next loop iteration
                if self.wait > 0:
                    time.sleep(self.wait)
        # Should not be reachable if max_retries >= 1
```

You don't need to memorize the internal code, but seeing the structure reinforces the `prep -> _exec (with retries/fallback) -> post` flow and how your `exec` and `exec_fallback` methods fit in.

## Conclusion

You've now met the **Node**, the fundamental worker in PocketFlow!

*   Nodes are the smallest unit of work, performing specific tasks.
*   They follow a clear **`prep -> exec -> post`** structure, separating data preparation, core execution, and result handling.
*   You can make Nodes robust using `max_retries` and `wait` for automatic retries on failure.
*   You can provide graceful error handling using `exec_fallback`.
*   The `post` method returns an [Action](04_action.md), which the [Flow](01_flow.md) uses to determine the next step.

Nodes are the heart of getting things done in PocketFlow. But how do they share information like the "user\_name" or the resulting "greeting\_message"? That's where the [Shared Store](03_shared_store.md) comes in.

Ready to learn how Nodes communicate? Let's move on to [Chapter 3: Shared Store](03_shared_store.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)