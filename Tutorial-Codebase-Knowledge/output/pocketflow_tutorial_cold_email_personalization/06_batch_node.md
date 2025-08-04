# Chapter 6: Batch Node

Welcome back to the tutorial for `PocketFlow-Tutorial-Cold-Email-Personalization`! In our journey so far, we've built a solid understanding of the core Pocket Flow concepts: the overall [Application Flow (Pipeline)](01_the_application_flow__pipeline_.md) ([Chapter 1](01_the_application_flow__pipeline_.md)), how the [Flow](02_flow.md) ([Chapter 2](02_flow.md)) orchestrates the steps, the fundamental building block, the [Node](03_node.md) ([Chapter 3](03_node.md)), and the central communication mechanism, the [Shared Store](04_shared_store.md) ([Chapter 4](04_shared_store.md)). We also looked at the specific data driving personalization: [Personalization Factors](05_personalization_factors.md) ([Chapter 5](05_personalization_factors.md)).

As we saw in [Chapter 1](01_the_application_flow__pipeline_.md), our pipeline includes steps like retrieving content from *multiple* search results and analyzing content from *multiple* webpages. A standard [Node](03_node.md)'s `exec` method is designed to perform a single computation based on a single `prep_res`. But what if you have a *list* of things you need to process? Processing the entire list within a single `exec` call might be inefficient, especially if the processing involves time-consuming external calls for each item.

## The Problem: Processing Lists Efficiently

Imagine the `ContentRetrievalNode`. Its job is to take a list of URLs from the search results and fetch the content for *each* one. If we used a standard [Node](03_node.md), the `exec` method would receive the entire list of URLs and have to loop through them internally, calling `get_html_content` for each one.

```python
# Hypothetical (and inefficient) standard Node approach
class InefficientContentRetrievalNode(Node):
    def prep(self, shared):
        urls = # ... get urls from shared store ...
        return urls # Pass the whole list to exec

    def exec(self, urls): # <-- exec gets the whole list
        all_content = []
        for url in urls: # <-- Node has to loop internally
            content = get_html_content(url) # Time-consuming call per item
            all_content.append({"url": url, "content": content})
        return all_content # Return the whole list of results

    def post(self, shared, prep_res, exec_res):
        # ... process the list of results ...
        pass
```

This works, but it puts the burden of iteration and result collection entirely on the Node's `exec` and `post` methods. More importantly, if one `get_html_content(url)` call fails, it might break the entire `exec` run unless you add complex error handling inside the loop. Retries would also retry the *entire* loop, not just the failed item.

We need a better way to handle processing a list of items where each item's processing is independent.

## The Solution: The Batch Node

Pocket Flow provides a specialized type of [Node](03_node.md) called a **Batch Node** (`BatchNode`) precisely for this scenario. A Batch Node is designed to automatically iterate over a collection of items and execute its core logic (`exec`) for each item individually.

Think of a Batch Node like a conveyor belt in a factory. The `prep` phase loads all the items onto the belt. The `exec` phase is like a worker who picks up *one* item from the belt, performs a specific task on it, and places the result back. The Batch Node framework automatically handles moving items down the belt and collecting all the individual results. Finally, the `post` phase receives *all* the results collected from the individual items.

Here's how the Batch Node adapts the standard [Node](03_node.md) lifecycle:

1.  **`prep(shared)`**: Like a standard [Node](03_node.md), it reads data from the [Shared Store](04_shared_store.md). **The key difference is that it must return an *iterable* (like a list or a generator) of items.** Each item in this iterable will be processed independently.
    *   *Input:* The global [Shared Store](04_shared_store.md).
    *   *Output:* An iterable (`prep_res`) where each element is an item to be processed.

2.  **`exec(item)`**: This method is the core logic for processing **a single item**. The Batch Node framework will call this method repeatedly, once for *each* `item` yielded by the `prep` method's iterable.
    *   *Input:* `item` - a single element from the iterable returned by `prep`.
    *   *Output:* `exec_result_for_item` - the result of processing this specific item.

3.  **`post(shared, prep_res, exec_res_list)`**: After the `exec` method has been called for *all* items from the `prep` iterable, the `post` method is called once. It receives the original `prep_res` (the iterable) and a **list (`exec_res_list`) containing the results from every single `exec(item)` call**.
    *   *Input:* The global [Shared Store](03_node.md), the original `prep_res` iterable, and `exec_res_list` (a list of all individual `exec` results).
    *   *Output:* An **Action** string (e.g., `"default"`) or `None`.

This structure is perfectly suited for tasks like processing lists of files, database records, API calls, or, in our case, URLs and webpage contents.

## Batch Nodes in Our Cold Email Pipeline

Our pipeline uses two `BatchNode`s: `ContentRetrievalNode` and `AnalyzeResultsBatchNode`. Let's revisit their simplified structures focusing on the Batch Node pattern.

### `ContentRetrievalNode` as a Batch Node

This node fetches content from a list of URLs.

```python
# Inside ContentRetrievalNode class in flow.py (simplified)
class ContentRetrievalNode(BatchNode): # Inherits from BatchNode
    def prep(self, shared):
        # Read search results from shared store
        search_results = shared["search_results"]
        # Return a list of URLs - this is the iterable for batch processing
        urls = [result["link"] for result in search_results if "link" in result]
        logger.info(f"Preparing to retrieve content from {len(urls)} URLs")
        return urls # <-- Returns the iterable
    
    def exec(self, url): # <-- Takes a single URL item
        # Retrieve content for THIS url
        logger.debug(f"Retrieving content from URL: {url}")
        content = get_html_content(url) # Time-consuming call
        return {"url": url, "content": content} # <-- Returns result for this item
    
    def post(self, shared, prep_res, exec_res_list): # <-- Receives list of results
        # exec_res_list is a list of all {"url": url, "content": content} dicts
        # Process the collected results
        valid_contents = [res for res in exec_res_list if res["content"]]
        # Store the processed results in shared store
        shared["web_contents"] = valid_contents
        logger.info(f"Retrieved content from {len(valid_contents)} URLs successfully")
        return "default" # Signal next step
```

Here:
*   `prep` gets the list of URLs and returns it.
*   The Batch Node framework iterates through the list of URLs.
*   For each `url`, `exec(url)` is called to get its content.
*   After all URLs are processed by `exec`, `post` receives `exec_res_list`, which is a list containing the result of each `exec` call (e.g., `[{"url": url1, "content": ...}, {"url": url2, "content": ...}, ...]`).
*   `post` then processes this list (filtering out failures) and stores the final result.

### `AnalyzeResultsBatchNode` as a Batch Node

This node analyzes content from multiple webpages.

```python
# Inside AnalyzeResultsBatchNode class in flow.py (simplified)
class AnalyzeResultsBatchNode(BatchNode): # Inherits from BatchNode
    def prep(self, shared):
        # Get webpage contents from shared store
        url_content_pairs = list(shared["web_contents"])
        # Store factors for use in exec (as instance variables)
        self.personalization_factors = shared["input"]["personalization_factors"]
        self.first_name = shared["input"]["first_name"] # For prompt
        self.last_name = shared["input"]["last_name"]   # For prompt
        
        logger.info(f"Analyzing content from {len(url_content_pairs)} web pages")
        return url_content_pairs # <-- Returns the iterable
    
    def exec(self, url_content_pair): # <-- Takes a single (url, content) item
        # url_content_pair is one item from the list returned by prep
        url, content = url_content_pair["url"], url_content_pair["content"]
        logger.debug(f"Analyzing content from: {url}")
        
        # Prepare prompt for LLM analysis using THIS item and stored factors
        prompt = f"""Analyze content from {url} about {self.first_name} {self.last_name}.
Look for factors: {self._format_personalization_factors(self.personalization_factors)}
Content: {content["text"][:1000]}...""" # Using instance variables here

        response = call_llm(prompt) # Time-consuming call
        # ... parse response ...
        analysis = {"url": url, "analysis": parsed_analysis} # <-- Returns result for this item
        return analysis
    
    def post(self, shared, prep_res, exec_res_list): # <-- Receives list of results
        # exec_res_list is a list of all {"url": url, "analysis": analysis} dicts
        # Aggregate analysis results from all items
        shared["personalization"] = {} # Initialize
        # ... logic to aggregate results from exec_res_list ...
        
        logger.info(f"Analysis complete: Found {len(shared['personalization'])} factors")
        return "default" # Signal next step
```

Similarly, `prep` provides the list of items (web page content), `exec` processes each item individually using the LLM, and `post` receives all the individual analysis results as a list to aggregate them into the final personalization findings.

## Under the Hood: How a Batch Node Executes

When the [Flow](02_flow.md) executes a `BatchNode`, it calls the Batch Node's internal `run(shared)` method, just like a standard [Node](03_node.md). However, the `run` method for a `BatchNode` behaves differently internally:

```mermaid
sequenceDiagram
    participant F as Flow
    participant BN as BatchNode
    participant SS as Shared Store
    participant Util as Utility (e.g., call_llm)

    F->>BN: run(shared)
    activate BN
    BN->>SS: Read data (in prep)
    BN->>BN: Call prep(shared)
    BN-->>BN: Return iterable (prep_res)
    Note over BN: Loop over each item in prep_res

    loop For each item
        BN->>BN: Call exec(item)
        BN->>Util: (Optional) Call external utility
        Util-->>BN: Return utility result
        BN-->>BN: Return exec_result_for_item
        Note over BN: Store result
    end

    BN->>SS: Write data (in post)
    BN->>BN: Call post(shared, prep_res, exec_res_list)
    BN-->>F: Return Action string
    deactivate BN
```

1.  The `BatchNode.run(shared)` method starts by calling `self.prep(shared)`.
2.  It expects `prep` to return an iterable (let's call it `items_iterable`).
3.  It initializes an empty list to store the results from individual item executions (let's call it `exec_results_list`).
4.  It then iterates through each `item` in `items_iterable`.
5.  For each `item`, it calls `self.exec(item)`.
6.  Crucially, fault tolerance (retries, `exec_fallback`) is applied *to this individual `exec(item)` call*. If one item's `exec` fails after retries, its `exec_fallback` is called, and its result (either the successful result, the fallback result, or it might still raise an exception depending on the fallback) is added to `exec_results_list`. This means a failure for one item doesn't necessarily stop the processing of other items.
7.  After `self.exec(item)` has been called for *all* items in `items_iterable`, the `run` method calls `self.post(shared, items_iterable, exec_results_list)`.
8.  `post` receives the aggregated list of results (`exec_results_list`) and performs final processing, updates the [Shared Store](04_shared_store.md), and returns the Action.

This automatic iteration and collection mechanism is the power of the Batch Node, simplifying the code needed to process collections of data within your pipeline steps.

## Conclusion

In this chapter, we explored the **Batch Node**, a specialized type of [Node](03_node.md) designed for processing lists of items efficiently. We saw how its `prep` method returns an iterable, its `exec` method is called once per item, and its `post` method receives a list of all individual results. This pattern is essential for tasks like retrieving content from multiple URLs (`ContentRetrievalNode`) and analyzing multiple pieces of content (`AnalyzeResultsBatchNode`) in our cold email personalization pipeline. We also learned how the Batch Node handles fault tolerance per item and collects results automatically.

Understanding Batch Nodes allows us to build pipeline steps that can scale to handle variable amounts of input data in a structured and robust way.

Now that we've covered the core components – Flow, Node, Shared Store, and Batch Node – and how they work together with specific data like Personalization Factors, we'll look at the external functions these Nodes rely on: the **Utility Functions**.

[Chapter 7: Utility Functions](07_utility_functions.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)