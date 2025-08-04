# Chapter 4: Design Patterns (Agent, RAG, Workflow, etc.)

Welcome to Chapter 4! In the previous chapters, we learned about the core building blocks of PocketFlow:
*   The [Flow](01_flow.md) as the manager of our workflow.
*   The [Node](02_node.md) as the individual worker performing tasks.
*   The [Shared Store](03_shared_store.md) as the communication hub where Nodes exchange information.

Now that we have these fundamental pieces, we can start assembling them in common ways to build different kinds of applications. Think of it like having standard LEGO bricks – now we can learn some common blueprints to build cool things like cars, houses, or spaceships!

These "blueprints" or standard ways of arranging [Nodes](02_node.md) and [Flows](01_flow.md) are called **Design Patterns**. They are reusable solutions for common problems you'll encounter when building applications, especially those involving Large Language Models (LLMs).

In this chapter, we'll explore three popular design patterns you can easily build with PocketFlow:

1.  **Workflow Pattern:** Breaking down a large task into a sequence of smaller steps.
2.  **RAG Pattern (Retrieval-Augmented Generation):** Looking up relevant information before asking an LLM to generate an answer.
3.  **Agent Pattern:** Creating a system that can make decisions and choose its own next actions.

Let's dive in!

## What are Design Patterns in PocketFlow?

Imagine you work at a factory that builds different kinds of machines. You have assembly lines ([Flows](01_flow.md)) and specialized work stations ([Nodes](02_node.md)).

*   To build a simple **conveyor belt** (a basic **Workflow**), you might have stations for: `CutMetal` -> `AssembleFrame` -> `AttachBelt`. It's a straight line.
*   To build a **smart robot arm** that first checks a sensor (**Retrieval**) before deciding where to move (**Generation**), you need a different assembly line structure (a **RAG** pattern).
*   To build a **self-driving delivery drone** that needs to decide whether to fly straight, turn, or land based on obstacles (an **Agent** pattern), you need yet another structure, possibly with decision points and loops.

Design Patterns in PocketFlow are like these **standard blueprints** for structuring your [Flows](01_flow.md) and [Nodes](02_node.md) to create these different kinds of "machines" or LLM applications. They show you proven ways to connect your workers ([Nodes](02_node.md)) using the assembly line manager ([Flow](01_flow.md)) and the shared toolbox ([Shared Store](03_shared_store.md)).

## Pattern 1: The Workflow Pattern (Task Decomposition)

*   **Problem:** Sometimes, a task is too complex to do in one go. Asking an LLM to "write a complete blog post about AI safety from scratch" might produce okay results, but often it's better to break it down.
*   **Solution:** Decompose the complex task into a sequence of smaller, more focused steps.
*   **Analogy:** Following a recipe to bake a cake. You don't just mix everything at once; you follow steps: mix dry ingredients, mix wet ingredients, combine, bake, frost.

This is the simplest pattern, often just a linear sequence of [Nodes](02_node.md).

**Use Case: Writing an Article**

Let's use the example from the PocketFlow cookbook (`pocketflow-workflow`): writing an article. Instead of one giant step, we break it down:

1.  **Generate Outline:** Ask the LLM to create an outline for the article topic.
2.  **Write Content:** Ask the LLM to write content for *each section* of the outline.
3.  **Apply Style:** Ask the LLM to rewrite the combined content in a specific style (e.g., conversational).

**How it looks in PocketFlow:**

```mermaid
graph LR
    A[Generate Outline] --> B(Write Content);
    B --> C(Apply Style);
```

**Implementation Sketch:**

We would define three [Nodes](02_node.md): `GenerateOutline`, `WriteContent`, and `ApplyStyle`. Each Node would likely call an LLM with a specific prompt for its sub-task. They communicate using the [Shared Store](03_shared_store.md).

```python
from pocketflow import Node, Flow
# Assume call_llm(prompt) function exists

class GenerateOutline(Node):
    def prep(self, shared):
        return shared["topic"] # Get topic from shared store
    def exec(self, topic):
        # Ask LLM for outline
        return call_llm(f"Create outline for: {topic}")
    def post(self, shared, prep_res, outline):
        shared["outline"] = outline # Store outline in shared store

class WriteContent(Node):
    def prep(self, shared):
        return shared["outline"] # Get outline from shared store
    def exec(self, outline):
        # Ask LLM to write content for the outline
        return call_llm(f"Write content for outline: {outline}")
    def post(self, shared, prep_res, draft):
        shared["draft"] = draft # Store draft in shared store

class ApplyStyle(Node):
    def prep(self, shared):
        return shared["draft"] # Get draft from shared store
    def exec(self, draft):
        # Ask LLM to apply style
        return call_llm(f"Rewrite in conversational style: {draft}")
    def post(self, shared, prep_res, final_article):
        shared["final_article"] = final_article # Store final article

# Connect the nodes in sequence (using the default action)
outline_node = GenerateOutline()
write_node = WriteContent()
style_node = ApplyStyle()

outline_node >> write_node >> style_node

# Create the Flow
article_workflow = Flow(start=outline_node)

# Run it
shared_data = {"topic": "Benefits of PocketFlow"}
article_workflow.run(shared_data)
print(f"Final Article: {shared_data.get('final_article', 'Not generated yet')}")
```

*   `GenerateOutline` takes the `"topic"` from the [Shared Store](03_shared_store.md) and puts the `"outline"` back.
*   `WriteContent` reads the `"outline"` and writes the `"draft"`.
*   `ApplyStyle` reads the `"draft"` and writes the `"final_article"`.
*   The `>>` operator connects them, making the [Flow](01_flow.md) run them one after another using the default action.

This pattern is great for tasks that have clear, sequential steps. You can find a more detailed example in the [Article Writing Workflow cookbook](https://github.com/The-Pocket/PocketFlow/tree/main/cookbook/pocketflow-workflow).

## Pattern 2: The RAG Pattern (Retrieval-Augmented Generation)

*   **Problem:** You want an LLM to answer questions based on specific documents or up-to-date information (like recent news), but you can't fit all that information into the LLM's prompt (it's too long, too expensive, or the LLM might ignore parts of it - the "lost in the middle" problem).
*   **Solution:** First, **retrieve** only the most relevant pieces of information from your knowledge source (like finding the right page in a textbook). Then, **augment** the LLM's prompt with this retrieved information when asking it to **generate** the answer.
*   **Analogy:** You're writing an essay about penguins. Instead of reading every book about birds, you go to the library index, find the specific books or chapters *about penguins* (**Retrieve**), read those (**Augment** your knowledge), and then write your essay (**Generate**).

RAG usually involves two stages:

1.  **Offline Indexing:** Prepare your knowledge source so you can search it quickly. This is like creating the index cards for the library. You usually do this once or periodically.
2.  **Online Querying:** When a user asks a question, search the index for relevant info and generate the answer. This happens every time a question is asked.

**Use Case: Q&A over Your Documents**

Imagine you have several text files about PocketFlow, and you want to ask questions about them.

**How it looks in PocketFlow:**

*   **Offline Flow (Building the Library Index):**

```mermaid
graph TD
    A[Chunk Documents] --> B(Embed Chunks);
    B --> C(Store Index);
```

*   **Online Flow (Answering a Question):**

```mermaid
graph TD
    D[Embed Query] --> E(Retrieve Chunks);
    E --> F(Generate Answer);
```

**Implementation Sketch:**

We need Nodes for each step. Let's focus on the Online Flow.

```python
from pocketflow import Node, Flow
# Assume functions exist:
# get_embedding(text) -> returns a vector (list of numbers)
# search_index(index, query_vector, top_k=1) -> returns relevant chunk text
# call_llm(prompt) -> asks the LLM

# Node to turn the user's question into a vector
class EmbedQuery(Node):
    def prep(self, shared):
        return shared["question"] # Get question from shared store
    def exec(self, question):
        return get_embedding(question)
    def post(self, shared, prep_res, query_embedding):
        shared["query_embedding"] = query_embedding # Store vector

# Node to search the pre-built index using the query vector
class RetrieveDocs(Node):
    def prep(self, shared):
        # Needs the query vector AND the pre-built index/chunks
        return shared["query_embedding"], shared["vector_index"], shared["all_chunks"]
    def exec(self, inputs):
        query_emb, index, chunks = inputs
        # Find the most relevant chunk text using vector search
        relevant_chunk = search_index(index, query_emb, top_k=1)
        return relevant_chunk
    def post(self, shared, prep_res, retrieved_chunk):
        shared["retrieved_chunk"] = retrieved_chunk # Store the found text

# Node to generate the answer using the question and retrieved text
class GenerateAnswer(Node):
    def prep(self, shared):
        return shared["question"], shared["retrieved_chunk"]
    def exec(self, inputs):
        question, chunk = inputs
        prompt = f"Use this context to answer the question:\nContext: {chunk}\n\nQuestion: {question}\nAnswer:"
        return call_llm(prompt)
    def post(self, shared, prep_res, answer):
        shared["answer"] = answer # Store the final answer

# Connect the Online Flow nodes
embed_q_node = EmbedQuery()
retrieve_node = RetrieveDocs()
generate_node = GenerateAnswer()

embed_q_node >> retrieve_node >> generate_node

# Create the Online Flow
rag_online_flow = Flow(start=embed_q_node)

# Assume offline flow ran and populated shared_data with:
# shared_data['vector_index'] = ...
# shared_data['all_chunks'] = [...]

# Run the Online Flow for a question
shared_data["question"] = "How do I install PocketFlow?"
rag_online_flow.run(shared_data)
print(f"Answer: {shared_data.get('answer', 'Could not generate answer.')}")
```

*   The `EmbedQuery` Node converts the question into a format suitable for searching (a vector embedding).
*   The `RetrieveDocs` Node uses this vector to search the `vector_index` (created by the offline Flow) and find the best matching `retrieved_chunk` from `all_chunks`.
*   The `GenerateAnswer` Node combines the original `question` and the `retrieved_chunk` to ask the LLM for the final `answer`.
*   The [Shared Store](03_shared_store.md) is crucial for passing the question, embeddings, index, chunks, and the final answer between these steps.

The RAG pattern is essential for building chatbots and Q&A systems that need access to specific or current information. You can see a full example in the [RAG cookbook](https://github.com/The-Pocket/PocketFlow/tree/main/cookbook/pocketflow-rag).

## Pattern 3: The Agent Pattern (Decision Making)

*   **Problem:** Sometimes, the steps aren't fixed in advance. The system needs to decide *what to do next* based on the current situation. Maybe it needs to search the web, maybe it needs to use a tool, maybe it has enough information to answer.
*   **Solution:** Create an "Agent" - a system that uses an LLM not just to generate text, but to *decide* the next action. This often involves loops, where the agent performs an action, assesses the result, and decides again.
*   **Analogy:** A detective investigating a case. They gather clues (`Shared Store` context), decide whether to interview a witness (`Action: interview`), search a location (`Action: search`), or write the final report (`Action: report`). The decision depends on the clues found so far.

**Use Case: A Simple Research Agent**

Let's build an agent that answers a question. It can either:
1.  **Search** the web for more information if needed.
2.  **Answer** the question if it thinks it has enough information.

**How it looks in PocketFlow:**

```mermaid
graph TD
    A[Decide Action] -->|"search"| B(Search Web);
    A -->|"answer"| C(Answer Question);
    B --> A; subgraph Loop
direction TB B end
```

Notice the loop! After searching, the agent goes back to decide again.

**Implementation Sketch:**

We need three Nodes: `DecideAction`, `SearchWeb`, and `AnswerQuestion`. The key is the `DecideAction` Node, which returns an "Action" string ("search" or "answer") to control the [Flow](01_flow.md).

```python
from pocketflow import Node, Flow
# Assume functions exist:
# call_llm(prompt)
# search_web(query)

# The "brain" of the agent - decides the next step
class DecideAction(Node):
    def prep(self, shared):
        # Get current context (previous search results, etc.)
        context = shared.get("context", "No information yet.")
        query = shared["query"]
        return query, context
    def exec(self, inputs):
        query, context = inputs
        # Ask LLM to decide: search or answer?
        prompt = f"""
Based on the query '{query}' and the current context:
'{context}'
Should I 'search' for more info or 'answer' now?
Respond ONLY with 'search' or 'answer'."""
        decision = call_llm(prompt).strip().lower()
        # If searching, also decide WHAT to search for (simplified here)
        if decision == "search":
            search_term = call_llm(f"What should I search for regarding: {query}?").strip()
            return {"action": "search", "term": search_term}
        else:
            return {"action": "answer"}
    def post(self, shared, prep_res, exec_res):
        if exec_res["action"] == "search":
            shared["search_term"] = exec_res["term"] # Store search term
        # Return the action string ("search" or "answer")
        return exec_res["action"]

# Node to perform a web search
class SearchWeb(Node):
    def prep(self, shared):
        return shared["search_term"] # Get term from shared store
    def exec(self, term):
        return search_web(term)
    def post(self, shared, prep_res, search_result):
        # Add result to context in shared store
        old_context = shared.get("context", "")
        shared["context"] = f"{old_context}\nSearch for '{shared['search_term']}': {search_result}"
        # Always go back to Decide node after searching
        return "decide" # Use a specific action to loop back

# Node to generate the final answer
class AnswerQuestion(Node):
    def prep(self, shared):
        return shared["query"], shared.get("context", "No context available.")
    def exec(self, inputs):
        query, context = inputs
        prompt = f"Answer the query '{query}' using context:\n{context}"
        return call_llm(prompt)
    def post(self, shared, prep_res, final_answer):
        shared["answer"] = final_answer # Store final answer
        # End of flow - return None for default (which stops if no path)

# Connect the nodes with branching and looping
decide_node = DecideAction()
search_node = SearchWeb()
answer_node = AnswerQuestion()

# Branching from DecideAction
decide_node - "search" >> search_node
decide_node - "answer" >> answer_node

# Loop back from SearchWeb to DecideAction
# We need a specific action name for the connection if the node
# doesn't just return "default". SearchWeb returns "decide".
search_node - "decide" >> decide_node

# Create the Agent Flow
agent_flow = Flow(start=decide_node)

# Run the agent
shared_data = {"query": "What is PocketFlow?"}
agent_flow.run(shared_data)
print(f"Final Answer: {shared_data.get('answer', 'Agent did not answer.')}")
```

*   The `DecideAction` Node is the core. Its `post` method returns either `"search"` or `"answer"`.
*   The [Flow](01_flow.md) uses these action strings:
    *   If `"search"`, it goes to `search_node` (`decide_node - "search" >> search_node`).
    *   If `"answer"`, it goes to `answer_node` (`decide_node - "answer" >> answer_node`).
*   The `SearchWeb` Node performs the search and then *always returns the action `"decide"`*.
*   The Flow uses this `"decide"` action to loop back to the `decide_node` (`search_node - "decide" >> decide_node`).
*   The [Shared Store](03_shared_store.md) holds the `query`, accumulates `context` from searches, and stores the final `answer`.

Agents are powerful for tasks requiring dynamic planning and tool use. You can find a more detailed research agent in the [Agent cookbook](https://github.com/The-Pocket/PocketFlow/tree/main/cookbook/pocketflow-agent).

## Conclusion

In this chapter, we saw how the simple core ideas of PocketFlow - [Node](02_node.md), [Flow](01_flow.md), and [Shared Store](03_shared_store.md) - can be combined to create powerful **Design Patterns**:

*   **Workflow:** For breaking down complex tasks into sequential steps (like an assembly line).
*   **RAG:** For answering questions using external knowledge (like a researcher looking up facts).
*   **Agent:** For systems that make decisions and choose their own actions (like a detective).

These patterns are not rigid rules but flexible blueprints. You can mix and match them, create your own variations, and build sophisticated applications by composing these fundamental structures.

So far, all our examples have run *synchronously* – meaning each step waits for the previous one to finish completely. But what if a step involves waiting for something slow, like a long API call or a user input, and you want the application to do other things while waiting?

In the next chapter, we'll explore how PocketFlow handles this with [Asynchronous Processing (AsyncNode / AsyncFlow)](05_asynchronous_processing__asyncnode___asyncflow_.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)