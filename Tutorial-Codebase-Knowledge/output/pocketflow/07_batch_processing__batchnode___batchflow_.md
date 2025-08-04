# Chapter 7: Batch Processing (BatchNode / BatchFlow)

Welcome to Chapter 7! In the previous chapters, we explored ways to make our workflows run without blocking ([Chapter 5: Asynchronous Processing (AsyncNode / AsyncFlow)](05_asynchronous_processing__asyncnode___asyncflow_.md)) and even run multiple tasks at the same time ([Chapter 6: Parallel Processing (AsyncParallelBatchNode / AsyncParallelBatchFlow)](06_parallel_processing__asyncparallelbatchnode___asyncparallelbatchflow_.md)). These are fantastic for speeding up tasks that wait for external systems.

But sometimes, the challenge isn't just waiting; it's dealing with a *large amount* of data or needing to run the *same process* many times. Imagine you have 1000 customer feedback emails you need to categorize. You could create a flow that processes one email, and then manually run it 1000 times. That's tedious! Or maybe you have one *huge* document you want to analyze, but it's too big to process all at once.

This is where **Batch Processing** comes in. It provides efficient ways to handle multiple pieces of data, even in a standard *synchronous* (one-step-after-another) way.

## What is Batch Processing?

Think about handling your physical mail.

*   **Option 1 (Inefficient):** You get one letter, open it, read it, deal with it. Then you walk back to the mailbox, get the next letter, open it, read it, deal with it... Repeat for every letter.
*   **Option 2 (Batch Processing):** You grab the *whole stack* of mail (the "batch"). Then you sit down and efficiently go through each letter in the stack one after another.

Batch processing in PocketFlow helps you do the second option. It's useful for:

1.  **Handling Large Data:** Breaking down a big task (like processing a massive file) into smaller, manageable chunks.
2.  **Repeating Workflows:** Running the same sequence of steps ([Flow](01_flow.md)) for many different inputs (like processing multiple emails or files).

PocketFlow offers two main tools for this:

*   **`BatchNode`**: Like a worker designed to process a whole crate of items at once, taking a list of things and processing each one within a single Node. Good for chunking large data.
*   **`BatchFlow`**: Like running the entire assembly line repeatedly, once for each item in a list (e.g., processing multiple files). Good for applying the same workflow to different starting items.

Let's explore them!

## `BatchNode`: Processing Items in a Crate

Imagine a worker ([Node](02_node.md)) whose job is to count widgets. Normally, you give them one widget, they count it (1), and they're done. But what if you have a whole crate of widgets?

A `BatchNode` is like a worker designed specifically for that crate.

1.  **`prep(shared)`**: This step doesn't just get one widget ready. Instead, it **gets the whole crate** (an *iterable*, like a list of items) and returns it.
2.  **`exec(item)`**: This step is then performed **once for each item** found in the crate returned by `prep`. It processes one item at a time.
3.  **`post(shared, prep_res, exec_res_list)`**: After *all* items from the crate have been processed by `exec`, this step gets the original crate (`prep_res`) and, importantly, a **list of all the results** (`exec_res_list`) from each individual `exec` call. It can then combine or summarize these results.

**Use Case: Counting Words in Text Chunks**

Let's say we have a large piece of text in our [Shared Store](03_shared_store.md) under the key `"large_text"`. We want to count the total words, but the text is too big to process at once. We can use a `BatchNode` to split it into chunks and count words in each chunk.

**1. Define the `BatchNode`:**

```python
from pocketflow import BatchNode, Flow

class WordCounterNode(BatchNode):
    def prep(self, shared):
        # Get the large text
        text = shared.get("large_text", "")
        # Split into chunks (e.g., by paragraphs or fixed size)
        chunks = text.split('\n\n') # Simple chunking by double newline
        print(f"WordCounter - Prep: Created {len(chunks)} chunks.")
        # Return the list of chunks (our 'crate')
        return chunks

    def exec(self, chunk):
        # This runs for EACH chunk in the list from prep
        word_count = len(chunk.split()) # Count words in this chunk
        print(f"  WordCounter - Exec: Chunk has {word_count} words.")
        # Return the count for this chunk
        return word_count

    def post(self, shared, prep_res, exec_res_list):
        # exec_res_list is the list of word counts from all chunks
        # e.g., [150, 210, 95]
        print(f"WordCounter - Post: Received counts: {exec_res_list}")
        total_words = sum(exec_res_list)
        # Store the final result
        shared['total_word_count'] = total_words
        print(f"WordCounter - Post: Total words = {total_words}")
        # Return default action
        return None
```

*   `prep` returns a `list` of text chunks.
*   `exec` takes a single `chunk` and returns its word count (an `int`).
*   `post` receives `exec_res_list` (a `list` of `int`s) and calculates the `sum`.

**2. Run it in a Flow:**

```python
# Create instances
word_count_node = WordCounterNode()

# Create a simple flow
word_count_flow = Flow(start=word_count_node)

# Prepare shared data with some text
shared_data = {
    "large_text": "This is the first paragraph.\n\nThis is the second, slightly longer one.\n\nAnd a third."
}

# Run the flow
print("Starting Word Count Flow...")
word_count_flow.run(shared_data)
print("Word Count Flow finished.")

# Check the result
print(f"Final shared_data: {shared_data}")
```

**Example Output:**

```
Starting Word Count Flow...
WordCounter - Prep: Created 3 chunks.
  WordCounter - Exec: Chunk has 5 words.
  WordCounter - Exec: Chunk has 7 words.
  WordCounter - Exec: Chunk has 4 words.
WordCounter - Post: Received counts: [5, 7, 4]
WordCounter - Post: Total words = 16
Word Count Flow finished.
Final shared_data: {'large_text': '...', 'total_word_count': 16}
```

The `WordCounterNode` automatically looped through the chunks provided by `prep`, ran `exec` for each, collected the results, and gave the list of results to `post`.

## `BatchFlow`: Running the Assembly Line Repeatedly

Now, let's go back to our email categorization example. We don't want to process chunks *of one email*; we want to run the *entire categorization process* for *multiple different emails*.

A `BatchFlow` is designed for this. It wraps around an existing [Flow](01_flow.md) (or even a single [Node](02_node.md)) and runs it multiple times.

1.  **`prep(shared)`**: This step doesn't return data directly. Instead, it returns a **list of parameter dictionaries**. Each dictionary in the list represents one run of the underlying flow, providing specific parameters for that run.
2.  **Underlying Flow Execution**: PocketFlow then takes the [Flow](01_flow.md) (or [Node](02_node.md)) that the `BatchFlow` was configured to `start` with. It runs this underlying flow **once for each parameter dictionary** returned by `prep`. The parameters from the dictionary are made available to the nodes within that specific run.
3.  **`post(shared, prep_res, exec_res_list)`**: This is called *after* all the underlying flow runs are complete. `prep_res` is the list of parameter dictionaries, and `exec_res_list` contains the *final action* returned by each of those flow runs (often not used if the flows modify the `shared` store directly).

**Use Case: Categorize Multiple Emails**

Let's assume we have a simple flow (`categorize_one_email_flow`) that takes an `email_id` parameter, loads the email content from `shared_data['emails'][email_id]`, categorizes it (e.g., "Spam", "Support", "General"), and stores the result in `shared_data['results'][email_id]`.

**1. Define the Base Flow (Simplified):**

```python
from pocketflow import Node, Flow

# Node that categorizes one email based on its ID
class CategorizeEmailNode(Node):
    def prep(self, shared):
        # Get email_id from parameters passed by BatchFlow
        email_id = self.params.get('email_id')
        # Get email content from shared store (using the ID)
        email_content = shared.get('emails', {}).get(email_id, "")
        print(f"  CategorizeEmail - Prep: Processing Email ID {email_id}")
        return email_content # Pass content to exec

    def exec(self, email_content):
        # Dummy categorization logic
        if "urgent" in email_content.lower():
            category = "Urgent"
        elif "spam" in email_content.lower():
            category = "Spam"
        else:
            category = "General"
        print(f"    CategorizeEmail - Exec: Category = {category}")
        return category

    def post(self, shared, prep_res, category):
        email_id = self.params.get('email_id')
        # Store result in shared store, keyed by email_id
        if 'results' not in shared: shared['results'] = {}
        shared['results'][email_id] = category
        print(f"  CategorizeEmail - Post: Stored category for Email ID {email_id}")
        return None # End of this single email flow

# Create the flow for processing ONE email
categorize_node = CategorizeEmailNode()
categorize_one_email_flow = Flow(start=categorize_node)
```

*   This flow uses `self.params.get('email_id')` to know which email it's working on. The `BatchFlow` will provide this parameter.

**2. Define the `BatchFlow`:**

```python
from pocketflow import BatchFlow

class EmailBatchFlow(BatchFlow):
    def prep(self, shared):
        # Get list of email IDs from shared store
        email_ids = list(shared.get('emails', {}).keys()) # e.g., [101, 102, 103]
        # Create the list of parameter dictionaries
        params_list = [{"email_id": id} for id in email_ids]
        print(f"EmailBatchFlow - Prep: Will run for IDs: {email_ids}")
        # Return this list
        return params_list

    def post(self, shared, prep_res, exec_res_list):
        # This runs after all emails are processed
        print(f"EmailBatchFlow - Post: Finished processing all emails.")
        return None
```

*   `prep` generates `[{"email_id": 101}, {"email_id": 102}, {"email_id": 103}]`.

**3. Create and Run the Batch Flow:**

```python
# Create the BatchFlow, telling it to run 'categorize_one_email_flow'
email_batch_processor = EmailBatchFlow(start=categorize_one_email_flow) # STARTs the flow!

# Prepare shared data with emails
shared_data = {
    "emails": {
        101: "This is a general inquiry.",
        102: "URGENT: Server down!",
        103: "Buy cheap spam viagra now!"
    }
}

# Run the batch flow
print("Starting Email Batch Flow...")
email_batch_processor.run(shared_data)
print("Email Batch Flow finished.")

# Check the results
print(f"Final shared_data: {shared_data}")
```

**Example Output:**

```
Starting Email Batch Flow...
EmailBatchFlow - Prep: Will run for IDs: [101, 102, 103]
  CategorizeEmail - Prep: Processing Email ID 101  # Start Run 1
    CategorizeEmail - Exec: Category = General
  CategorizeEmail - Post: Stored category for Email ID 101
  CategorizeEmail - Prep: Processing Email ID 102  # Start Run 2
    CategorizeEmail - Exec: Category = Urgent
  CategorizeEmail - Post: Stored category for Email ID 102
  CategorizeEmail - Prep: Processing Email ID 103  # Start Run 3
    CategorizeEmail - Exec: Category = Spam
  CategorizeEmail - Post: Stored category for Email ID 103
EmailBatchFlow - Post: Finished processing all emails.
Email Batch Flow finished.
Final shared_data: {'emails': {101: '...', 102: '...', 103: '...'}, 'results': {101: 'General', 102: 'Urgent', 103: 'Spam'}}
```

The `EmailBatchFlow` ran the `categorize_one_email_flow` three times, once for each `email_id` provided by its `prep` method. Each run correctly used its specific `email_id` parameter.

## How It Works Internally (Synchronous Batching)

Let's peek under the hood to see how PocketFlow handles these synchronous loops.

**`BatchNode` Internal Walkthrough:**

1.  A [Flow](01_flow.md) calls `batch_node._run(shared)`.
2.  `batch_node._run` calls `self.prep(shared)` to get the iterable (e.g., `chunks = ['chunk1', 'chunk2']`).
3.  `batch_node._run` then calls its *own* internal `_exec(chunks)`.
4.  Inside `BatchNode._exec(chunks)`:
    *   It creates an empty list, `results = []`.
    *   It loops through each `item` in `chunks`.
    *   For each `item`, it calls `super(BatchNode, self)._exec(item)`. This cleverly calls the `_exec` method of the *parent* class ([Node](02_node.md)), which handles retries and eventually calls *your* `exec(item)` implementation.
    *   It appends the result of `your_exec(item)` to the `results` list.
    *   After the loop, it returns the completed `results` list (e.g., `[count1, count2]`).
5.  `batch_node._run` receives this `results` list back from `_exec`.
6.  `batch_node._run` calls `self.post(shared, chunks, results)` with the original items and the collected results.
7.  The action returned by `post` is returned to the [Flow](01_flow.md).

```mermaid
sequenceDiagram
    participant Flow
    participant BNode as BatchNode
    participant SExec as super()._exec(item)
    participant UExec as Your exec(item)

    Flow->>BNode: _run(shared)
    BNode->>BNode: prep(shared)
    BNode-->>BNode: returns items=['i1', 'i2']
    BNode->>BNode: _exec(items) # BatchNode's loop logic
    Note right of BNode: Loop starts (item = 'i1')
    BNode->>SExec: super()._exec('i1') # Calls Node's exec logic
    SExec->>UExec: exec('i1') # Your code runs
    UExec-->>SExec: returns result1
    SExec-->>BNode: returns result1
    Note right of BNode: Loop continues (item = 'i2')
    BNode->>SExec: super()._exec('i2')
    SExec->>UExec: exec('i2')
    UExec-->>SExec: returns result2
    SExec-->>BNode: returns result2
    Note right of BNode: Loop ends
    BNode-->>BNode: returns results=[result1, result2]
    BNode->>BNode: post(shared, items, results)
    BNode-->>Flow: returns action
```

**`BatchFlow` Internal Walkthrough:**

1.  You call `batch_flow.run(shared)`. This internally calls `batch_flow._run(shared)`.
2.  `batch_flow._run` calls `self.prep(shared)` to get the list of parameter dictionaries (e.g., `params_list = [{'id':1}, {'id':2}]`).
3.  `batch_flow._run` then enters a loop, iterating through each `param_dict` in `params_list`.
4.  Inside the loop (for the current `param_dict`):
    *   It merges `param_dict` with any existing parameters of the `BatchFlow` itself.
    *   It calls `self._orch(shared, merged_params)`. This is the standard [Flow](01_flow.md) orchestrator method, which runs the underlying flow (the one specified in `BatchFlow(start=...)`) using the specific `merged_params` for this iteration.
5.  After the loop finishes (meaning the underlying flow has run for every `param_dict`), `batch_flow._run` calls `self.post(shared, params_list, None)` (the list of final actions from each run isn't collected by default in the synchronous `BatchFlow`).
6.  The action returned by `post` is returned.

```mermaid
sequenceDiagram
    participant User
    participant BFlow as BatchFlow
    participant Orch as self._orch(...)

    User->>BFlow: run(shared)
    BFlow->>BFlow: _run(shared) # BatchFlow's logic
    BFlow->>BFlow: prep(shared)
    BFlow-->>BFlow: returns params_list=[p1, p2]
    Note right of BFlow: Loop starts (params = p1)
    BFlow->>Orch: _orch(shared, p1) # Run underlying flow with p1
    Orch-->>Orch: (Executes underlying flow nodes...)
    Orch-->>BFlow: returns final_action1
    Note right of BFlow: Loop continues (params = p2)
    BFlow->>Orch: _orch(shared, p2) # Run underlying flow with p2
    Orch-->>Orch: (Executes underlying flow nodes...)
    Orch-->>BFlow: returns final_action2
    Note right of BFlow: Loop ends
    BFlow->>BFlow: post(shared, params_list, None)
    BFlow-->>User: returns action from post
```

**Code Snippets:**

Here are the relevant simplified implementations from `pocketflow/__init__.py`:

```python
# Simplified from pocketflow/__init__.py

class BatchNode(Node):
    # Overrides Node's _exec method
    def _exec(self, items):
        # Loop through items from prep, call parent's _exec for each
        return [super(BatchNode, self)._exec(i) for i in (items or [])]
        # super()._exec handles retries and calls self.exec(item)

class BatchFlow(Flow):
    # Overrides Flow's _run method
    def _run(self, shared):
        # Get list of parameter dictionaries from prep
        prep_res = self.prep(shared) or []
        # Loop through each parameter dictionary
        for batch_params in prep_res:
            # Run the core flow orchestration (_orch) for these params
            # Merges batch_params with flow's own params
            self._orch(shared, {**self.params, **batch_params})
        # Call post after all runs are complete
        # Note: exec_res is None here for synchronous BatchFlow
        return self.post(shared, prep_res, None)
```

## Conclusion

You've now learned about synchronous **Batch Processing** in PocketFlow!

*   It helps you efficiently process **large datasets** or run the **same workflow multiple times**.
*   **`BatchNode`** is ideal for breaking a single large task into chunks within one Node (`prep` returns iterable, `exec` runs per item, `post` gets list of results).
*   **`BatchFlow`** is perfect for running an entire existing [Flow](01_flow.md) multiple times with different starting parameters (`prep` returns list of param dicts, flow runs once per dict).
*   These operate **synchronously**, processing items or flow runs one after another, which is often sufficient and simpler than parallel processing when speed isn't limited by waiting.

These batching tools are essential for building robust applications that handle real-world data volumes and repetitive tasks cleanly.

We've covered the core components, design patterns, asynchronous execution, parallel processing, and now batch processing. You have a powerful toolkit for building complex workflows! In the final chapter, we'll provide some practical tips and guidance for building agentic systems using PocketFlow in the [Agentic Coding Guide](08_agentic_coding_guide.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)