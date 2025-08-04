# Chapter 3: Node

Welcome back to the tutorial for `PocketFlow-Tutorial-Cold-Email-Personalization`! In [Chapter 1: The Application Flow (Pipeline)](01_the_application_flow__pipeline_.md), we got a high-level overview of the steps our application takes. In [Chapter 2: Flow](02_flow.md), we learned how the **Flow** acts as the orchestrator, defining the sequence and transitions between different steps using **Actions**.

But what *are* those individual steps? How is the logic for searching, retrieving, analyzing, and drafting encapsulated? This is where the concept of a **Node** comes in.

Think of a Node as the fundamental building block of your Pocket Flow application. It's like a single, self-contained task or a step in a recipe. Each Node performs a specific job, takes some input, does some work, produces some output, and then signals what should happen next.

## What is a Node?

In Pocket Flow, a **Node** represents a single, distinct operation within your application's pipeline. It's designed to encapsulate a piece of logic, making your application modular and easier to understand, build, and debug.

Every standard Node follows a predictable three-phase lifecycle when it runs:

1.  **`prep(shared)`**: The **Preparation** phase. This is where the Node reads necessary data from the central [Shared Store](04_shared_store.md), performs any initial data validation or formatting, and prepares the input specifically for the core computation in the `exec` phase.
    *   *Input:* The global [Shared Store](04_shared_store.md) dictionary.
    *   *Output:* `prep_res` - any Python object or structure that the `exec` method needs as input.

2.  **`exec(prep_res)`**: The **Execution** phase. This is the core of the Node's work. It performs the main computation or calls external tools (like an LLM, a search API, a database query, etc.) using the data provided by `prep`. This phase is designed to be independent of the [Shared Store](04_shared_store.md) for cleaner separation of concerns.
    *   *Input:* `prep_res` - the output from the `prep` method.
    *   *Output:* `exec_res` - the result of the computation.

3.  **`post(shared, prep_res, exec_res)`**: The **Post-processing** phase. After the `exec` phase finishes, `post` takes the result (`exec_res`), processes it further if needed, writes the final output back into the [Shared Store](04_shared_store.md) for subsequent Nodes to use, and most importantly, returns an **Action** string that tells the [Flow](02_flow.md) which Node to execute next.
    *   *Input:* The global [Shared Store](04_shared_store.md), `prep_res`, and `exec_res`.
    *   *Output:* An **Action** string (e.g., `"default"`, `"success"`, `"failure"`) or `None` (which defaults to `"default"`).

Here's a simplified illustration of a Node's lifecycle:

```mermaid
graph TD
    A[Start Node] --> B{prep(shared)};
    B --> C[Read from Shared Store];
    C --> D[Prepare Data];
    D --> E[Return prep_res];
    E --> F{exec(prep_res)};
    F --> G[Perform Computation];
    G --> H[Return exec_res];
    H --> I{post(shared, prep_res, exec_res)};
    I --> J[Process exec_res];
    J --> K[Write to Shared Store];
    K --> L[Return Action String];
    L --> M[End Node / Next Node];
```

## Nodes in Our Cold Email Pipeline

Let's look at how the `SearchPersonNode` from our cold email project fits this structure. As seen in [Chapter 1](01_the_application_flow__pipeline_.md), its purpose is to take the person's name and keywords and perform a web search.

Here are simplified snippets showing its phases:

```python
# Inside SearchPersonNode class in flow.py (simplified)
class SearchPersonNode(Node):
    def prep(self, shared):
        # 1. Read data from shared store
        first_name = shared["input"]["first_name"]
        last_name = shared["input"]["last_name"]
        keywords = shared["input"]["keywords"]

        # 2. Prepare data for exec
        query = f"{first_name} {last_name} {keywords}"
        # logger.info(...) # Logging removed for brevity
        return query # Pass query to exec

    def exec(self, query):
        # 1. Execute computation using prep_res
        # logger.info(...) # Logging removed for brevity
        search_results = search_web(query) # Call external utility
        # logger.debug(...) # Logging removed for brevity
        return search_results # Pass results to post

    def post(self, shared, prep_res, exec_res):
        # 1. Write results back to shared store
        shared["search_results"] = exec_res
        # logger.info(...) # Logging removed for brevity

        # 2. Decide the next action
        return "default" # Tell the Flow to go to the next default node
```

In this example:

*   `prep` reads the necessary input from `shared` and formats it into a search query (`query`). This `query` is returned as `prep_res`.
*   `exec` receives the `query` (the `prep_res`), calls the `search_web` utility function to perform the actual search, and returns the search results (`search_results`). This `search_results` list is returned as `exec_res`.
*   `post` receives the `shared` store, the original `query` (`prep_res`), and the `search_results` (`exec_res`). It stores the `exec_res` (`search_results`) into the `shared` store under the key `"search_results"` so the next Node can access it. Finally, it returns the string `"default"`, signaling the [Flow](02_flow.md) to proceed to the next Node connected via the default transition (`>>`).

Each Node in our pipeline (`ContentRetrievalNode`, `AnalyzeResultsBatchNode`, `DraftOpeningNode`) follows a similar `prep` -> `exec` -> `post` pattern, each performing its specific task using data from the [Shared Store](04_shared_store.md) and adding its results back.

Note that `ContentRetrievalNode` and `AnalyzeResultsBatchNode` are actually `BatchNode`s, a special type of Node we'll discuss in [Chapter 6](06_batch_node.md). However, they still fundamentally operate using the `prep`/`exec`/`post` structure, just adapted for handling multiple items.

## Under the Hood: Running a Node

When the [Flow](02_flow.md) decides to execute a specific Node, it calls the Node's internal `run(shared)` method. This method manages the execution of the `prep`, `exec`, and `post` phases.

Here's a look at the basic sequence when `node.run(shared)` is called:

```mermaid
sequenceDiagram
    participant F as Flow
    participant N as Node
    participant S as Shared Store
    participant U as Utility

    F->>N: run(shared)
    activate N
    N->>S: Read data (in prep)
    N->>N: Call prep(shared)
    N->>N: Get prep_res
    N->>N: Call exec(prep_res)
    N->>U: (Optional) Call external utility
    U-->>N: Return utility result
    N->>N: Get exec_res
    N->>S: Write data (in post)
    N->>N: Call post(shared, prep_res, exec_res)
    N-->>F: Return Action string
    deactivate N
```

### Fault Tolerance: Retries and Fallbacks

A key feature of the `exec` phase is its built-in support for fault tolerance. External calls (like to an LLM or a search API) can sometimes fail due to transient network issues, rate limits, or service errors. Pocket Flow Nodes can automatically retry the `exec` phase if it raises an exception.

You can configure this when you create a Node instance:

```python
# From flow.py
analyze_node = AnalyzeResultsBatchNode(max_retries=2, wait=10)
draft_node = DraftOpeningNode(max_retries=3, wait=10)
```

*   `max_retries`: Specifies the maximum number of times the `exec` method should be attempted (including the initial try). `max_retries=1` means no retries (try once and fail). `max_retries=2` means try once, and if it fails, retry one more time.
*   `wait`: Specifies the time in seconds to wait before attempting a retry. This is useful for backing off when hitting rate limits.

If the `exec` method fails even after all retries, the Node will by default raise the last exception, potentially stopping the [Flow](02_flow.md). However, you can define an `exec_fallback` method to handle this situation gracefully and provide a default or alternative result instead of crashing.

```python
# Inside ContentRetrievalNode class in flow.py (simplified)
class ContentRetrievalNode(BatchNode):
    # ... prep and exec methods ...

    def exec_fallback(self, prep_res, exc):
        # This method is called ONLY if exec fails after all retries
        url = prep_res # In BatchNode, prep_res is the item being processed
        logger.error(f"Failed to retrieve content from {url} after all retries: {exc}")
        # Return a fallback result that indicates failure for this item
        return {"url": url, "content": None}

    # ... post method ...
```

In this `ContentRetrievalNode` example, if retrieving content from a specific URL fails repeatedly, `exec_fallback` is called. Instead of letting the exception stop the pipeline, it returns a dictionary `{"url": url, "content": None}`. This result is then passed to the `post` method along with results from successful executions, allowing the `post` method to filter out the failed ones and continue the [Flow](02_flow.md).

## Conclusion

In this chapter, we dissected the **Node**, the fundamental building block of Pocket Flow applications. We learned about its three core phases (`prep`, `exec`, `post`) and how they work together to read data from the [Shared Store](04_shared_store.md), perform a specific task (often involving [Utility Functions](07_utility_functions.md) or LLMs), write results back to the [Shared Store](04_shared_store.md), and signal the next step to the [Flow](02_flow.md) via an Action. We also touched upon the built-in fault tolerance features like retries and fallbacks.

Understanding Nodes is crucial because they define the individual steps of our cold email personalization pipeline. In the next chapter, we'll take a closer look at the central mechanism that allows these Nodes to communicate and share information: the **Shared Store**.

[Chapter 4: Shared Store](04_shared_store.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)