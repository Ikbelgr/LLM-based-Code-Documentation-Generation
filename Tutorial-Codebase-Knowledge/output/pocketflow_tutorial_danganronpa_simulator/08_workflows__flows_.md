# Chapter 8: Workflows (Flows)

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In the [previous chapter](07_llm_integration.md), we explored how we integrate Large Language Models (LLMs) to power our **AI Agents / Characters** ([Chapter 6: AI Agents / Characters](06_ai_agents___characters.md)) and enable them to generate dynamic statements and decisions. We saw that the core logic for an individual agent's turn resides within a **Node** ([Chapter 9: Nodes](09_nodes.md)), specifically the `DecisionNode`.

But a Danganronpa simulation involves more than just one character acting in isolation. Characters need to take turns speaking, multiple characters might need to vote simultaneously, or a sequence of distinct actions might need to occur to complete a game phase. How do we manage the order and execution of these individual tasks (Nodes)?

This is where **Workflows**, or **Flows** as they are called in PocketFlow, become essential.

## What are Workflows (Flows)?

Flows are the orchestration layer in PocketFlow. They define the sequence or parallel execution of tasks, which are implemented as [Nodes](09_nodes.md). Think of a Flow as a blueprint or a conductor: it knows which Nodes need to run, in what order (or if they can run at the same time), and how to pass information between them (though in our project, the [Shared Store](10_shared_store.md) is the primary way nodes share data).

In our Danganronpa simulator, Flows are used to manage the execution of our AI Agents (the `DecisionNode`s) during different game phases. They ensure that when a phase requires one character to speak, their `DecisionNode` runs. When a phase requires multiple characters to vote, their `DecisionNode`s run concurrently.

PocketFlow provides different types of Flows for different orchestration needs. We primarily use two in this project:

1.  **AsyncFlow:** This is a basic sequential flow. It runs its `start` Node and then potentially runs subsequent Nodes based on the output of the previous one. It's useful for simple, step-by-step processes.
2.  **AsyncParallelBatchFlow:** This is designed for efficiency when you need to run the *same* Node multiple times concurrently, each time with different parameters. It's perfect for batch operations like having all living characters vote at the same time or having all Blackened characters discuss their plan simultaneously.

## The Need for Flows in the Simulator

Managing complex game phases programmatically without a flow abstraction can lead to tangled code. For example, running the Class Trial vote involves:
1.  Identifying all living characters.
2.  For each character, triggering their decision-making process (the `DecisionNode`).
3.  Waiting for all characters to finish.
4.  Collecting all their votes.

Doing this manually with loops and `asyncio.gather` requires careful handling of asynchronous operations and parameter passing. Flows provide a cleaner, more structured way to define and execute these multi-step or multi-actor processes.

They allow us to separate the *definition* of a sequence or parallel batch of tasks from the *execution* of that sequence/batch.

## How Flows Orchestrate AI Agent Execution (The Use Case)

The central use case for Flows in our simulator is running the `DecisionNode` for one or more characters during a game phase.

Let's look at the two main ways this happens:

### 1. Sequential Execution (Conceptual Example)

While the current implementation in `app.py` handles sequential dialogue turns by iterating through a list of actors and running the `DecisionNode` one by one *within* the main loop, PocketFlow's `AsyncFlow` *could* be used for this.

A simple `AsyncFlow` to run a single character's turn might look like this:

```python
# Simplified snippet from flow.py
from pocketflow import AsyncFlow
from nodes import DecisionNode

def create_character_decision_flow() -> AsyncFlow:
    """Creates an AsyncFlow to run a single character's DecisionNode."""
    # This flow simply runs the DecisionNode once
    decision_node = DecisionNode(max_retries=3, wait=1)
    return AsyncFlow(start=decision_node)

# Example Conceptual Usage (Not directly in app.py's current loop):
# async def run_single_character_turn(shared_state, character_name):
#     flow = create_character_decision_flow()
#     # Set the character_name parameter for the flow's start node (DecisionNode)
#     flow.set_params({"character_name": character_name})
#     await flow.run_async(shared_state) # Run the single node
# # In app.py loop, you might call this for each character in sequence
# # asyncio.run(run_single_character_turn(st.session_state, "Shuichi Saihara"))
# # asyncio.run(run_single_character_turn(st.session_state, "Kaede Akamatsu"))
# # ... etc.
```
*Explanation:* This `create_character_decision_flow` function creates an `AsyncFlow` whose starting point is a single `DecisionNode`. To run this flow for a specific character, you would set the `character_name` parameter on the flow before calling its `run_async` method. The flow would then execute the `DecisionNode` with that parameter. While the simulator currently handles sequential turns differently, this shows the basic structure of a simple `AsyncFlow`.

### 2. Parallel Batch Execution (The Main Use Case)

Phases like the Blackened discussion/vote or the Class Trial vote involve *all* relevant characters acting *at the same time*. Running their `DecisionNode`s sequentially would be slow due to waiting for multiple LLM calls. This is where `AsyncParallelBatchFlow` is crucial.

The `create_parallel_decision_flow` function in `flow.py` defines an `AsyncParallelBatchFlow` specifically for this purpose:

```python
# Simplified snippet from flow.py
from pocketflow import AsyncParallelBatchFlow
from nodes import DecisionNode # Assuming DecisionNode is defined elsewhere

class ParallelCharacterDecisionFlow(AsyncParallelBatchFlow):
    """
    An AsyncParallelBatchFlow that runs the DecisionNode concurrently for multiple characters.
    """
    async def prep_async(self, shared: dict) -> list[dict]:
        """
        Determines which characters need to act in the current phase and returns
        a list of parameter dictionaries, one for each character.
        Expects 'acting_characters' list in the shared state.
        """
        # The list of actors for this parallel phase is stored in shared state by app.py
        acting_characters = shared.get("acting_characters")
        if not acting_characters:
            print("Warning: 'acting_characters' not found or empty in shared state for ParallelCharacterDecisionFlow prep.")
            return [] # Return empty list if no one is acting

        # Create a list of parameter dictionaries for the batch flow
        # Each dictionary contains the 'character_name' parameter needed by the DecisionNode
        params_list = [{"character_name": name} for name in acting_characters]
        # print(f"Parallel flow prepared for characters: {acting_characters}") # Debug print
        return params_list # This list defines the batch items

    # AsyncParallelBatchFlow delegates exec_async and post_async to its start node
    # for each item in the batch, so we don't define them here.

def create_parallel_decision_flow() -> AsyncParallelBatchFlow:
    """
    Creates and returns the parallel decision flow.
    This flow is configured to run the DecisionNode for each character
    provided in the batch parameters generated by ParallelCharacterDecisionFlow.prep_async.
    """
    # Instantiate the node that will be run in parallel for each character
    decision_node = DecisionNode(max_retries=3, wait=1)

    # Create the parallel batch flow, starting with the decision node
    # The ParallelCharacterDecisionFlow class provides the batch definition logic (prep_async)
    parallel_flow = ParallelCharacterDecisionFlow(start=decision_node)
    return parallel_flow
```
*Explanation:*
1.  We define a custom class `ParallelCharacterDecisionFlow` that inherits from `AsyncParallelBatchFlow`.
2.  The key method here is `prep_async`. When the `AsyncParallelBatchFlow` starts, it calls this method. `prep_async` is responsible for identifying the *items* that should be processed in parallel. In our case, it retrieves the list of character names who need to act in parallel (`acting_characters`) from the `shared` state ([Chapter 10: Shared Store](10_shared_store.md)), which is just `st.session_state`. It then creates a list of dictionaries, where each dictionary contains the parameters (`{"character_name": name}`) needed to run the `DecisionNode` for one character. This list of dictionaries is the "batch".
3.  The `create_parallel_decision_flow` function simply instantiates a `DecisionNode` and uses it as the `start` node for an instance of our `ParallelCharacterDecisionFlow`.

When this `parallel_flow` is run (`await parallel_flow.run_async(shared_state)`), the `AsyncParallelBatchFlow` mechanism does the following:
*   Calls `parallel_flow.prep_async(shared_state)` to get the list of batch parameters (e.g., `[{"character_name": "Kaede"}, {"character_name": "Kokichi"}, ...]`).
*   For *each* dictionary in this list, it runs the `start` node (`DecisionNode`) concurrently, passing that specific dictionary as the node's `params`.
*   It waits for *all* the concurrent `DecisionNode` executions to complete.

This allows multiple `DecisionNode`s to make their LLM calls ([Chapter 7: LLM Integration](07_llm_integration.md)) in parallel, drastically speeding up phases like voting or discussion.

## Triggering Flows from the State Machine

The [State Machine](04_state_machine.md), implemented in `app.py`, is responsible for triggering these Flows at the appropriate times. When the game state machine enters a phase requiring parallel agent actions (like `NIGHT_PHASE_BLACKENED_VOTE` or `CLASS_TRIAL_VOTE`), the `app.py` logic identifies the relevant characters and then executes the parallel flow.

Here's a simplified example from `app.py`:

```python
# Simplified snippet from app.py -> CLASS_TRIAL_VOTE state

# Assume db_conn is available via st.session_state
cursor = st.session_state.db_conn.cursor()

# 1. Identify which characters need to act in this phase (e.g., all living players for trial vote)
cursor.execute("SELECT name FROM roles WHERE is_alive = 1 ORDER BY id")
living_voters = [row[0] for row in cursor.fetchall()]

if living_voters:
    # 2. Put the list of actors into shared state for the Parallel Flow's prep_async to find
    st.session_state["acting_characters"] = living_voters
    print(f"Triggering parallel vote flow for: {living_voters}") # Debug print

    # 3. Create and run the parallel flow
    parallel_trial_vote_flow = create_parallel_decision_flow()
    # Use asyncio.run() to execute the top-level async flow within the Streamlit rerun
    import asyncio
    asyncio.run(parallel_trial_vote_flow.run_async(st.session_state))

    # 4. Clean up the temporary list from shared state after the flow finishes
    st.session_state.pop("acting_characters", None)

# 5. After the flow completes (all votes logged to DB by the nodes),
#    the app proceeds to the next state (e.g., EXECUTION_REVEAL)
st.session_state.current_state = "EXECUTION_REVEAL"
st.rerun() # Force Streamlit rerun to process the new state
```
*Explanation:* The `app.py` script queries the database to find the list of characters who need to vote. It temporarily stores this list in `st.session_state["acting_characters"]`. It then creates the `parallel_trial_vote_flow` and calls `asyncio.run(parallel_trial_vote_flow.run_async(st.session_state))`. This executes the flow, which in turn runs the `DecisionNode` for each character in the `acting_characters` list concurrently. Once `asyncio.run` returns (meaning the entire parallel flow is complete), `app.py` removes the temporary list and transitions the state machine to the next phase (`EXECUTION_REVEAL`) by updating `st.session_state.current_state` and calling `st.rerun()`.

## Internal Implementation (AsyncParallelBatchFlow)

Let's visualize the core mechanism of the `AsyncParallelBatchFlow`:

```mermaid
sequenceDiagram
    participant GameState as Game State Machine (app.py)
    participant ParallelFlow as AsyncParallelBatchFlow
    participant SharedState as st.session_state
    participant DecisionNode_1 as DecisionNode (Char 1)
    participant DecisionNode_2 as DecisionNode (Char 2)
    participant DecisionNode_N as DecisionNode (Char N)

    GameState->>SharedState: Set 'acting_characters' = [Char1, Char2, ..., CharN]
    GameState->>ParallelFlow: Call run_async(shared_state)
    ParallelFlow->>ParallelFlow: Call prep_async(shared_state)
    ParallelFlow->>SharedState: Read 'acting_characters'
    SharedState-->>ParallelFlow: [Char1, Char2, ..., CharN]
    ParallelFlow->>ParallelFlow: Generate batch params: [{"name":C1}, {"name":C2}, ..., {"name":CN}]
    ParallelFlow-->>ParallelFlow: Return batch params list
    ParallelFlow->>ParallelFlow: Start concurrent execution for batch
    activate ParallelFlow
    ParallelFlow->>DecisionNode_1: Run DecisionNode(params={"name":C1}, shared=shared_state)
    ParallelFlow->>DecisionNode_2: Run DecisionNode(params={"name":C2}, shared=shared_state)
    ParallelFlow->>DecisionNode_N: Run DecisionNode(params={"name":CN}, shared=shared_state)
    DecisionNode_1-->>ParallelFlow: Node 1 Complete
    DecisionNode_2-->>ParallelFlow: Node 2 Complete
    DecisionNode_N-->>ParallelFlow: Node N Complete
    deactivate ParallelFlow
    ParallelFlow-->>GameState: run_async Complete (all nodes finished)
    GameState->>SharedState: Remove 'acting_characters'
    GameState->>GameState: Update state / Call st.rerun()
```
*Explanation:* The diagram shows the `GameState` preparing the `shared_state` with the list of characters. It then triggers the `ParallelFlow`'s `run_async`. The flow's `prep_async` reads the batch list from `shared_state`. The flow then takes the `start` node (`DecisionNode`) and runs it concurrently for *each* item in the batch list. Once all individual node executions complete, the `ParallelFlow` finishes, returning control back to the `GameState` logic in `app.py`.

The core implementation of `AsyncParallelBatchFlow` in PocketFlow handles the `asyncio.gather` or similar mechanism under the hood to run the specified `start` node with each set of parameters returned by `prep_async`.

## Connecting Flows to the Simulator Architecture

Flows are a vital piece of the puzzle, connecting several core components:

*   They orchestrate [Nodes](09_nodes.md), particularly the `DecisionNode` which embodies the [AI Agents / Characters](06_ai_agents___characters.md).
*   They are triggered by the [State Machine](04_state_machine.md) logic within the [Game Simulation Engine](05_game_simulation_engine.md) (specifically, in `app.py`).
*   Nodes running within Flows access the global game state stored in the [Shared Store](10_shared_store.md) (`st.session_state`), which includes the [In-Memory SQLite Database](11_in_memory_sqlite_database.md) connection.
*   Flows enable [Parallel Batch Processing](16_parallel_batch_processing.md) by running multiple nodes concurrently, leveraging the asynchronous nature of tasks like [LLM Integration](07_llm_integration.md).

They provide the structure that allows the `app.py` state machine to say "now, have *these* characters act" without needing to manually manage the complexities of concurrent asynchronous execution.

## Conclusion

Workflows (Flows) in PocketFlow are the orchestration layer that manages the execution of individual tasks ([Nodes](09_nodes.md)). In our Danganronpa simulator, the `AsyncParallelBatchFlow` is particularly important, enabling the efficient, concurrent execution of our AI Agents' (`DecisionNode`) actions during phases like voting and parallel discussions. By defining how nodes should run (sequentially with `AsyncFlow`, or in parallel batches with `AsyncParallelBatchFlow`), Flows allow the [State Machine](04_state_machine.md) to trigger complex game logic with clear, structured calls, leveraging the power of asynchronous operations and [Parallel Batch Processing](16_parallel_batch_processing.md).

Now that we understand how Flows orchestrate tasks, let's dive deeper into the individual tasks themselves – the [Nodes](09_nodes.md) – in the next chapter.

[Next Chapter: Nodes](09_nodes.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)