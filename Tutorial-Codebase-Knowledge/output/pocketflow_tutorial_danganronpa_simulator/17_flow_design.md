# Chapter 17: Flow Design

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In our [previous chapter](16_parallel_batch_processing.md), we delved into **Parallel Batch Processing** and saw how PocketFlow's `AsyncParallelBatchFlow` enables the efficient, concurrent execution of tasks for multiple characters, which is vital for phases like voting. This is one specific *implementation* of how tasks are orchestrated.

But before we implement *how* tasks run (sequentially, in parallel, etc.), we need a high-level plan for *what* tasks need to run and in what order they should be connected to achieve the system's goals. This high-level plan is the **Flow Design**.

## What is Flow Design?

Flow Design is the conceptual blueprint for how your AI system operates. It describes the overall structure and sequence of steps (which will be implemented as [Nodes](09_nodes.md)) and how they are orchestrated to process information, interact with external tools ([Utilities](13_utilities.md)), make decisions ([AI Agents / Characters](06_ai_agents___characters.md)), and ultimately achieve the system's objectives.

Think of Flow Design as drawing a flowchart of your AI application's logic, but at a level above the specific code implementation. It outlines:

1.  **The steps involved:** What distinct operations need to happen? (These map to [Nodes](09_nodes.md)).
2.  **The sequence:** In what order should these steps occur?
3.  **The dependencies:** How do steps rely on input or results from previous steps?
4.  **The orchestration:** Should steps run sequentially, in parallel, or conditionally branch?
5.  **The patterns:** Does the overall structure resemble known patterns like Agent loops, Map Reduce pipelines, or RAG chains?

PocketFlow's **Workflows (Flows)** ([Chapter 8: Workflows (Flows)](08_workflows__flows_.md)) are the tools we use to *implement* this Flow Design in code. The design is the "what and how it connects conceptually," and the Flow is the "how it runs in PocketFlow code."

## The Need for Flow Design

Building complex AI systems, especially those involving multiple steps, interactions with external services ([LLM Integration](07_llm_integration.md)), and dynamic decision-making, can quickly become complicated. Without a clear Flow Design:

*   The logic becomes spaghetti code, hard to follow and debug.
*   It's difficult to reason about how information flows through the system.
*   Adding new features or modifying existing logic is risky and prone to errors.
*   Choosing the right PocketFlow abstractions ([Nodes](09_nodes.md), different Flow types, [Shared Store](10_shared_store.md)) becomes guesswork.

A well-defined Flow Design provides clarity, structure, and a roadmap for implementation. It allows you to visualize the process and ensure all necessary steps and connections are accounted for before writing detailed code.

## Flow Design in the Danganronpa Simulator

The Danganronpa simulator's AI system isn't a single, monolithic flow that runs from start to finish. Instead, its Flow Design is modular, with different flows being triggered by the [State Machine](04_state_machine.md) (`st.session_state.current_state` in `app.py`) during specific game phases.

The core AI logic in the simulator revolves around the `DecisionNode` ([Chapter 9: Nodes](09_nodes.md)), which represents a single character's turn to "think" and "act" (make a statement or decision) by calling the LLM. The Flow Design dictates *how* these `DecisionNode`s are orchestrated depending on the game phase.

Here are the primary Flow Designs used:

1.  **Sequential Character Turn:**
    *   **Goal:** A single character takes a turn to speak or act in sequence (e.g., during Class Trial discussion turns if implemented strictly sequentially).
    *   **Design:** A simple linear sequence: `Start` -> `DecisionNode` -> `End`. The `DecisionNode` encapsulates the entire process of gathering context, calling the LLM, and logging the result.
    *   **PocketFlow Implementation:** Could use a simple `AsyncFlow` with the `DecisionNode` as its start node. (Note: In the current `app.py`, strict sequential speaking turns are often handled by iterating through a list of actors *within* the main `while True` loop, calling the `DecisionNode` flow for each, rather than a single large sequential Flow).
    *   **Diagram (Conceptual Sequential Flow):**
        ```mermaid
        flowchart LR
            A[Start] --> B(DecisionNode<br>Character X) --> C[End]
        ```

2.  **Parallel Character Actions:**
    *   **Goal:** Multiple characters take a decision or act simultaneously (e.g., Blackened discussion/vote, Class Trial vote).
    *   **Design:** A batch process where the same decision-making logic is applied to a list of characters concurrently.
    *   **PocketFlow Implementation:** Uses an `AsyncParallelBatchFlow` ([Chapter 16: Parallel Batch Processing](16_parallel_batch_processing.md)) with the `DecisionNode` as its start node. The `prep_async` of the batch flow identifies the list of actors from the [Shared Store](10_shared_store.md).
    *   **Diagram (Parallel Batch Flow Design):**
        ```mermaid
        flowchart LR
            A[Start Parallel Batch] --> B(AsyncParallelBatchFlow<br>Start Node: DecisionNode) --> C[End Parallel Batch]
            B -- Processes for each actor in batch --> D(DecisionNode<br>Actor 1)
            B -- Processes for each actor in batch --> E(DecisionNode<br>Actor 2)
            B -- ... concurrently ... --> F(DecisionNode<br>Actor N)
        ```

These Flow Designs are relatively simple, focusing on the orchestration of the core `DecisionNode`. More complex AI systems might involve Flow Designs incorporating other patterns:

*   **Agent Loops:** A Flow that loops back on itself, allowing an agent (Node) to decide its next action based on previous results ([Agent Design Pattern](docs/design_pattern/agent.md)). While our `DecisionNode` makes decisions *within* its turn (what to say, who to vote for), the *progression* of the game phases (discussion -> vote -> reveal) is handled by the [State Machine](04_state_machine.md) in `app.py`, not an Agent loop within a single Flow.
*   **RAG Chains:** A sequence of Nodes for retrieval (querying database/vector store) and generation (LLM call using retrieved context) ([RAG Design Pattern](docs/design_pattern/rag.md)). Our `DecisionNode.prep_async` performs the retrieval step (querying the database for history), and `exec_async` performs the generation step (calling the LLM), effectively implementing a mini-RAG chain *within* the node, rather than as a multi-node flow.
*   **Map Reduce:** Breaking a large task into smaller, parallel "map" tasks followed by an "reduce" step to combine results ([Map Reduce Design Pattern](docs/design_pattern/mapreduce.md)). Our parallel voting phase is a form of Map (each player votes independently) + Reduce (the `tally_votes` utility combines the votes), but implemented with a `ParallelBatchFlow` for the 'Map' and separate game logic for the 'Reduce'.

The key takeaway is that Flow Design is about identifying these structures and choosing the appropriate PocketFlow abstractions (like `AsyncFlow`, `AsyncParallelBatchFlow`) and [Nodes](09_nodes.md) (like `DecisionNode`) to implement them.

## Implementing Flow Design with PocketFlow

PocketFlow provides the syntax to define these designed flows.

A simple sequential flow is defined by connecting nodes using `>>` or `- "action" >>`:

```python
# Simplified conceptual example (not directly used for sequential turns in app.py)
from pocketflow import Flow
from nodes import DecisionNode
# Assuming other nodes like ProcessStatementNode, LogActionNode exist

# Design: Get decision -> Process statement -> Log action
get_decision_node = DecisionNode(...)
process_statement_node = ProcessStatementNode(...)
log_action_node = LogActionNode(...)

# Implementation: Connect nodes in a Flow
get_decision_node >> process_statement_node >> log_action_node

# Create the Flow instance
sequential_turn_flow = Flow(start=get_decision_node)

# To run this flow:
# shared_state = {...} # st.session_state
# sequential_turn_flow.run(shared_state) # For sync flows
# asyncio.run(sequential_turn_flow.run_async(shared_state)) # For async flows
```
*Explanation:* This code implements a simple sequential Flow Design using PocketFlow's `>>` operator to define the transitions between nodes. The `Flow` object encapsulates this sequence.

The parallel batch flow, as seen in [Chapter 16: Parallel Batch Processing](16_parallel_batch_processing.md), is implemented using the `AsyncParallelBatchFlow`:

```python
# Simplified snippet from flow.py
from pocketflow import AsyncParallelBatchFlow
from nodes import DecisionNode

class ParallelCharacterDecisionFlow(AsyncParallelBatchFlow):
    async def prep_async(self, shared: dict) -> list[dict]:
        # Reads the list of actors from shared state (st.session_state)
        acting_characters = shared.get("acting_characters")
        return [{"character_name": name} for name in acting_characters]

def create_parallel_decision_flow() -> AsyncParallelBatchFlow:
    # The DecisionNode is the single task run in parallel for each item in the batch
    decision_node = DecisionNode(max_retries=3, wait=1)
    # The ParallelCharacterDecisionFlow class defines the batch logic in its prep_async
    parallel_flow = ParallelCharacterDecisionFlow(start=decision_node)
    return parallel_flow

# How this is used in app.py (State Machine logic):
# # 1. Identify actors
# actors_list = [...] # Query DB for living Blackened, or all living players, etc.
# # 2. Put actors list into shared state
# st.session_state["acting_characters"] = actors_list
# # 3. Create and run the parallel flow
# parallel_flow_instance = create_parallel_decision_flow()
# import asyncio
# asyncio.run(parallel_flow_instance.run_async(st.session_state))
# # 4. Clean up shared state
# st.session_state.pop("acting_characters", None)
# # 5. Proceed to next state...
```
*Explanation:* The `create_parallel_decision_flow` function defines a parallel batch flow. The `ParallelCharacterDecisionFlow` class specifies *how* to get the batch items (from `shared["acting_characters"]`), and the `DecisionNode` instance specifies *what* task to run concurrently for each item in the batch. The `app.py` script then triggers this flow at the appropriate time, providing the list of actors via the [Shared Store](10_shared_store.md).

## Flow Design and the State Machine

In this project, the [State Machine](04_state_machine.md) implemented in `app.py` is the top-level orchestrator. It doesn't implement the detailed steps of each phase itself; instead, it determines which phase the game is in and then triggers the appropriate underlying logic, which often involves running a specific Flow designed for that phase.

```mermaid
sequenceDiagram
    participant GameState as Game State Machine (app.py)
    participant SharedStore as Shared Store (st.session_state)
    participant SequentialFlow as Sequential Character Flow (Conceptual)
    participant ParallelFlow as Parallel Batch Flow
    participant DecisionNode as DecisionNode

    GameState->>GameState: Check current_state
    alt If State requires sequential turn
        GameState->>SequentialFlow: Create Sequential Flow (e.g., for Character X)
        GameState->>SharedStore: Pass shared=st.session_state
        GameState->>SequentialFlow: Run Flow (await run_async)
        SequentialFlow->>DecisionNode: Run DecisionNode for X
        DecisionNode-->>SequentialFlow: Node complete
        SequentialFlow-->>GameState: Flow complete
    else If State requires parallel action
        GameState->>Database: Query actors for phase
        Database-->>GameState: List of Actors [A, B, C]
        GameState->>SharedStore: Set 'acting_characters' = [A, B, C]
        GameState->>ParallelFlow: Create Parallel Flow
        GameState->>SharedStore: Pass shared=st.session_state
        GameState->>ParallelFlow: Run Flow (await run_async)
        ParallelFlow->>DecisionNode: Run DecisionNode for A (concurrently)
        ParallelFlow->>DecisionNode: Run DecisionNode for B (concurrently)
        ParallelFlow->>DecisionNode: Run DecisionNode for C (concurrently)
        DecisionNode-->>ParallelFlow: Node A complete
        DecisionNode-->>ParallelFlow: Node B complete
        DecisionNode-->>ParallelFlow: Node C complete
        ParallelFlow-->>GameState: Flow complete (all nodes finished)
        GameState->>SharedStore: Remove 'acting_characters'
    end
    GameState->>GameState: Update current_state / Call st.rerun()
```
*Explanation:* The diagram shows the `GameState` in `app.py` checking its current state. Based on the state, it decides whether to run a sequential process (like a single character's turn) or a parallel batch process (like multiple characters voting). It creates the appropriate Flow instance and runs it, passing the `SharedStore`. The Flow then orchestrates the execution of the `DecisionNode`s according to its design (sequentially or in parallel). Once the Flow completes, control returns to the `GameState`, which updates the state and prepares for the next phase.

## Flow Design and the Agentic Coding Methodology

Flow Design is a critical step in the [Agentic Coding Methodology](18_agentic_coding_methodology.md). It corresponds directly to **Step 2: Flow Design** where the human (or an AI assisting the human) outlines the high-level orchestration of the AI system.

*   **Human Role:** Define the overall process, identify the main steps ([Nodes](09_nodes.md)), determine how they should connect (sequential, parallel, conditional), and choose applicable design patterns (Agent, Map Reduce, RAG).
*   **AI Role:** Assist in refining the flow, suggest alternative structures, and most importantly, help implement the individual [Nodes](09_nodes.md) and the PocketFlow code for the [Workflows (Flows)](08_workflows__flows_.md) based on the human-defined design.

A clear Flow Design ensures that the subsequent implementation steps (defining Nodes, writing code) are focused and aligned with the overall system architecture.

## Conclusion

Flow Design is the high-level conceptual blueprint that dictates how the individual steps ([Nodes](09_nodes.md)) of an AI system are orchestrated. In the Danganronpa simulator, the Flow Design centers around orchestrating the `DecisionNode`s for individual or multiple characters, using PocketFlow's `AsyncFlow` (conceptually for sequential turns) and `AsyncParallelBatchFlow` ([Chapter 8: Workflows (Flows)](08_workflows__flows_.md), [Chapter 16: Parallel Batch Processing](16_parallel_batch_processing.md)) for parallel actions. This design is triggered by the [State Machine](04_state_machine.md) in `app.py` and relies on the [Shared Store](10_shared_store.md) for context and data. Understanding Flow Design is key to grasping the overall architecture and how PocketFlow is used to implement the system's behavior, forming a core part of the [Agentic Coding Methodology](18_agentic_coding_methodology.md).

In the final chapter, we will summarize the [Agentic Coding Methodology](18_agentic_coding_methodology.md) itself and how this project serves as a practical example of building an AI application using this collaborative approach.

[Next Chapter: Agentic Coding Methodology](18_agentic_coding_methodology.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)