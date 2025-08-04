# Chapter 3: Flow

Welcome back to the tutorial for `PocketFlow-Tutorial-Youtube-Made-Simple`! In the previous chapters, we learned that `main.py` is the entry point ([Chapter 1: Entry Point (main.py)](01_entry_point__main_py_.md)) and that a central [Shared Memory](02_shared_memory.md) dictionary is used to pass data between different parts of our application ([Chapter 2: Shared Memory](02_shared_memory.md)).

But how do these different parts, the individual tasks that process the YouTube video, know *when* to run and *in what order*? How do we orchestrate the sequence of operations, ensuring that, for example, we extract the transcript *before* we try to summarize it?

This is where the concept of **Flow** comes in.

## The Need for Orchestration

Building an application often involves a series of steps. In our YouTube summarizer, we need to:

1.  Get the video information (title, transcript, etc.).
2.  Analyze the transcript to find key topics and questions.
3.  Process those topics and questions to create child-friendly explanations.
4.  Generate the final HTML page.

Each of these steps is a distinct task. We can't generate the HTML until we have the explanations, and we can't get explanations until we have the topics/questions, and we can't get topics/questions until we have the video info. We need a way to define and manage this sequence.

In PocketFlow, the **Flow** is the abstraction that serves as the blueprint and orchestrator for this sequence of steps.

## What is a Flow?

A **Flow** defines the overall sequence of operations for your application. It's essentially a directed graph (like a flowchart) where:

*   Each step in the sequence is represented by a **Node** (which we'll explore in [Chapter 4: Node](04_node.md)).
*   The connections between Nodes define the order in which they are executed.
*   These connections can be simple sequences or more complex branches based on the outcome of a Node's execution.

Think of the Flow as the "recipe" or the "pipeline" that guides the data through the different processing steps.

## Action-Based Transitions

The key mechanism that allows a Flow to move from one [Node](04_node.md) to the next is called **Action-based Transitions**.

When a [Node](04_node.md) finishes its work (specifically, in its `post()` method), it can return a string. This string is called an **Action**. The Flow then looks at this Action and follows the connection that is linked to that specific Action string.

*   **Default Transition (`>>`)**: If a [Node](04_node.md)'s `post()` method returns nothing (`None`), PocketFlow treats this as a `"default"` action. You define a default transition using the `>>` operator.
*   **Named Transition (`- "action_name" >>`)**: If a [Node](04_node.md) returns a specific string (e.g., `"approved"`, `"retry"`, `"end"`), the Flow follows the connection defined with that exact string using the `- "action_name" >>` syntax.

This allows you to create pipelines that can branch or loop based on the results or status of a particular step.

## Creating a Flow in `flow.py`

In our `Youtube-Made-Simple` project, the definition of the processing pipeline lives in the `flow.py` file. This file is responsible for creating the individual [Nodes](04_node.md) and connecting them together to form the main Flow.

Let's look at how the main flow is created in `flow.py`:

```python
# flow.py (simplified)
# ... imports and Node class definitions (ProcessYouTubeURL, etc.) ...

def create_youtube_processor_flow():
    """Create and connect the nodes for the YouTube processor flow"""
    # Create nodes (we'll dive into Nodes in the next chapter)
    process_url = ProcessYouTubeURL(max_retries=2, wait=10)
    extract_topics_and_questions = ExtractTopicsAndQuestions(max_retries=2, wait=10)
    process_content = ProcessContent(max_retries=2, wait=10) # This is a BatchNode
    generate_html = GenerateHTML(max_retries=2, wait=10)

    # Connect nodes - This defines the Flow!
    process_url >> extract_topics_and_questions >> process_content >> generate_html

    # Create the main Flow object, specifying the starting node
    flow = Flow(start=process_url)

    return flow

# ... rest of flow.py ...
```

Explanation:

1.  We create instances of our custom [Node](04_node.md) classes (`ProcessYouTubeURL`, `ExtractTopicsAndQuestions`, etc.). Notice we can configure them during creation (like setting `max_retries` and `wait`).
2.  We use the `>>` operator to connect these nodes in a simple sequence: `process_url` is followed by `extract_topics_and_questions`, which is followed by `process_content`, and finally `generate_html`. Since we only use `>>`, this means each node is expected to return the `"default"` action (or `None`) in its `post()` method to proceed to the next step.
3.  We create the main `Flow` object by calling `Flow(start=process_url)`. This tells the Flow where to begin execution.
4.  The function returns this configured `flow` object.

This function is then called by `main.py` ([Chapter 1](01_entry_point__main_py_.md)) to get the pipeline ready before running it.

## Running a Flow

Once you have a `Flow` object, you start the entire processing pipeline by calling its `run()` method and passing the initial [Shared Memory](02_shared_memory.md) dictionary:

```python
# main.py (simplified)
# ... imports ...

def main():
    # ... argument parsing and initial shared dictionary creation ...
    shared = {
        "url": url # Initial data in shared memory
    }

    # Create the Flow
    flow = create_youtube_processor_flow()

    logger.info(f"Starting YouTube content processor for URL: {url}")

    # Run the Flow!
    flow.run(shared) # Pass the shared dictionary

    logger.info("Processing completed.")

# ... rest of main.py ...
```

When `flow.run(shared)` is called, PocketFlow takes over:

1.  It starts execution with the `start` node (`process_url`).
2.  It executes the `prep`, `exec`, and `post` methods of the current node.
3.  It checks the Action returned by the `post` method.
4.  It looks for a connection from the current node matching that Action.
5.  If a matching connection is found, it moves to the next node and repeats the process.
6.  If no matching connection is found for the returned Action, the Flow execution stops.

In our YouTube project's simple sequential flow, each node returns `"default"` (or `None`), and the Flow simply moves from one node to the next in the chain until `generate_html` finishes, at which point the Flow stops.

## Branching and Looping with Flows

While our YouTube project uses a simple linear Flow, Flows can be much more dynamic using named actions.

Imagine a simple "Review" node that decides if a document is "approved" or "rejected". You could define the flow like this:

```python
# Example (not in our YouTube project)
review_node = ReviewDocumentNode()
publish_node = PublishDocumentNode()
notify_author_node = NotifyAuthorNode()

# Connect based on actions
review_node - "approved" >> publish_node
review_node - "rejected" >> notify_author_node

# Create the flow starting with the review node
document_flow = Flow(start=review_node)

# ... later ...
# If review_node.post() returns "approved", publish_node runs.
# If review_node.post() returns "rejected", notify_author_node runs.
```

You can even create loops, like sending something back for revision:

```python
# Example (not in our YouTube project)
review_node = ReviewDocumentNode()
revise_node = ReviseDocumentNode()
finish_node = FinishProcessNode()

review_node - "approved" >> finish_node
review_node - "needs_revision" >> revise_node
review_node - "rejected" >> finish_node # Could also go to a different node

# After revising, always send it back for review!
revise_node >> review_node # Default action from revise_node leads back to review_node

flow = Flow(start=review_node)
```

This creates a loop where the document is reviewed, potentially sent for revision, and then reviewed again until it's either approved or rejected.

```mermaid
flowchart TD
    review[Review Document] -->|approved| finish[Finish Process]
    review -->|needs_revision| revise[Revise Document]
    review -->|rejected| finish
    revise --> review
```

This demonstrates the power of Flows and Action-based transitions to build complex, stateful processing pipelines.

## Running Individual Nodes vs. Running a Flow

It's important to understand the difference between calling `node.run(shared)` and `flow.run(shared)`:

*   `node.run(shared)`: Executes *only* that specific [Node](04_node.md) (`prep` -> `exec` -> `post`). It returns the Action string from the `post` method, but it **does not** automatically proceed to the next node in any defined Flow. This is useful for testing or debugging a single step in isolation.
*   `flow.run(shared)`: Executes the entire pipeline starting from the designated `start` node. It automatically follows the Action-based transitions from one node to the next until the Flow completes (either by reaching a node with no outgoing connection for its action, or by explicitly stopping). This is what you use to run the complete application logic.

## Nested Flows (Advanced)

PocketFlow allows you to treat an entire `Flow` as if it were a single `Node`. This means you can embed smaller flows within larger ones, creating nested pipelines. This is powerful for organizing complex logic into reusable components.

For instance, you could have a `SummarizationFlow` and a `QAGenerationFlow` and then compose them into a `ContentProcessingFlow`.

```python
# Example (conceptual, not directly in YouTube project)
summarize_flow = Flow(start=SummarizeNode(...))
qa_flow = Flow(start=QANode(...))

# Create a parent flow that uses these sub-flows as if they were nodes
summarize_flow >> qa_flow >> FinalOutputNode()

main_content_flow = Flow(start=summarize_flow)
```

When `main_content_flow.run()` is called, it first runs the entire `summarize_flow`, and only after that sub-flow completes does it proceed to run the `qa_flow`, and then finally `FinalOutputNode`. This helps manage complexity by breaking down large problems into smaller, self-contained flows.

```mermaid
flowchart LR
    subgraph main_content_flow[Main Content Flow]
        subgraph summarize_flow[Summarization Flow]
            A[Summarize Node 1] --> B[Summarize Node 2]
        end

        subgraph qa_flow[QA Generation Flow]
            C[QA Node 1] --> D[QA Node 2]
        end

        summarize_flow --> qa_flow
        qa_flow --> E[Final Output Node]
    end
```
*(Note: This diagram is conceptual to show nesting; actual node names within sub-flows would be shown if expanded).*

## Under the Hood: The Flow Execution Loop

Conceptually, when you call `flow.run(shared_data)`, PocketFlow enters a loop that manages the execution state. Here's a simplified view of what happens:

1.  **Initialization**: Set the `current_node` to the Flow's `start` node.
2.  **Loop**: While `current_node` is not `None`:
    a.  **Execute Node**: Call `current_node.run(shared_data)`. This internally calls the node's `prep`, `exec`, and `post` methods.
    b.  **Get Action**: Capture the `action` string returned by `current_node.post()`.
    c.  **Find Next Node**: Look up the successor node connected to `current_node` via the returned `action`.
    d.  **Update Current Node**: Set `current_node` to the found successor node. If no successor is found for that action, set `current_node` to `None`.
3.  **Termination**: The loop ends when `current_node` becomes `None`.

```mermaid
sequenceDiagram
    participant mainPy as main.py
    participant SharedData as Shared Data (dict)
    participant MainFlow as Main Flow
    participant NodeA as Node A
    participant NodeB as Node B

    mainPy->>MainFlow: run(SharedData)
    MainFlow->>NodeA: run(SharedData)
    NodeA->>SharedData: (Read/Write)
    NodeA-->>MainFlow: Return Action ("default")
    MainFlow->>MainFlow: Look up successor for "default" from NodeA (finds NodeB)
    MainFlow->>NodeB: run(SharedData)
    NodeB->>SharedData: (Read/Write)
    NodeB-->>MainFlow: Return Action ("default")
    MainFlow->>MainFlow: Look up successor for "default" from NodeB (none defined)
    MainFlow->>MainFlow: Set current_node = None
    MainFlow-->>mainPy: (Execution finishes)
```

This diagram shows how `MainFlow` manages the state (`current_node`) and uses the Action returned by each node to determine the next step, all while the single `SharedData` dictionary is passed along.

## Key Points about Flows:

*   A Flow is the **orchestrator** and **blueprint** of your application's processing pipeline.
*   It defines the sequence of [Nodes](04_node.md) that will be executed.
*   Execution moves from one [Node](04_node.md) to the next based on **Action-based Transitions** returned by the previous node's `post()` method.
*   `>>` defines a default transition (for the `"default"` action).
*   `- "action_name" >>` defines a named transition.
*   You start a Flow by creating a `Flow` object with a `start` node and calling `flow.run(shared)`.
*   Calling `node.run(shared)` only executes that single node, not the rest of the Flow.
*   Flows can be nested, allowing complex pipelines to be built from smaller, reusable flows.

## Conclusion

Flows provide the structure and control flow for your PocketFlow application. By defining the connections and possible transitions between [Nodes](04_node.md), you create a clear, maintainable, and flexible processing pipeline. We've seen how our `Youtube-Made-Simple` project uses a simple sequential Flow to guide the YouTube URL through the necessary steps to produce the final HTML output.

Now that we understand how Flows orchestrate the pipeline, it's time to look closer at the individual steps within that pipeline – the **Nodes**. In the next chapter, we will dive into the details of what a Node is and how its `prep`, `exec`, and `post` methods work.

[Next Chapter: Node](04_node.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)