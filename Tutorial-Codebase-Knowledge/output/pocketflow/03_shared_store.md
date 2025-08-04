# Chapter 3: Shared Store - The Workflow's Whiteboard

In [Chapter 1: Flow](01_flow.md), we saw how the `Flow` directs the overall process. In [Chapter 2: Node](02_node.md), we learned about the `Node` – the worker performing a single task using its `prep -> exec -> post` cycle.

But how does one worker pass its results to the next? If `GetUserNameNode` gets the user's name, how does `GenerateGreetingNode` access that name to create a personalized message? They need a common place to exchange information.

This is where the **Shared Store** comes in. Think of it as the central **whiteboard** or **message board** for your workflow.

In this chapter, you'll learn:

*   What the Shared Store is and why it's crucial for communication.
*   How Nodes read from and write to the Shared Store.
*   How to use a simple Python dictionary as your Shared Store.
*   How the Shared Store separates data from Node logic.

Let's learn how our Nodes talk to each other!

## The Problem: Passing the Baton

Imagine a relay race. The first runner runs their leg and needs to pass the baton to the second runner. Without that baton pass, the second runner can't continue the race.

In our PocketFlow workflows, data is the baton. One `Node` produces some data (like the user's name), and the next `Node` needs that data to do its job (like generating a greeting).

Consider our greeter workflow again:

1.  `GetUserNameNode`: Asks for the user's name.
2.  `GenerateGreetingNode`: Creates a message like "Hello, [Name]!".
3.  `DisplayGreetingNode`: Shows the message.

`GenerateGreetingNode` *needs* the name obtained by `GetUserNameNode`. How do we pass this information smoothly and reliably?

## Meet the Shared Store: The Central Hub

The **Shared Store** is the central communication hub for all [Nodes](02_node.md) within a `Flow`. It acts like that shared whiteboard:

*   A `Node` can **read** information from the whiteboard (`prep` step) that previous Nodes have written.
*   A `Node` can **write** its results onto the whiteboard (`post` step) for subsequent Nodes to use.

Typically, the Shared Store is just a standard **Python dictionary**. You create this dictionary *before* running your `Flow` and pass it in. PocketFlow ensures that the *same* dictionary is accessible to every `Node` during that specific run of the `Flow`.

<div align="center">
  <img src="https://github.com/the-pocket/.github/raw/main/assets/communication.png?raw=true" width="500"/>
</div>

This approach has a key benefit: it **separates the data from the compute logic**. Your Nodes focus on their specific tasks (`exec` step), while data handling happens predictably in `prep` (reading) and `post` (writing).

## Using the Dictionary as a Shared Store

Let's revisit our `GenerateGreetingNode` from [Chapter 2: Node](02_node.md) and see how it uses the `shared` dictionary. We'll also create a simple `GetUserNameNode` that puts the name *into* the shared store.

```python
# Import the base Node class
from pocketflow import Node, Flow

# Node 1: Gets the user's name (simulated)
class GetUserNameNode(Node):
    def post(self, shared, prep_res, exec_res):
        # No 'prep' or 'exec' needed for this simple node.
        # In 'post', we write the name directly into the shared dict.
        user_name = "Bob" # Simulate getting the name
        print(f"  GetUserNameNode: Putting name '{user_name}' into shared store.")
        shared["user_name"] = user_name
        # Return "default" to proceed to the next node
        return "default"

# Node 2: Generates the greeting (modified from Chapter 2)
class GenerateGreetingNode(Node):
    def prep(self, shared):
        # 1. PREPARE: Read the user's name FROM the shared store.
        user_name = shared.get("user_name", "Guest") # Default to "Guest"
        print(f"  GenerateGreetingNode: Reading name='{user_name}' from shared store.")
        return user_name # Pass name to 'exec'

    def exec(self, name_from_prep):
        # 2. EXECUTE: Create the greeting (logic is unchanged).
        print(f"  GenerateGreetingNode: Generating greeting...")
        greeting = f"Hello, {name_from_prep}! Welcome."
        return greeting # Pass greeting to 'post'

    def post(self, shared, name_from_prep, greeting_from_exec):
        # 3. POST-PROCESS: Write the result TO the shared store.
        print(f"  GenerateGreetingNode: Putting greeting='{greeting_from_exec}' into shared store.")
        shared["greeting_message"] = greeting_from_exec
        return "default"

# --- Connect and Run ---

# Create instances of the Nodes
get_name = GetUserNameNode()
generate_greeting = GenerateGreetingNode()

# Connect them: get_name runs first, then generate_greeting
get_name >> generate_greeting

# Create the Flow, starting with get_name
greeting_flow = Flow(start=get_name)

# Create our Shared Store - just an empty dictionary!
shared_data = {}
print(f"Starting Flow. Initial shared data: {shared_data}")

# Run the Flow, passing in our shared_data dictionary
greeting_flow.run(shared_data)

print(f"Flow finished. Final shared data: {shared_data}")

# Expected Output:
# Starting Flow. Initial shared data: {}
#   GetUserNameNode: Putting name 'Bob' into shared store.
#   GenerateGreetingNode: Reading name='Bob' from shared store.
#   GenerateGreetingNode: Generating greeting...
#   GenerateGreetingNode: Putting greeting='Hello, Bob! Welcome.' into shared store.
# Flow finished. Final shared data: {'user_name': 'Bob', 'greeting_message': 'Hello, Bob! Welcome.'}
```

Look closely at the output:
1.  We started with an empty `shared_data` dictionary `{}`.
2.  `GetUserNameNode` ran its `post` method and added the key `"user_name"` with the value `"Bob"`. The dictionary became `{'user_name': 'Bob'}`.
3.  `GenerateGreetingNode` ran its `prep` method and read the value associated with `"user_name"`.
4.  `GenerateGreetingNode` ran its `post` method and added the key `"greeting_message"`. The dictionary became `{'user_name': 'Bob', 'greeting_message': 'Hello, Bob! Welcome.'}`.

The *same* dictionary object was passed around, allowing the Nodes to communicate by reading and writing keys and values.

## Designing Your Shared Store Structure

Since the Shared Store is typically a dictionary, *you* decide how to organize it. For simple flows, you might just add keys directly. For more complex workflows, you might structure it:

```python
# Example shared store structure
shared_data = {
    "inputs": {
        "user_id": 123,
        "request_text": "Summarize this document..."
    },
    "intermediate_results": {
        "document_content": "Long text fetched from somewhere...",
        "key_phrases": ["PocketFlow", "Shared Store", "Nodes"]
    },
    "final_output": {
        "summary": None # To be filled in by a SummarizeNode
    },
    "config": {
        "api_key": "xyz...",
        "model_name": "gpt-4o"
    }
}
```

Good practices:
*   **Be Consistent:** Use clear and predictable key names.
*   **Initialize:** Add expected keys with `None` or default values at the start, so Nodes know what to look for.
*   **Group Related Data:** Use nested dictionaries (like `"inputs"` or `"final_output"`) to keep things organized.

## Beyond Dictionaries: Persistence

While a Python dictionary is perfect for many use cases (especially short-lived workflows), sometimes you need more:

*   **Persistence:** What if the process crashes? A dictionary's data is lost.
*   **Large Data:** Storing huge files directly in a dictionary might consume too much memory.
*   **Complex Queries:** Dictionaries are simple key-value stores; you can't easily query data in complex ways.

In these cases, your "Shared Store" could be something more robust, like:

*   A **database connection** (e.g., SQLAlchemy for SQL databases, or a NoSQL client). Nodes would read/write to the database in `prep`/`post`.
*   A reference to a **file system** or **cloud storage bucket**. Nodes might read/write file paths or handles.

The *concept* remains the same: a central place for data exchange. The implementation can adapt to your needs. PocketFlow is flexible – the `shared` object passed to `run` can be anything your Nodes understand how to interact with. For beginners, sticking with the dictionary is usually best.

## Under the Hood: How the Shared Store is Passed

When you call `my_flow.run(shared_data)`, PocketFlow simply takes the `shared_data` object you provide and passes it as an argument to the `prep` and `post` methods of each `Node` it executes within that run.

It's like passing the same physical whiteboard from worker to worker. Because it's the *exact same object* (in Python, dictionaries are passed by reference), changes made by one Node are immediately visible to the next.

Here’s a simplified view of how the `Flow` uses the shared store:

```mermaid
sequenceDiagram
    participant Client
    participant MyFlow as Flow
    participant SharedDict as Shared Store (dict)
    participant NodeA as Node A
    participant NodeB as Node B

    Client->>MyFlow: run(SharedDict)
    MyFlow->>NodeA: _run(SharedDict) # Pass the dict to Node A
    NodeA->>NodeA: prep(SharedDict) # Reads from dict
    NodeA->>NodeA: exec(prep_result)
    NodeA->>NodeA: post(SharedDict, ...) # Writes to dict
    NodeA-->>MyFlow: returns Action "next_step"

    MyFlow->>MyFlow: Find next node (Node B)
    MyFlow->>NodeB: _run(SharedDict) # Pass the SAME dict to Node B
    NodeB->>NodeB: prep(SharedDict) # Reads changes made by Node A
    NodeB->>NodeB: exec(prep_result)
    NodeB->>NodeB: post(SharedDict, ...) # Writes more data
    NodeB-->>MyFlow: returns Action "default"

    MyFlow->>MyFlow: Find next node (None)
    MyFlow-->>Client: Flow finished (SharedDict now contains results from A & B)
```

The crucial part is that the `SharedDict` object is consistently passed along the chain.

Inside PocketFlow's `BaseNode` class (`pocketflow/__init__.py`), you can see how the `shared` object is used in the internal `_run` method:

```python
# Inside pocketflow/__init__.py (Simplified view)

class BaseNode:
    # ... other methods ...
    def prep(self, shared): pass # Your code reads from 'shared' here
    def exec(self, prep_res): pass
    def post(self, shared, prep_res, exec_res): pass # Your code writes to 'shared' here

    # Internal method called by the Flow
    def _run(self, shared): # Receives the shared object from Flow
        # 1. Call prep, passing the shared object
        prep_result = self.prep(shared)

        # 2. Call exec (doesn't need the shared object directly)
        #    (PocketFlow's Node class handles retries internally)
        exec_result = self._exec(prep_result)

        # 3. Call post, passing the shared object again
        action = self.post(shared, prep_result, exec_result)

        # Return the action to the Flow
        return action if action is not None else "default"

# Inside pocketflow/__init__.py (Simplified view of Flow)
class Flow:
    # ...
    def _orch(self, shared, params=None): # Receives the shared object
        current_node = self.start_node
        last_action = None

        while current_node:
            # Pass the SAME shared object to the node's _run method
            last_action = current_node._run(shared)
            current_node = self.get_next_node(current_node, last_action)

        return last_action

    def run(self, shared): # The public method you call
        return self._orch(shared)
```

This shows how the `shared` object provided to `flow.run()` is threaded through the execution of each `Node` within that flow.

## Conclusion

You've now learned about the **Shared Store**, the essential communication channel in PocketFlow!

*   It's the central hub where [Nodes](02_node.md) exchange data.
*   Typically, it's a **Python dictionary** passed to `flow.run()`.
*   Nodes **read** from it in `prep()` and **write** to it in `post()`.
*   It effectively **separates data** from the computational logic in `exec()`.
*   You are responsible for designing the structure of your shared dictionary.

With the [Flow](01_flow.md) as the director, [Nodes](02_node.md) as the workers, and the Shared Store as the whiteboard, we have the core components of a workflow. But how does a `Node` tell the `Flow` *what* to do next after it finishes? That's the job of the [Action](04_action.md).

Let's move on to [Chapter 4: Action](04_action.md) to understand how Nodes signal their outcomes.

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)