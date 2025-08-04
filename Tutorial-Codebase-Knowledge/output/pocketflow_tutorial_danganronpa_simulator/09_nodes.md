# Chapter 9: Nodes

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In the [previous chapter](08_workflows__flows_.md), we explored how **Workflows (Flows)** act as the orchestrators, defining the sequence or parallel execution of tasks within the PocketFlow framework. Flows tell the system *how* to run a series of steps.

But what *are* those individual steps? What are the fundamental units of work that Flows manage?

This is where the concept of **Nodes** comes in.

## What are Nodes?

In PocketFlow, a **Node** is the smallest, self-contained unit of processing. Each node is designed to perform a specific task within a larger workflow. Think of Nodes as the individual steps in a recipe or the basic building blocks in a construction project. They take some input, perform an action, and produce some output.

Nodes are the core abstraction that encapsulates a piece of logic. They are designed with a clear lifecycle to manage data flow and execution:

1.  **Prep:** Prepare inputs by reading data from a shared state or processing parameters.
2.  **Exec:** Execute the core logic of the node (e.g., call an LLM, process data). This step should ideally be self-contained and not directly interact with the shared state.
3.  **Post:** Post-process the results from `exec`, write data back to the shared state, and determine the next step (Action) in the workflow.

This three-step structure helps keep node logic organized and promotes separation of concerns.

## The Need for Nodes in the Simulator

Our Danganronpa simulator needs to perform many distinct tasks:
*   A character needs to "think" and generate a statement.
*   A character needs to decide who to vote for.
*   Game logic needs to resolve night actions based on character decisions.
*   Game logic needs to tally votes after a trial.

Each of these is a specific, well-defined task. Instead of implementing all this logic in one giant function or class, we break it down into smaller, manageable units – Nodes.

Using Nodes provides several benefits:
*   **Modularity:** Each node focuses on a single task, making the code easier to understand, test, and maintain.
*   **Reusability:** Nodes can be reused in different workflows or parts of the application.
*   **Orchestration:** By defining logic within nodes, we enable Flows ([Chapter 8: Workflows (Flows)](08_workflows__flows_.md)) to easily sequence or parallelize their execution.
*   **Fault Tolerance:** PocketFlow's Node abstraction includes built-in support for retries and error handling ([see PocketFlow docs](docs/core_abstraction/node.md)), which is useful for tasks like calling external APIs (like LLMs).

## The Central Use Case: The `DecisionNode`

In our Danganronpa simulator, the most prominent example of a Node is the **`DecisionNode`**. This node (found in `nodes.py`) embodies the core logic of an AI Agent ([Chapter 6: AI Agents / Characters](06_ai_agents___characters.md)) taking a turn. Its purpose is to:

1.  Gather all relevant game context for a specific character (their role, game history, current phase, etc.).
2.  Use this context to ask an LLM ([Chapter 7: LLM Integration](07_llm_integration.md)) for the character's internal "thinking" and their external "action" (either a statement or a vote/decision).
3.  Log the LLM's response (the thinking and the action) into the game's history database ([Chapter 11: In-Memory SQLite Database](11_in_memory_sqlite_database.md)).

The `DecisionNode` is an **`AsyncNode`** because its core task (`exec_async`) involves making an asynchronous call to the LLM API.

Let's walk through the lifecycle of the `DecisionNode`.

## Node Lifecycle: Prep, Exec, Post

A Node's execution follows three main steps: `prep`, `exec`, and `post`. For `AsyncNode`s like `DecisionNode`, these methods are asynchronous (`prep_async`, `exec_async`, `post_async`).

```mermaid
sequenceDiagram
    participant PocketFlow as PocketFlow Framework
    participant Node as A Node (e.g., DecisionNode)
    participant SharedState as Shared Store (st.session_state)
    participant Utility as Utility Function (e.g., call_llm_async)

    PocketFlow->>Node: Run Node (via Flow)
    Node->>Node: Call prep_async(shared)
    Node->>SharedState: Read data/context
    SharedState-->>Node: Relevant data
    Node-->>Node: Return prep_res
    Node->>Node: Call exec_async(prep_res)
    Node->>Utility: Call Utility (e.g., LLM API)
    Utility-->>Node: Return exec_res (await)
    Node-->>Node: Return exec_res
    Node->>Node: Call post_async(shared, prep_res, exec_res)
    Node->>SharedState: Write/Update data
    SharedState-->>Node: Confirmation
    Node-->>Node: Return Action (string)
    Node-->>PocketFlow: Node Complete, Pass Action
```
*Explanation:* The PocketFlow framework (usually via a Flow) initiates a Node. The Node first prepares (`prep_async`) by reading from the Shared Store. Then it executes its main logic (`exec_async`), often using a Utility Function, and gets a result. Finally, it post-processes (`post_async`) by writing results back to the Shared Store and signals the next step (if any) with an Action string.

Let's see how the `DecisionNode` uses these steps.

### 1. `prep_async`: Gathering Context

The `prep_async` method of the `DecisionNode` is responsible for collecting all the information the character needs to make a decision. This information is primarily stored in the [Shared Store](10_shared_store.md), which in our Streamlit application is `st.session_state`. The `st.session_state` holds the database connection (`db_conn`), the current game state (`current_day`, `current_state`), character profiles, and other relevant data.

```python
# Simplified snippet from nodes.py -> DecisionNode.prep_async

async def prep_async(self, shared):
    # Get essential info from shared state
    character_name = self.params.get('character_name') # Node parameters (set by Flow)
    current_day = shared.get("current_day", 0)
    current_phase = shared.get("current_state", "UNKNOWN_STATE")
    db_conn = shared.get("db_conn") # Get DB connection from shared state

    # Query character's role from the database
    cursor = db_conn.cursor()
    cursor.execute("SELECT role FROM roles WHERE name = ? AND is_alive = 1", (character_name,))
    role_result = cursor.fetchone()
    my_role = role_result[0] if role_result else "Unknown"

    # Query living players from the database
    cursor.execute("SELECT id, name, role FROM roles WHERE is_alive = 1 ORDER BY id")
    living_players_tuples = cursor.fetchall()

    # Query relevant history from the actions table
    # This involves complex filtering based on character's role and phase...
    cursor.execute(
        """SELECT day, phase, actor_name, action_type, content, target_name, emotion
           FROM actions
           ORDER BY id ASC"""
    )
    all_actions = cursor.fetchall()
    # ... logic to filter and format all_actions for the character's perspective ...
    formatted_history = ["...filtered history entries..."] # Simplified

    history_log_str = "\n".join(formatted_history)

    # Determine valid targets for voting phases based on game rules and role...
    valid_target_names = [...] # Simplified
    indexed_target_list_str = "..." # Simplified formatting for prompt

    # Collect other context from shared state (profiles, hints, etc.)
    character_profile = shared.get("character_profiles", {}).get(character_name, {})
    game_introduction_text = shared.get("game_introduction_text", "")
    hint_text = shared.get("hint_text", "")

    # Return all collected context as a dictionary (prep_res)
    return {
        "character_name": character_name,
        "character_profile": character_profile,
        "my_role": my_role,
        "current_day": current_day,
        "current_phase": current_phase,
        "living_players_tuples": living_players_tuples,
        "valid_target_names": valid_target_names,
        "indexed_target_list_str": indexed_target_list_str,
        "recent_history": history_log_str,
        "game_introduction": game_introduction_text,
        "hint_text": hint_text,
        # ... include other context like blackened teammates if applicable ...
    }
```
*Explanation:* The `prep_async` method accesses the `shared` dictionary (which is `st.session_state`). It retrieves the database connection (`db_conn`) and uses it to query information like the character's role, the list of living players, and the game history. It also gets static data like character profiles and hints from `shared`. All this collected information is bundled into a dictionary and returned. This dictionary becomes the `prep_res` input for the `exec_async` step.

### 2. `exec_async`: Calling the LLM

The `exec_async` method receives the context dictionary (`prep_res`) prepared by `prep_async`. Its primary job is to construct a detailed prompt for the LLM ([Chapter 7: LLM Integration](07_llm_integration.md)) and call the asynchronous LLM utility function (`call_llm_async`).

```python
# Simplified snippet from nodes.py -> DecisionNode.exec_async

async def exec_async(self, context):
    character_name = context["character_name"]
    personality = context["character_profile"].get("personality", "")
    my_role = context["my_role"]
    current_phase = context["current_phase"]
    recent_history = context["recent_history"]
    indexed_target_list_str = context["indexed_target_list_str"]
    game_introduction = context["game_introduction"]
    hint_text = context["hint_text"]

    # --- Construct the Prompt ---
    # This involves combining personality, role, game state, history, etc.
    prompt_parts = [
        f"You are acting as {character_name}.",
        f"Your personality: {personality}",
        f"Your role in this Killing Game is: {my_role}",
        f"Game Introduction:\n{game_introduction}",
        f"Game Strategy Hints (Consider these):\n{hint_text}",
        f"Current Situation:\n- Day: {context['current_day']}\n- Phase: {current_phase}",
        f"Recent History:\n{recent_history}",
    ]

    # Add phase-specific instructions and required YAML output format
    yaml_output_instructions = ""
    if current_phase in ['CLASS_TRIAL_DISCUSSION', 'NIGHT_PHASE_BLACKENED_DISCUSSION', ...]:
        prompt_parts.append("Your Task: Formulate your internal thoughts and decide your statement.")
        yaml_output_instructions = "thinking: |...\ntalking: |..."
        if current_phase in ['CLASS_TRIAL_DISCUSSION', ...]:
             yaml_output_instructions += "\nemotion: <normal|...>" # Add emotion for trial
    elif current_phase in ['CLASS_TRIAL_VOTE', 'NIGHT_PHASE_BLACKENED_VOTE', ...]:
        prompt_parts.append("Your Task: Formulate your internal thoughts and choose one player to target.")
        prompt_parts.append(f"Available Targets: {indexed_target_list_str}")
        yaml_output_instructions = "thinking: |...\nvote_target_index: <Index Number>"
    # ... handle other phases ...

    # Combine all parts into the final prompt string
    prompt = "\n\n".join(prompt_parts) + f"\n\nOutput Format (Strictly follow YAML):\n```yaml\n{yaml_output_instructions}\n```"

    # --- Call the LLM Utility (Asynchronously) ---
    llm_response_raw = await call_llm_async(prompt) # Await the async call

    # --- Parse and Validate LLM Response ---
    # Expecting YAML within fences, parse it.
    # ... (logic to extract YAML, parse using yaml.safe_load, and validate required keys/types) ...
    # This validation ensures the output has 'thinking' and either 'talking' or 'vote_target_index'
    # and that vote_target_index is valid.
    parsed_and_validated_output = {"thinking": "...", "talking": "...", "vote_target_index": ..., "validated_target_name": ...} # Simplified

    return parsed_and_validated_output # Return the structured output (exec_res)
```
*Explanation:* `exec_async` dynamically builds the prompt string using the information from the `context` dictionary. It includes the character's identity, role, game history, and specific instructions based on the current game phase. It also specifies the expected output format as YAML within code fences ([Structured Output](docs/design_pattern/structure.md)). It then calls the `call_llm_async` utility function, using `await` because this is an asynchronous operation. Once the LLM responds, the code parses the YAML output and performs validation to ensure it's correctly formatted before returning the result as the `exec_res` for the `post_async` step.

### 3. `post_async`: Logging Results

The `post_async` method receives the original context (`prep_res`) and the validated LLM output (`exec_res`). Its final task is to log the results of the character's turn into the game history, which is stored in the `actions` table of the database ([Chapter 11: In-Memory SQLite Database](11_in_memory_sqlite_database.md)).

```python
# Simplified snippet from nodes.py -> DecisionNode.post_async

async def post_async(self, shared, prep_res, exec_res):
    db_conn = shared.get("db_conn") # Get DB connection from shared state
    character_name = prep_res["character_name"]
    current_day = shared.get("current_day", 0)
    current_phase = prep_res["current_phase"] # Use phase from prep_res

    # Get thinking and action results from exec_res
    thinking = exec_res.get("thinking", "No thinking process recorded.")
    # Action details depend on phase (talking or voting)

    # Use synchronous DB operations
    cursor = db_conn.cursor()

    # Log the thinking process (always logged)
    cursor.execute(
        """INSERT INTO actions (day, phase, actor_name, action_type, content, target_name, emotion)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (current_day, current_phase, character_name, 'thinking', thinking, None, None)
    )
    db_conn.commit() # Commit after logging thinking

    # Determine and log the primary action (statement or decision)
    action_type = None
    content = None
    target_name = None
    emotion_to_log = None

    # Check if it was a talking phase or voting phase based on current_phase
    is_talking_phase = current_phase in ['CLASS_TRIAL_DISCUSSION', 'NIGHT_PHASE_BLACKENED_DISCUSSION', ...]
    is_voting_phase = current_phase in ['CLASS_TRIAL_VOTE', 'NIGHT_PHASE_BLACKENED_VOTE', ...]
    requires_emotion = current_phase in ['CLASS_TRIAL_DISCUSSION', ...]

    if is_talking_phase:
        action_type = 'statement'
        content = exec_res.get("talking", "No statement recorded.")
        if requires_emotion:
             emotion_to_log = exec_res.get("emotion", "") # Emotion was validated in exec
    elif is_voting_phase:
        # validated_target_name is None if Abstain, or the target name otherwise
        action_type = {
             'NIGHT_PHASE_BLACKENED_VOTE': 'blackened_decision',
             'CLASS_TRIAL_VOTE': 'vote',
             # ... other decision types ...
        }.get(current_phase, 'unknown_decision')
        target_name = exec_res.get("validated_target_name") # Use the validated name or None

    # Log the primary action if determined
    if action_type:
        cursor.execute(
            """INSERT INTO actions (day, phase, actor_name, action_type, content, target_name, emotion)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (current_day, current_phase, character_name, action_type, content, target_name, emotion_to_log)
        )
        db_conn.commit() # Commit after logging the action

    # Return None to indicate the node is complete and the flow should proceed
    return None
```
*Explanation:* `post_async` accesses the `shared` state to get the database connection. It then takes the thinking process and the action details (statement content or target name) from the `exec_res` dictionary. It inserts rows into the `actions` table of the database, recording what the character thought and did during their turn, along with the current day and phase. Committing after the inserts ensures the data is saved. Returning `None` signals to the Flow that this node has completed successfully and the flow should proceed according to the default transition.

## Node Types

PocketFlow provides different base Node types depending on the task:

*   **`Node`**: The basic synchronous node (prep, exec, post).
*   **`AsyncNode`**: For tasks involving asynchronous operations (prep_async, exec_async, post_async). Our `DecisionNode` is an `AsyncNode` because of the LLM call.
*   **`BatchNode`**: For processing a list of items sequentially within a single node (prep returns iterable, exec processes one item, post receives a list of results).
*   **`AsyncBatchNode`**: Like `BatchNode`, but `exec_async` is used for each item.
*   **`AsyncParallelBatchNode`**: Like `AsyncBatchNode`, but runs `exec_async` for items *concurrently* (used by `AsyncParallelBatchFlow`).

While our `DecisionNode` is an `AsyncNode`, Flows like `AsyncParallelBatchFlow` ([Chapter 8: Workflows (Flows)](08_workflows__flows_.md)) utilize the concept of batches and parallel execution to run *multiple instances* of our `DecisionNode` concurrently for different characters. The `DecisionNode` itself doesn't need to be a Batch node; the *Flow* handles the batching and parallelization of running the individual `DecisionNode` instances.

## Node Communication: The Shared Store

As seen in the code snippets, Nodes communicate primarily through the **Shared Store** ([Chapter 10: Shared Store](10_shared_store.md)).

*   `prep_async` reads necessary data *from* the shared store.
*   `post_async` writes results *to* the shared store.

This shared dictionary (`st.session_state` in our case) acts as the central hub where all nodes and flows can access and update the global state of the application and the game. Node `params` are used by the orchestrating Flow to pass specific, immutable identifiers (like the `character_name` for the `DecisionNode`) to the node instance for its specific execution.

## Conclusion

Nodes are the fundamental building blocks of any PocketFlow application. They encapsulate single tasks with a clear `prep` -> `exec` -> `post` lifecycle. In the Danganronpa simulator, the `DecisionNode` is a key example, representing an AI character's turn by gathering context from the [Shared Store](10_shared_store.md) (specifically the [In-Memory SQLite Database](11_in_memory_sqlite_database.md)), using a [Utility Function](12_utility_function.md) to call an [LLM Integration](07_llm_integration.md), and logging the results back to the Shared Store. Understanding Nodes is crucial to seeing how individual pieces of game logic are implemented and orchestrated by [Workflows (Flows)](08_workflows__flows_.md) to drive the simulation.

In the next chapter, we will take a closer look at the [Shared Store](10_shared_store.md) itself and how it serves as the central communication channel and state repository for all Nodes and Flows.

[Next Chapter: Shared Store](10_shared_store.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)