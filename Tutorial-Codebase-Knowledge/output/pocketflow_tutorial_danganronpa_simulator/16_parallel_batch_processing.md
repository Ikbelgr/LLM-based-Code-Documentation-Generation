# Chapter 16: Parallel Batch Processing

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In our [previous chapter](15_task_queue.md), we explored the **Task Queue**, a pattern used to manage sequences of messages or actions that need to be displayed to the user one by one, ensuring controlled pacing in our Streamlit application.

However, not all game phases involve sequential actions. Consider the Class Trial vote, where *all* living characters cast their vote simultaneously. Or the Night Phase discussion among the Blackened, where multiple characters are "talking" and "thinking" about their plan at the same time. Running these actions one after another, especially when they involve waiting for an external service like an LLM ([LLM Integration](07_llm_integration.md)), would be incredibly slow and inefficient.

We need a mechanism to orchestrate the execution of the *same* task (like an AI Agent's decision-making process) for *multiple characters* at the same time. This is where the concept of **Parallel Batch Processing** becomes essential.

## What is Parallel Batch Processing?

Parallel Batch Processing is a design pattern where you take a list of items (a "batch") and apply the same processing logic to each item *concurrently*. Instead of processing item 1, then item 2, then item 3, you process item 1 *at the same time as* item 2, item 3, and so on, limited only by your system's capacity.

Think of it like processing a batch of photos: instead of opening, editing, and saving photo A, then photo B, etc., you might open all photos, apply the same filter to all of them concurrently, and then save them all.

In the context of PocketFlow, this pattern is specifically implemented by the **`AsyncParallelBatchFlow`** abstraction. It's a type of [Workflow (Flow)](08_workflows__flows_.md) designed to run a single [Node](09_nodes.md) (its `start` node) multiple times in parallel, once for each item in a batch.

## The Need: Concurrent Character Actions

In our Danganronpa simulator, several key game phases require multiple characters to act concurrently:

1.  **Night Phase - Blackened Discussion:** All living Blackened players need to "think" and "talk" about their plan simultaneously.
2.  **Night Phase - Blackened Vote:** All living Blackened players cast their vote for a victim at the same time.
3.  **Night Phase - Truth-Seeker/Guardian Actions:** While only one character might have these roles, the *pattern* for resolving these actions fits within a parallel batch flow if you imagine a game with multiple such roles acting concurrently.
4.  **Class Trial - Voting:** All living players cast their vote for the culprit simultaneously.

Each of these actions involves an AI Agent ([AI Agents / Characters](06_ai_agents___characters.md)) making a decision, which, as we know, is handled by the `DecisionNode` ([Nodes](09_nodes.md)) and involves an asynchronous call to the LLM ([LLM Integration](07_llm_integration.md)). Running these `DecisionNode`s one after another for 10+ characters during a trial vote would introduce significant delays as the application waits for each LLM response sequentially. By running them in parallel, we can execute all the LLM calls concurrently, drastically reducing the total time for the phase.

## Solving the Use Case with `AsyncParallelBatchFlow`

PocketFlow's `AsyncParallelBatchFlow` is perfectly suited for this. It allows us to define a flow that takes a list of characters and runs the `DecisionNode` for each of them simultaneously.

Let's look at the `ParallelCharacterDecisionFlow` class and the `create_parallel_decision_flow` function from `flow.py` that implement this:

```python
# Simplified snippet from flow.py

from pocketflow import AsyncParallelBatchFlow
from nodes import DecisionNode # Assuming DecisionNode is defined in nodes.py

class ParallelCharacterDecisionFlow(AsyncParallelBatchFlow):
    """
    An AsyncParallelBatchFlow that runs the DecisionNode concurrently for multiple characters.
    """
    async def prep_async(self, shared: dict) -> list[dict]:
        """
        Identifies which characters need to act in the current phase and returns
        a list of parameter dictionaries, one for each character.
        Expects 'acting_characters' list in the shared state.
        """
        # Retrieve the list of character names from the shared state
        acting_characters = shared.get("acting_characters")
        if not acting_characters:
            # This should ideally not happen if app.py sets the list correctly
            print("Warning: 'acting_characters' not found or empty in shared state for ParallelCharacterDecisionFlow prep.")
            return [] # Return empty list, the flow will do nothing

        # Create the list of parameter dictionaries for the batch.
        # Each dictionary contains the specific parameters needed by the DecisionNode
        # for one execution (in this case, just the character's name).
        params_list = [{"character_name": name} for name in acting_characters]
        print(f"Parallel flow prepared for characters: {acting_characters}") # Debug print
        return params_list # This list of dicts is the batch

    # Note: AsyncParallelBatchFlow delegates the execution (exec_async)
    # and post-processing (post_async) for each item in the batch
    # to its configured start node (the DecisionNode).
    # So, we don't typically define exec_async or post_async methods here
    # unless the *flow itself* needs to do something before or after the batch.

def create_parallel_decision_flow() -> AsyncParallelBatchFlow:
    """
    Creates and returns the parallel decision flow.
    This flow is configured to run the DecisionNode for each character
    provided in the batch parameters generated by ParallelCharacterDecisionFlow.prep_async.
    """
    # 1. Instantiate the node that will be run in parallel for each batch item.
    # We want to run the DecisionNode for each character.
    # Configure retries and wait time for the individual node runs within the batch.
    decision_node = DecisionNode(max_retries=3, wait=1)

    # 2. Create the parallel batch flow, specifying the DecisionNode as its start node.
    # The ParallelCharacterDecisionFlow class provides the batch definition logic (prep_async).
    parallel_flow = ParallelCharacterDecisionFlow(start=decision_node)
    return parallel_flow
```
*Explanation:*
1.  We define `ParallelCharacterDecisionFlow` inheriting from `AsyncParallelBatchFlow`.
2.  The crucial method is `prep_async`. When the `AsyncParallelBatchFlow` starts, it calls *this* method to get the list of items (the "batch") it needs to process. Our `prep_async` retrieves a list of character names (`acting_characters`) from the `shared` state ([Shared Store](10_shared_store.md)), which the calling logic in `app.py` will have placed there. It then transforms this list of names into a list of parameter dictionaries, where each dictionary is designed to be the `params` input for a single `DecisionNode` execution (e.g., `[{"character_name": "Shuichi"}, {"character_name": "Kaede"}]`). This list of dictionaries is returned as the batch.
3.  The `create_parallel_decision_flow` function is a simple factory. It creates an instance of the `DecisionNode` (configured with retries/wait) and sets it as the `start` node for a new `ParallelCharacterDecisionFlow`.

When this `parallel_flow` is executed (using `await parallel_flow.run_async(shared_state)`), the `AsyncParallelBatchFlow` takes the list of parameter dictionaries returned by its `prep_async` and runs the `DecisionNode` concurrently for *each* dictionary in that list. Each concurrent `DecisionNode` execution receives its specific `{"character_name": ...}` as its `params`.

## Triggering Parallel Flows from the State Machine

The [State Machine](04_state_machine.md) logic within `app.py` is responsible for determining *when* a parallel phase occurs and *which* characters should participate. Before running a parallel flow, the `app.py` script queries the [In-Memory SQLite Database](11_in_memory_sqlite_database.md) to identify the relevant characters and temporarily stores this list in `st.session_state.acting_characters`.

```python
# Simplified snippet from app.py -> CLASS_TRIAL_VOTE state block

# Assume db_conn is available via st.session_state
cursor = st.session_state.db_conn.cursor()

# 1. Identify the characters who need to act in parallel for this phase
# For the Class Trial Vote, it's all living players.
cursor.execute("SELECT name FROM roles WHERE is_alive = 1 ORDER BY id")
living_voters = [row[0] for row in cursor.fetchall()]

if living_voters:
    # 2. Store the list of actors in the shared state.
    # The ParallelCharacterDecisionFlow.prep_async will read this list.
    st.session_state["acting_characters"] = living_voters
    print(f"Triggering parallel vote flow for: {living_voters}") # Debug print

    # 3. Create the parallel flow using the factory function.
    parallel_trial_vote_flow = create_parallel_decision_flow()

    # 4. Run the async flow using asyncio.run().
    # This executes the flow, which runs DecisionNode for each actor concurrently.
    import asyncio
    asyncio.run(parallel_trial_vote_flow.run_async(st.session_state))
    print("Parallel vote flow completed.") # Debug print

    # 5. Clean up the temporary list from shared state after the flow finishes.
    st.session_state.pop("acting_characters", None)

# 6. After the parallel flow completes (all votes are logged to the DB by the nodes),
#    the app proceeds to the next state (e.g., EXECUTION_REVEAL).
st.session_state.current_state = "EXECUTION_REVEAL"
st.rerun() # Force Streamlit rerun to process the new state
```
*Explanation:* This code snippet from the `CLASS_TRIAL_VOTE` state in `app.py` demonstrates the pattern:
1.  Query the database to get the list of characters participating (living players for the vote).
2.  Store this list in `st.session_state["acting_characters"]`. This is the input for the `ParallelCharacterDecisionFlow.prep_async`.
3.  Create the `AsyncParallelBatchFlow` instance.
4.  Use `asyncio.run()` to execute the flow's `run_async` method, passing the `st.session_state` as the `shared` state. `asyncio.run()` is needed because Streamlit itself is not an async framework, but PocketFlow's `AsyncFlow`s require an async event loop.
5.  After `asyncio.run()` returns (meaning the parallel flow, including all concurrent node executions, is complete), clean up the temporary list in `st.session_state`.
6.  Finally, update `st.session_state.current_state` and call `st.rerun()` to transition to the next game phase, where the results of the parallel actions (the votes logged in the database) will be processed by the [Game Simulation Engine](05_game_simulation_engine.md).

This pattern is repeated for other parallel phases like the Blackened discussion/vote, simply by changing the database query to get the list of relevant actors.

## Internal Implementation (Conceptual)

Under the hood, PocketFlow's `AsyncParallelBatchFlow` leverages Python's `asyncio` library, specifically `asyncio.gather()`.

Here's a conceptual walkthrough of what happens when `parallel_flow.run_async(shared)` is called:

1.  The `AsyncParallelBatchFlow` calls its own `prep_async(shared)` method.
2.  `ParallelCharacterDecisionFlow.prep_async` reads the `acting_characters` list from `shared` and returns the list of `params_list` (e.g., `[{"character_name": "Shuichi"}, {"character_name": "Kaede"}, ...]`).
3.  The `AsyncParallelBatchFlow` then iterates through this `params_list`. For each item in the list:
    *   It creates a separate instance of its `start` node (`DecisionNode`).
    *   It conceptually prepares a task to run this node instance's `prep_async`, `exec_async`, and `post_async` methods, passing the specific parameters for that batch item and the `shared` state.
4.  It uses `asyncio.gather()` to schedule and await all these node tasks concurrently.
5.  Because the `DecisionNode.exec_async` involves an `await call_llm_async(...)` call, `asyncio.gather()` allows the system to switch to running other node tasks while one node is waiting for the LLM response.
6.  Once *all* the concurrent node tasks complete, `asyncio.gather()` finishes, and the `AsyncParallelBatchFlow.run_async` method returns.

```mermaid
sequenceDiagram
    participant AppLogic as App Logic (app.py)
    participant SharedState as st.session_state
    participant ParallelFlow as AsyncParallelBatchFlow
    participant FlowPrep as ParallelCharacterDecisionFlow.prep_async
    participant Node1 as DecisionNode (Char 1)
    participant Node2 as DecisionNode (Char 2)
    participant NodeN as DecisionNode (Char N)
    participant LLM as call_llm_async Utility

    AppLogic->>SharedState: Set 'acting_characters' = [C1, C2, ..., CN]
    AppLogic->>ParallelFlow: Call run_async(shared)
    ParallelFlow->>FlowPrep: Call prep_async(shared)
    FlowPrep->>SharedState: Read 'acting_characters'
    SharedState-->>FlowPrep: [C1, C2, ..., CN]
    FlowPrep-->>ParallelFlow: Return batch params: [{"name":C1}, ..., {"name":CN}]
    ParallelFlow->>ParallelFlow: Start concurrent tasks (using asyncio.gather)
    activate ParallelFlow
    ParallelFlow->>Node1: Run DecisionNode(params={"name":C1}, shared=shared)
    ParallelFlow->>Node2: Run DecisionNode(params={"name":C2}, shared=shared)
    ParallelFlow->>NodeN: Run DecisionNode(params={"name":CN}, shared=shared)

    Node1->>Node1: prep_async()
    Node1->>Node1: exec_async()
    Node1->>LLM: call_llm_async()
    LLM-->>Node1: Return result (await)
    Node1->>Node1: post_async()
    Node1-->>ParallelFlow: Task Complete

    Node2->>Node2: prep_async()
    Node2->>Node2: exec_async()
    Node2->>LLM: call_llm_async()
    LLM-->>Node2: Return result (await)
    Node2->>Node2: post_async()
    Node2-->>ParallelFlow: Task Complete

    NodeN->>NodeN: prep_async()
    NodeN->>NodeN: exec_async()
    NodeN->>LLM: call_llm_async()
    LLM-->>NodeN: Return result (await)
    NodeN->>NodeN: post_async()
    NodeN-->>ParallelFlow: Task Complete

    deactivate ParallelFlow
    ParallelFlow-->>AppLogic: run_async Complete (all tasks done)
    AppLogic->>SharedState: Remove 'acting_characters'
    AppLogic->>AppLogic: Update state / Call st.rerun()
```
*Explanation:* The diagram shows the `AppLogic` setting up the `SharedState` and triggering the `ParallelFlow`. The `FlowPrep` method reads the batch list from `SharedState`. The `ParallelFlow` then initiates multiple concurrent executions of the `DecisionNode`, one for each item in the batch. Each `DecisionNode` execution proceeds through its `prep`, `exec` (calling the asynchronous `LLM` utility), and `post` steps. The `ParallelFlow` waits for *all* these concurrent tasks to finish before reporting completion back to the `AppLogic`. This parallel execution of the LLM calls is where the performance gain comes from.

## Connection to Other Concepts

*   **[Nodes](09_nodes.md):** The `DecisionNode` is the specific Node run in parallel batches. Its asynchronous nature (`exec_async` with `await`) is key to making parallel processing effective.
*   **[Workflows (Flows)](08_workflows__flows_.md):** `AsyncParallelBatchFlow` is a specialized type of Flow designed for this pattern.
*   **[Shared Store](10_shared_store.md):** `st.session_state` is used by the `Flow.prep_async` to receive the list of items to process in the batch (`acting_characters`) and by the Nodes to access the database connection and other game state.
*   **[LLM Integration](07_llm_integration.md):** The asynchronous LLM calls within the Nodes are the primary reason why parallelizing Node execution provides a performance benefit.
*   **[State Machine](04_state_machine.md):** The state machine logic in `app.py` determines which characters should act in a given phase and triggers the appropriate parallel flow.
*   **[Task Queue](15_task_queue.md):** Parallel Batch Processing is a contrasting pattern to the sequential processing managed by the Task Queue.

Parallel Batch Processing is a powerful pattern for handling game phases where multiple AI agents need to act concurrently, significantly improving performance by leveraging asynchronous operations and PocketFlow's orchestration capabilities.

## Conclusion

Parallel Batch Processing, implemented using PocketFlow's `AsyncParallelBatchFlow` and orchestrating multiple concurrent executions of the `DecisionNode`, is crucial for efficiently simulating game phases where many characters act simultaneously, such as voting or parallel discussions. By defining the batch of actors in the [Shared Store](10_shared_store.md) and triggering the flow from the [State Machine](04_state_machine.md), the simulator leverages asynchronous [LLM Integration](07_llm_integration.md) within the [Nodes](09_nodes.md) to process these actions much faster than sequential execution would allow.

In the next chapter, we will take a step back and look at the overall [Flow Design](17_flow_design.md) in the project, summarizing how different types of flows are used to orchestrate the various parts of the simulation logic.

[Next Chapter: Flow Design](17_flow_design.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)