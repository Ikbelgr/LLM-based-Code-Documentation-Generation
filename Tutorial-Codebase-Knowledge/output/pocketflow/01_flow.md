# Chapter 1: Flow - Your Workflow's Director

Welcome to PocketFlow! Imagine you have a project that involves several steps, like getting some data, processing it, maybe making a decision based on the result, and then producing an output. How do you make sure these steps run in the right order, and how do you handle those decisions?

This is where the **Flow** comes in. Think of it as the **director** or the **factory manager** for your project. It tells each worker (which we'll call a [Node](02_node.md) in the next chapter) what to do and when, guiding the entire process from start to finish.

In this chapter, you'll learn:

*   What a Flow is and why you need it.
*   How to create a simple sequence of tasks.
*   How to make your workflow branch based on decisions.
*   How to build complex workflows by nesting Flows.

Let's get started!

## The Problem: Connecting Tasks

Imagine you want to build a simple automated greeter:

1.  **Get Name:** Ask the user for their name.
2.  **Generate Greeting:** Create a personalized greeting message.
3.  **Display Greeting:** Show the message to the user.

Each of these steps is a distinct task. In PocketFlow, each task would be handled by a separate building block called a [Node](02_node.md). But just having the blocks isn't enough. We need a way to connect them so that Step 1 runs, then Step 2, and finally Step 3.

This is the exact problem a `Flow` solves: it orchestrates the execution of these [Nodes](02_node.md) in the correct order.

## Meet the Flow: The Orchestrator

A `Flow` in PocketFlow is the **orchestrator**. It doesn't do the actual work (the [Nodes](02_node.md) do that), but it directs the sequence of operations.

Think back to the factory manager analogy. The manager doesn't assemble the product but tells Worker A to do their part, then tells Worker B to take over, and maybe sends the item back to Worker A if there's an issue.

How does the Flow know where to go next? It looks at the result from the currently finished [Node](02_node.md). This result is called an [Action](04_action.md) (we'll cover this in detail later). Based on the `Action`, the Flow decides which [Node](02_node.md) runs next. This allows us to create simple sequences, branching paths (like "if/else"), and even loops!

## Building Your First Flow: A Simple Sequence

Let's create a very basic workflow with two steps:

1.  `GetDataNode`: Pretends to get some data.
2.  `ProcessDataNode`: Pretends to process that data.

We want `GetDataNode` to run first, followed by `ProcessDataNode`.

```python
# NOTE: We'll learn how to write Nodes in the next chapter.
# For now, just imagine these Nodes exist.
# from nodes import GetDataNode, ProcessDataNode

# Assume we have instances of our Nodes
get_data_node = GetDataNode()
process_data_node = ProcessDataNode()

# === Connect the Nodes ===
# This '>>' means: after get_data_node finishes with its
# default action, run process_data_node next.
get_data_node >> process_data_node

# === Create the Flow ===
# Tell the Flow which node to start with
my_simple_flow = Flow(start=get_data_node)

# === Run the Flow ===
# We need a place to store data shared between nodes.
# Let's use a simple dictionary for now (more in Chapter 3!).
shared_data = {}

# Execute the entire flow!
my_simple_flow.run(shared_data)

# What happens when you run this?
# 1. my_simple_flow starts with get_data_node.
# 2. get_data_node runs its task.
# 3. It finishes (likely returning a default "action").
# 4. The Flow sees the '>>' connection and runs process_data_node.
# 5. process_data_node runs its task.
# 6. It finishes. The Flow sees no further connections and stops.
```

In this simple example, `>>` creates a **default transition**. When `get_data_node` finishes, the `Flow` automatically moves to `process_data_node`.

## Adding Decisions: Branching and Looping

Workflows often aren't just straight lines. Sometimes you need to make decisions. For example, let's model an expense approval process:

1.  `ReviewExpenseNode`: Reviews an expense report.
2.  `ApprovePaymentNode`: Processes the payment if approved.
3.  `RequestRevisionNode`: Asks for changes if needed.
4.  `FinishNode`: A final step (e.g., logging completion).

The `ReviewExpenseNode` needs to decide the next step. It can return different [Actions](04_action.md):

*   `"approved"`: Go to payment.
*   `"needs_revision"`: Go ask for changes.
*   `"rejected"`: Go directly to finish.

Here's how we can wire this up:

```python
# Assume we have node instances:
# review_node, payment_node, revise_node, finish_node

# === Define the connections based on Actions ===

# If review_node returns "approved", go to payment_node
review_node - "approved" >> payment_node

# If review_node returns "needs_revision", go to revise_node
review_node - "needs_revision" >> revise_node

# If review_node returns "rejected", go to finish_node
review_node - "rejected" >> finish_node

# After revise_node finishes (default action), go back to review_node
revise_node >> review_node

# After payment_node finishes (default action), go to finish_node
payment_node >> finish_node

# === Create the Flow ===
expense_flow = Flow(start=review_node)

# === Run the Flow ===
shared_data = {"expense_details": "..."} # Example shared data
expense_flow.run(shared_data)

# What happens now?
# - The flow starts at review_node.
# - Depending on the Action ("approved", "needs_revision", "rejected")
#   returned by review_node, the flow will navigate to
#   payment_node, revise_node, or finish_node respectively.
# - If it goes to revise_node, it loops back to review_node afterwards.
# - If it goes to payment_node, it proceeds to finish_node afterwards.
```

This branching logic allows for much more dynamic and realistic workflows. Here's a visual representation:

```mermaid
flowchart TD
    review[Review Expense] -->|approved| payment[Approve Payment]
    review -->|needs_revision| revise[Request Revision]
    review -->|rejected| finish[Finish Process]

    revise --> review
    payment --> finish
```

The `node - "action_name" >> next_node` syntax lets you define specific paths for different outcomes. If a [Node](02_node.md) finishes and its returned [Action](04_action.md) doesn't match any specific transition you defined, the `Flow` will look for a default `>>` transition. If neither exists, the `Flow` stops.

## Building Bigger: Nested Flows

Just like you can break down a complex machine into smaller sub-assemblies, you can build complex workflows by nesting `Flows` within other `Flows`. A `Flow` itself can act like a single step (a [Node](02_node.md)) in a larger workflow!

Imagine an online order process:

1.  **Payment Flow:** Validate card, charge amount, confirm payment.
2.  **Inventory Flow:** Check stock, reserve items, update count.
3.  **Shipping Flow:** Create label, schedule pickup.

Each of these could be its own `Flow`. We can then connect them sequentially in a main `OrderPipeline` flow.

```python
# Assume payment_flow, inventory_flow, and shipping_flow are
# already created Flow objects, each with their own start node
# and internal connections.
# payment_flow = Flow(start=validate_payment_node)
# inventory_flow = Flow(start=check_stock_node)
# shipping_flow = Flow(start=create_label_node)

# === Connect the Flows ===
# Treat each Flow like a single step
payment_flow >> inventory_flow >> shipping_flow

# === Create the main pipeline Flow ===
order_pipeline = Flow(start=payment_flow)

# === Run the entire pipeline ===
shared_data = {"order_id": 123, ...}
order_pipeline.run(shared_data)

# What happens?
# 1. order_pipeline starts payment_flow.
# 2. payment_flow runs all its internal nodes until it completes.
# 3. order_pipeline then starts inventory_flow.
# 4. inventory_flow runs all its internal nodes until it completes.
# 5. order_pipeline then starts shipping_flow.
# 6. shipping_flow runs all its internal nodes until it completes.
# 7. The order_pipeline finishes.
```

Nesting helps keep your workflows organized and modular. You can build, test, and reuse smaller `Flows` as components in larger ones.

Here's how that looks visually:

```mermaid
flowchart LR
    subgraph order_pipeline[Order Pipeline]
        direction LR
        paymentFlow["Payment Flow"] --> inventoryFlow["Inventory Flow"] --> shippingFlow["Shipping Flow"]
    end
```

## Under the Hood: How `flow.run()` Works

When you call `my_flow.run(shared_data)`, what actually happens? Here's a simplified step-by-step look:

1.  **Start:** The `Flow` identifies its `start_node`.
2.  **Run Node:** It executes the current [Node](02_node.md) (internally, this involves steps like `prep`, `exec`, and `post` which we'll see in the [Node](02_node.md) chapter).
3.  **Get Action:** The [Node](02_node.md)'s execution finishes by returning an [Action](04_action.md) string (e.g., `"approved"`, `"default"`).
4.  **Find Next Node:** The `Flow` looks at the connections defined for the current [Node](02_node.md). It checks if there's a specific transition for the returned `Action`. If not, it looks for a default (`>>`) transition.
5.  **Move or Stop:**
    *   If a next [Node](02_node.md) is found, the `Flow` makes that the new "current node" and goes back to Step 2.
    *   If no next [Node](02_node.md) is found for the given `Action`, the `Flow` stops.

Here's a sequence diagram showing this interaction:

```mermaid
sequenceDiagram
    participant Client
    participant MyFlow as Flow
    participant NodeA as Node A
    participant NodeB as Node B

    Client->>MyFlow: run(shared)
    MyFlow->>NodeA: _run(shared) # Execute Node A
    NodeA-->>MyFlow: returns Action "next_step"
    MyFlow->>MyFlow: Find next node for "next_step" (Node B)
    MyFlow->>NodeB: _run(shared) # Execute Node B
    NodeB-->>MyFlow: returns Action "default"
    MyFlow->>MyFlow: Find next node for "default" (None)
    MyFlow-->>Client: Flow finished
```

Internally, PocketFlow uses a method often called `_orch` (for orchestrate) within the `Flow` class to manage this loop of running a node, getting an action, and finding the next node.

```python
# Inside pocketflow/__init__.py (Simplified view)
class Flow:
    # ... (other methods like __init__, start) ...

    def get_next_node(self, current_node, action):
        # Finds the successor node based on the action
        # Looks for specific action, then 'default'
        # Returns the next node or None
        # ... implementation details ...
        pass

    def _orch(self, shared, params=None):
        current_node = self.start_node
        last_action = None

        while current_node: # Loop while there's a node to run
            # Run the current node's logic
            last_action = current_node._run(shared)

            # Find where to go next based on the action
            current_node = self.get_next_node(current_node, last_action)

        return last_action # Return the final action

    def run(self, shared):
        # The main method you call
        # It sets things up and calls _orch
        return self._orch(shared)
```

You don't need to worry too much about these internal details when starting, but knowing the basic loop (run -> get action -> find next -> repeat) helps understand how your workflow executes.

## Conclusion

Congratulations! You've learned about the **Flow**, the fundamental orchestrator in PocketFlow.

*   A `Flow` directs the execution of tasks ([Nodes](02_node.md)).
*   It uses [Actions](04_action.md) returned by [Nodes](02_node.md) to decide the next step.
*   You can create simple sequences (`>>`), branches (`- "action" >>`), loops, and even nest `Flows` for complex workflows.

Now that you understand how to structure a workflow with `Flow`, it's time to learn about the building blocks themselves: the `Nodes` that perform the actual tasks.

Ready to dive deeper? Let's move on to [Chapter 2: Node](02_node.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)