# Chapter 10: Shared Store

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In the [previous chapter](09_nodes.md), we dissected **Nodes**, the fundamental units of work in PocketFlow, and saw how they follow a `prep` -> `exec` -> `post` lifecycle. Nodes are designed to be self-contained for their core computation (`exec`), but they often need access to the broader application state or data produced by *other* nodes.

How do nodes, which are designed to be somewhat isolated, share information with each other and with the overall application logic? How is the game's state, like who is alive or what has been said, made available throughout the system?

This is the role of the **Shared Store**.

## What is the Shared Store?

The Shared Store is a central mechanism that allows different parts of a PocketFlow application – particularly **Nodes** and **Workflows (Flows)** – to communicate and share data. It acts as a common repository where nodes can:

*   **Read** information they need to perform their task (e.g., read the current game state, read the history of actions).
*   **Write** the results of their processing (e.g., write a character's statement, write a vote decision, update a character's status).

Think of the Shared Store as a central desk or a shared whiteboard where different workers (the nodes and flows) can leave notes for each other or check for important information.

PocketFlow's core abstraction for this is simply a dictionary that is passed around during the execution of nodes and flows. The specific implementation of this dictionary and what it contains is up to the application developer.

## The Need for a Shared Store in the Simulator

In our Danganronpa simulator, the game state is constantly evolving. Characters' actions, the outcomes of night phases, and trial votes all change the state of the game. For the simulation to function correctly, every part of the system – the UI logic, the game engine, the AI agents (Nodes) – needs access to the most up-to-date information:

*   The [State Machine](04_state_machine.md) needs to know the current day and phase to determine what logic to run next.
*   [AI Agents / Characters](06_ai_agents___characters.md) ([DecisionNode](09_nodes.md)s) need to know their own role, the roles and status of other characters, and the history of events ([Game Simulation Engine](05_game_simulation_engine.md) logic) to make informed decisions.
*   The [Game Simulation Engine](05_game_simulation_engine.md) needs to read character decisions (votes, targets) and update character statuses ([Characters/Players](02_characters_players.md)) and roles ([Roles](03_roles.md)).
*   The [Streamlit Application](01_streamlit_application.md) needs to display the current state, messages, and interactive elements based on the game's progress.

A Shared Store provides this necessary central access point for all these components.

## Implementing the Shared Store with `st.session_state`

In our Streamlit-based Danganronpa simulator, the primary implementation of the Shared Store is Streamlit's built-in **`st.session_state`**.

As we discussed in the [first chapter](01_streamlit_application.md), Streamlit reruns the entire script on every user interaction. `st.session_state` is a dictionary-like object that persists across these reruns, allowing us to maintain the application's state. This makes it a perfect fit for PocketFlow's `shared` dictionary concept.

When we run a PocketFlow Node or Flow in this project, we pass the entire `st.session_state` dictionary as the `shared` argument:

```python
# Simplified example from app.py
# Assume parallel_vote_flow is created via create_parallel_decision_flow()
import asyncio
# st.session_state holds all shared data
asyncio.run(parallel_vote_flow.run_async(st.session_state))
# The flow and its nodes will read/write to st.session_state
```

## What's Stored in `st.session_state` (The Shared Store)?

`st.session_state` acts as the central repository for various types of data in our application:

1.  **Application State:** Variables controlling the UI flow and the [State Machine](04_state_machine.md).
    *   `st.session_state.current_state`: The current phase of the game/app.
    *   `st.session_state.current_day`: The current day in the simulation.
    *   `st.session_state.task_queue`: A list of tasks (like messages to display) to be processed sequentially by the UI.
    *   `st.session_state.messages`: The history of displayed messages.
    *   `st.session_state.user_input`: Temporary storage for user input from forms.

2.  **Configuration & Setup Data:** Data loaded at the start of the game.
    *   `st.session_state.character_profiles`: Loaded character personality/example data ([Asset Management](14_asset_management.md)).
    *   `st.session_state.shuffled_character_order`: The initial randomized speaking order.
    *   `st.session_state.game_introduction_text`: The introduction text.
    *   `st.session_state.hint_text`: Game strategy hints.

3.  **The Database Connection:** Crucially, `st.session_state` holds the connection object for our [In-Memory SQLite Database](11_in_memory_sqlite_database.md).
    *   `st.session_state.db_conn`: A connection object that allows querying and updating the database.

This structure means that any Node or Flow that receives `st.session_state` as its `shared` argument has potential access to *all* this information.

Here's how `st.session_state` is initialized, showing some of the key data points it holds for the Shared Store:

```python
# Simplified snippet from app.py

# --- Session State Initialization (Our Shared Store) ---
# Initialize only if keys don't exist (first run)
if 'current_state' not in st.session_state:
    # Application State
    st.session_state.current_state = "SHOW_PRE_GAME_OPTIONS"
    st.session_state.current_day = 0
    st.session_state.task_queue = []
    st.session_state.messages = []
    st.session_state.user_input = None # For handling user input
    st.session_state.buttons_used = set() # Track clicked buttons

    # Database Connection - Part of the Shared Store's persistence
    st.session_state.db_conn = init_db() # Initialize DB (see Chapter 11)

    # Configuration/Setup Data (loaded from assets)
    st.session_state.character_profiles = load_character_profiles()
    st.session_state.shuffled_character_order = [] # Populated later
    st.session_state.game_introduction_text = load_game_introduction()
    st.session_state.hint_text = load_hint_text()

    # Temporary state variables used by app logic/state machine
    st.session_state.current_phase_actors = None # List of actors for current phase
    st.session_state.last_speaker_index = -1
    # ... many others ...

    # Add initial message to messages list
    initial_message_content = st.session_state.game_introduction_text
    st.session_state.messages.append({"actor_name": "Monokuma", "content": initial_message_content, "avatar": "monokuma"})

    print("Session State (Shared Store) initialized.") # Debug print
```
*Explanation:* This block, executed only on the first load, sets up the initial structure of our `st.session_state` dictionary, populating it with default values and crucial references like the database connection and loaded assets. All these variables become part of the `shared` context available to Nodes and Flows.

## The Database as a Persistent Part of the Shared Store

While `st.session_state` holds many transient UI and application control variables, the core, persistent game data – the list of characters, their roles, their living status, and the complete history of actions – is stored in the [In-Memory SQLite Database](11_in_memory_sqlite_database.md).

The database connection object (`st.session_state.db_conn`) is stored *within* `st.session_state`. This means any Node or Flow that receives the `shared` dictionary can access the database by getting the `db_conn` from `shared`.

Nodes and Flows don't bypass the Shared Store to talk to the database; they use the Shared Store to *get the means* (the connection object) to talk to the database.

## How Nodes Use the Shared Store

As shown in the [Nodes chapter](09_nodes.md), a node's `prep` and `post` methods receive the `shared` dictionary as an argument.

*   **`prep_async(self, shared)`:** Nodes read from `shared` to get the context they need. This is where they access `shared.get("db_conn")` to query the database, or `shared.get("character_profiles")` to get character data, or `shared.get("current_day")` to know the current day.
    ```python
    # Simplified snippet from DecisionNode.prep_async
    async def prep_async(self, shared):
        # Get DB connection from shared
        db_conn = shared.get("db_conn")
        if not db_conn:
            raise ConnectionError("Database connection not available in shared state.")

        # Get other context from shared
        current_day = shared.get("current_day", 0)
        character_profiles = shared.get("character_profiles", {})
        # ... get other data ...

        # Use db_conn (from shared) to query the database
        cursor = db_conn.cursor()
        cursor.execute("SELECT role FROM roles WHERE name = ? AND is_alive = 1", (self.params['character_name'],))
        my_role = cursor.fetchone()[0] if cursor.fetchone() else "Unknown"

        # ... query other data from DB ...

        # Return context for exec
        return {
            "my_role": my_role,
            "current_day": current_day,
            # ... other context from shared or DB ...
        }
    ```
    *Explanation:* The `prep_async` method explicitly retrieves `db_conn` and other necessary data from the `shared` dictionary before using them to build the context for the `exec` step.

*   **`post_async(self, shared, prep_res, exec_res)`:** Nodes write their results back to `shared` or use resources from `shared` to persist data. This is where `DecisionNode` gets `shared.get("db_conn")` to write the character's action (`exec_res`) into the `actions` table in the database.
    ```python
    # Simplified snippet from DecisionNode.post_async
    async def post_async(self, shared, prep_res, exec_res):
        # Get DB connection from shared
        db_conn = shared.get("db_conn")
        if not db_conn:
            print("Warning: DB connection missing in shared state, cannot log action.")
            return None # Handle gracefully if logging isn't strictly critical

        character_name = prep_res["character_name"]
        current_day = shared.get("current_day", 0) # Get current day from shared
        thinking = exec_res.get("thinking")
        action_content = exec_res.get("talking") # Or vote target

        # Use db_conn (from shared) to write to the database
        cursor = db_conn.cursor()
        # Example: Log thinking
        cursor.execute(
            """INSERT INTO actions (day, phase, actor_name, action_type, content)
               VALUES (?, ?, ?, ?, ?)""",
            (current_day, prep_res['current_phase'], character_name, 'thinking', thinking)
        )
        # Example: Log statement
        if action_content:
             cursor.execute(
                """INSERT INTO actions (day, phase, actor_name, action_type, content)
                VALUES (?, ?, ?, ?, ?)""",
                (current_day, prep_res['current_phase'], character_name, 'statement', action_content)
            )
        db_conn.commit() # Commit changes

        # Nodes typically return None or an action string to the Flow
        return None
    ```
    *Explanation:* The `post_async` method again retrieves `db_conn` from `shared` and uses it to execute SQL INSERT statements, saving the results of the node's execution (`exec_res`) into the database. It also gets the `current_day` from `shared` to include in the log entry.

The `exec` method, by design, does *not* receive the `shared` dictionary. This enforces a separation: `exec` is for pure computation based on its inputs (`prep_res`), while `prep` and `post` handle interaction with the shared environment (reading inputs, writing outputs).

## How Flows Use the Shared Store

Flows are executed by calling their `run` or `run_async` methods, passing the `shared` dictionary as an argument: `flow.run(shared)` or `await flow.run_async(shared)`.

When a Flow runs, it passes this same `shared` dictionary down to the `prep` and `post` methods of the nodes it orchestrates.

For `AsyncParallelBatchFlow`s ([Parallel Batch Processing](16_parallel_batch_processing.md)), the `prep_async` method of the Flow itself uses the `shared` store to determine the batch of items to process. In our simulator, the `ParallelCharacterDecisionFlow` reads the `acting_characters` list from `st.session_state` (`shared`) to know which characters' `DecisionNode`s to run in parallel.

```python
# Simplified snippet from flow.py -> ParallelCharacterDecisionFlow.prep_async
class ParallelCharacterDecisionFlow(AsyncParallelBatchFlow):
    async def prep_async(self, shared: dict) -> list[dict]:
        """Reads 'acting_characters' from shared state to determine the batch."""
        # Get the list of characters to process in this batch from shared
        acting_characters = shared.get("acting_characters")
        if not acting_characters:
            # Handle case where the list isn't set (shouldn't happen if app.py sets it)
            print("Warning: 'acting_characters' not found in shared state for parallel flow.")
            return []

        # Create the list of parameters for the DecisionNode instances
        params_list = [{"character_name": name} for name in acting_characters]
        return params_list # This list is the batch
```
*Explanation:* The Flow's own `prep_async` method accesses the `shared` dictionary to retrieve the list of character names that the `app.py` logic has placed there. This list then dictates how many `DecisionNode` instances the `AsyncParallelBatchFlow` will run concurrently.

## Diagram: Shared Store Interaction

Here's a simple sequence diagram illustrating how different components interact with the Shared Store (`st.session_state`) and the Database (accessed via the Shared Store):

```mermaid
sequenceDiagram
    participant AppLogic as App Logic (app.py)
    participant SharedStore as Shared Store (st.session_state)
    participant Database as In-Memory SQLite DB
    participant Flow as PocketFlow Flow
    participant Node as PocketFlow Node

    AppLogic->>SharedStore: Initialize State (current_state, db_conn, etc.)
    AppLogic->>Flow: Run Flow (pass shared=st.session_state)
    Flow->>Node: Run Node (pass shared=st.session_state, params={...})
    Node->>Node: Call prep_async(shared)
    Node->>SharedStore: Read data (e.g., db_conn, current_day)
    SharedStore-->>Node: Data (e.g., db_conn_obj, 2)
    Node->>Database: Query DB (using db_conn_obj from shared)
    Database-->>Node: Query Results
    Node-->>Node: Return prep_res
    Node->>Node: Call exec_async(prep_res)
    Node->>Node: Perform computation (e.g., LLM call)
    Node-->>Node: Return exec_res
    Node->>Node: Call post_async(shared, prep_res, exec_res)
    Node->>SharedStore: Read data (e.g., db_conn, current_day)
    SharedStore-->>Node: Data (e.g., db_conn_obj, 2)
    Node->>Database: Write to DB (using db_conn_obj from shared)
    Database-->>Node: Confirmation
    Node-->>Node: Return Action (e.g., None)
    Node-->>Flow: Node Complete
    Flow-->>AppLogic: Flow Complete
    AppLogic->>SharedStore: Update State (e.g., current_state = next_phase)
    AppLogic->>AppLogic: Call st.rerun() / Wait for input
```
*Explanation:* The diagram shows `AppLogic` initializing the `SharedStore`. When a `Flow` is run, it receives the `SharedStore`. The `Flow` then runs `Nodes`, passing the `SharedStore` to their `prep_async` and `post_async` methods. Nodes read necessary data (including the `Database` connection) *from* the `SharedStore` and write results (often to the `Database` using the connection from the `SharedStore`) *via* the `SharedStore`. The `exec_async` step is shown as internal to the Node and doesn't interact directly with the `SharedStore`. Finally, the `AppLogic` updates the `SharedStore` to manage the overall application state and trigger UI changes via reruns.

## Conclusion

The Shared Store, implemented in this project using Streamlit's `st.session_state`, is the central communication and state management hub. It provides a unified location where application state, configuration data, and crucially, the connection to the [In-Memory SQLite Database](11_in_memory_sqlite_database.md) are stored and accessed. PocketFlow Nodes and Flows interact with this Shared Store by receiving it as the `shared` argument in their `prep` and `post` (or `prep_async`/`post_async`) methods, allowing them to read necessary context and persist their results. Understanding the Shared Store is key to seeing how data flows through the application and how different components maintain a consistent view of the game's state.

In the next chapter, we will dive deeper into the [In-Memory SQLite Database](11_in_memory_sqlite_database.md) itself, exploring its structure and how it is used to store the core, persistent game data that the Shared Store makes accessible.

[Next Chapter: In-Memory SQLite Database](11_in_memory_sqlite_database.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)