# Chapter 4: State Machine

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In our [previous chapter](03_roles.md), we explored how **Roles** define the secret identities and objectives of each character. But a game isn't just a collection of characters; it's a sequence of events, phases, and interactions. How does our simulator manage this progression, ensuring that the right things happen at the right time – that the Night Phase logic runs at night, the Class Trial logic runs during the trial, and so on?

This is where the **State Machine** concept becomes essential.

## What is a State Machine?

At its core, a state machine is a system that can exist in only one of a finite number of *states* at any given time. It transitions from one state to another based on certain *events* or *conditions*.

Think of it like the phases of a traffic light:
*   **States:** Red, Yellow, Green.
*   **Events/Conditions:** Timer expires, sensor detects traffic.
*   **Transitions:** Green -> Yellow (time expires), Yellow -> Red (time expires), Red -> Green (time expires or sensor).

In our Danganronpa simulator, the "states" are the different phases of the game or application lifecycle, and the "events" are things like user button clicks, completion of a simulation step, or the outcome of a vote.

## The Need for a State Machine in the Simulator

A Danganronpa game follows a strict sequence:
1.  Initial Setup
2.  Game Start & Role Reveal
3.  Night Phase (Blackened discussion, actions)
4.  Morning (Body discovery or safe night)
5.  Investigation (Not explicitly modeled as a state in this simplified version, but actions could occur here)
6.  Class Trial (Discussion, Voting)
7.  Execution or No-Execution
8.  Loop back to Night (if game continues) or Game Over.

Without a state machine, managing this flow would be incredibly complex. We'd need tangled `if/else` logic checking many different variables to figure out what to do next. A state machine provides a clear, structured way to define:

1.  **What is currently happening?** (The current state).
2.  **What logic should run in this state?**
3.  **What are the valid ways to move to the next state?** (The transitions).

This makes the application's flow predictable and easier to manage, especially in a Streamlit application where the entire script reruns on every interaction.

## States in the Danganronpa Simulator

Our simulator defines various states representing the different phases of the game and the application's UI. These are detailed in the [App Design Document](docs/design.md), and you can see them in the state diagram there. Some key states include:

*   `SHOW_PRE_GAME_OPTIONS`: The initial state, waiting for the user to start the game or view intros/tutorial.
*   `GAME_START_INFO`: Displaying initial game setup information.
*   `NIGHT_PHASE_BLACKENED_DISCUSSION`: Blackened players are discussing.
*   `NIGHT_PHASE_BLACKENED_VOTE`: Blackened players are voting on a victim.
*   `MORNING_ANNOUNCEMENT`: Monokuma reveals the night's outcome.
*   `CLASS_TRIAL_DISCUSSION`: Players are discussing the murder.
*   `CLASS_TRIAL_VOTE`: Players are voting on who is guilty.
*   `EXECUTION_REVEAL`: Announcing the trial results and any execution.
*   `GAME_OVER_HOPE` / `GAME_OVER_DESPAIR`: End states.

There are also specific states like `NIGHT_PHASE_BLACKENED_USER_INPUT` or `CLASS_TRIAL_USER_INPUT` to handle moments when the human player needs to provide input in [Player Mode](#roles-and-user-interaction).

## Storing the Current State with `st.session_state`

As we learned in the [first chapter](01_streamlit_application.md), Streamlit applications rerun from top to bottom on every user interaction. To maintain the application's context between these reruns, we use `st.session_state`.

The current state of our state machine is stored in a single, crucial variable within Streamlit's session state: `st.session_state.current_state`.

When the application first loads for a user, this variable is initialized:

```python
# --- Session State Initialization (in app.py) ---
if 'current_state' not in st.session_state:
    # Core State
    st.session_state.current_state = "SHOW_PRE_GAME_OPTIONS"
    st.session_state.current_day = 0
    st.session_state.db_conn = init_db() # Initialize DB
    # ... other initializations ...
    st.session_state.messages = []
    # ... add initial message ...
```

This ensures that when the app starts, it's in the correct initial state. On subsequent reruns, the `if` condition is false, and the existing value of `st.session_state.current_state` is preserved.

## Driving the Flow: The State Loop in `app.py`

The core of the state machine implementation in `app.py` is a `while True` loop that continuously checks the value of `st.session_state.current_state` and executes the corresponding logic block.

Here's a simplified look at the structure (the actual `app.py` uses a `while True` loop with nested `if/elif` blocks):

```python
# Simplified representation of the main loop structure in app.py

while True:
    # Check the current state and execute logic
    if st.session_state.current_state == "SHOW_PRE_GAME_OPTIONS":
        # Logic to display pre-game buttons
        display_pre_game_buttons()
        # This state waits for user input (button click) to transition
        break # Exit the while loop, app waits for interaction

    elif st.session_state.current_state == "GAME_START_INFO":
        # Logic to display speaking order and user role
        display_game_start_info() # This function also changes the state
        # After changing state, the loop *might* continue to the next state
        # or rely on st.rerun depending on implementation details.
        # In app.py, transitions often happen inside these blocks.

    elif st.session_state.current_state == "NIGHT_PHASE_BLACKENED_DISCUSSION":
        # Logic for the Blackened discussion phase
        # This involves checking current_phase_actors, potentially calling AI workflows,
        # handling user input states, and finally transitioning to the next state.
        handle_blackened_discussion_phase() # Example function name
        # This function handles transitions within the phase or to the next one

    elif st.session_state.current_state == "NIGHT_PHASE_BLACKENED_USER_INPUT":
        # Logic to display the user input form for Blackened thoughts
        handle_blackened_user_input() # Example function name
        # This state waits for form submission to transition back

    # ... many other elif blocks for other states ...

    elif st.session_state.current_state == "GAME_OVER_HOPE":
        # Logic to display the victory message
        display_game_over_hope()
        break # Exit the while loop, game is over

    elif st.session_state.current_state == "GAME_OVER_DESPAIR":
        # Logic to display the defeat message
        display_game_over_despair()
        break # Exit the while loop, game is over

    else:
        # Handle unknown state (shouldn't happen in a well-defined state machine)
        st.error(f"Unknown state: {st.session_state.current_state}")
        break # Exit the loop
```

In this structure, the `while True` loop acts as the state machine's engine. On each Streamlit rerun:
1.  The loop starts.
2.  It reads `st.session_state.current_state`.
3.  It finds the matching `elif` block.
4.  It executes the logic within that block.
5.  This logic might:
    *   Display UI elements relevant to the state.
    *   Call functions to run parts of the game simulation (like AI agent turns using [Workflows (Flows)](08_workflows__flows_.md) and [Nodes](09_nodes.md)).
    *   **Change the value of `st.session_state.current_state` to transition to the next state.**
    *   Add messages to `st.session_state.messages` for display.
    *   Update data in the [In-Memory SQLite Database](11_in_memory_sqlite_database.md).
6.  If a state transition occurs *within* the block, the loop might continue to immediately process the new state, or `st.rerun()` might be called to force a fresh execution from the top, ensuring all initial setup and message display logic runs before processing the new state. States that require user input (like `SHOW_PRE_GAME_OPTIONS` or `NIGHT_PHASE_BLACKENED_USER_INPUT`) typically end their block with a `break` or implicitly wait for user interaction after rendering their UI, causing Streamlit to pause execution until the next rerun.

## Transitions: Moving Between States

Transitions happen when the code explicitly changes `st.session_state.current_state`. This can occur:

*   **After a user action:** A button `on_click` handler or form submission logic updates the state.
    ```python
    # Example: In handle_start_game_click function
    def handle_start_game_click():
        # ... setup logic ...
        st.session_state.current_state = "GAME_START_INFO"
        st.session_state.buttons_used.add("start_game")
        st.rerun() # Force re-evaluation of the state loop
    ```
*   **After a simulation step completes:** The logic for a phase finishes and determines the next state.
    ```python
    # Example: After processing all Blackened discussions
    # (Simplified - this logic is within the main app.py loop's elif block)
    if st.session_state.current_state == "NIGHT_PHASE_BLACKENED_DISCUSSION":
        # ... process actors ...
        if not st.session_state.current_phase_actors: # All actors processed
            st.session_state.current_phase_actors = None # Cleanup
            st.session_state.current_state = "NIGHT_PHASE_BLACKENED_VOTE"
            st.rerun() # Move immediately to the vote phase
        # else: stay in this state to process the next actor
    ```
*   **Based on game outcome:** A win condition is met.
    ```python
    # Example: After checking win conditions in MORNING_ANNOUNCEMENT or EXECUTION_REVEAL
    if check_win_condition_hope():
        st.session_state.current_state = "GAME_OVER_HOPE"
    elif check_win_condition_despair():
        st.session_state.current_state = "GAME_OVER_DESPAIR"
    else:
        # Game continues, transition to the next phase
        if st.session_state.current_state == "MORNING_ANNOUNCEMENT":
             st.session_state.current_state = "CLASS_TRIAL_DISCUSSION"
        elif st.session_state.current_state == "EXECUTION_REVEAL":
             st.session_state.current_state = "NIGHT_PHASE_BLACKENED_DISCUSSION"
        # ... and so on ...
    st.rerun() # Always rerun after a state transition
    ```

The use of `st.rerun()` is crucial after a state change in a callback or within a processing block that doesn't naturally end by waiting for user input. It tells Streamlit to immediately restart the script execution from the top, allowing the `while True` loop to pick up the *new* state and execute the corresponding logic without waiting for another user interaction.

## How the State Machine Uses Other Components

The state machine itself is just the flow control. The logic executed *within* each state relies heavily on other components:

*   **[Streamlit Application](01_streamlit_application.md):** Provides the UI elements (`st.button`, `st.form`, `st.chat_message`) that are displayed or used for input depending on the current state.
*   **[Characters/Players](02_characters_players.md) & [Roles](03_roles.md):** The state logic queries the database to see which characters are alive and what their roles are to determine who should act in the current phase (e.g., only Blackened in `NIGHT_PHASE_BLACKENED_DISCUSSION`).
*   **[Game Simulation Engine](05_game_simulation_engine.md):** The core game logic functions are called by the state machine to perform actions like resolving night kills or tallying votes.
*   **[Workflows (Flows)](08_workflows__flows_.md) & [Nodes](09_nodes.md):** In states where AI agents need to act (discussion, decision phases), the state machine logic triggers the execution of the relevant workflows or nodes, passing them the necessary context.
*   **[In-Memory SQLite Database](11_in_memory_sqlite_database.md):** The database stores the persistent game state (roles, `is_alive` status, action history). The state machine logic queries and updates the database based on what happens in the current state.

Here's a simplified sequence diagram showing the state machine in action during a transition from Night Phase to Morning Announcement:

```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant StreamlitServer as Streamlit Server
    participant AppScript as app.py (Reruns)
    participant SessionState as st.session_state
    participant Database as In-Memory SQLite DB
    participant GameLogic as Game Logic Functions

    User->>Browser: (Game running in NIGHT_PHASE_GUARDIAN_REVEAL state) User sees confirmation/message.
    Browser->>StreamlitServer: No explicit interaction, but a background process/rerun might be triggered by state change.
    StreamlitServer->>AppScript: Execute Script (Rerun N)
    AppScript->>SessionState: Read current_state ("NIGHT_PHASE_GUARDIAN_REVEAL")
    AppScript->>AppScript: Execute logic for NIGHT_PHASE_GUARDIAN_REVEAL
    AppScript->>Database: Query Guardian decision
    Database-->>AppScript: Protection Target
    AppScript->>SessionState: Update current_state to "MORNING_ANNOUNCEMENT"
    AppScript->>AppScript: Call st.rerun()
    StreamlitServer->>AppScript: Execute Script (Rerun N+1)
    AppScript->>SessionState: Read current_state ("MORNING_ANNOUNCEMENT")
    AppScript->>GameLogic: Resolve Night Actions (check kill vs protection)
    GameLogic->>Database: Query Blackened target, update victim status if needed
    Database-->>GameLogic: Results
    GameLogic-->>AppScript: Outcome (kill/safe, victim name)
    AppScript->>Database: Log Morning Announcement Action
    Database-->>AppScript: Confirmation
    AppScript->>SessionState: Add Monokuma announcement message to history
    AppScript->>SessionState: Update current_state to "CLASS_TRIAL_DISCUSSION" (or GAME_OVER)
    AppScript->>AppScript: Call st.rerun()
    StreamlitServer->>AppScript: Execute Script (Rerun N+2)
    AppScript->>SessionState: Read current_state ("CLASS_TRIAL_DISCUSSION")
    AppScript->>Browser: Render UI (Show message history, prepare for trial discussion phase)
    Browser->>User: Displays Morning Announcement and Trial Start

```

This diagram shows how a state transition (`NIGHT_PHASE_GUARDIAN_REVEAL` to `MORNING_ANNOUNCEMENT`) is triggered by the completion of the previous phase's logic. The new state (`MORNING_ANNOUNCEMENT`) then executes its specific logic, interacting with the database and potentially calling game logic functions, before transitioning to the *next* state (`CLASS_TRIAL_DISCUSSION`). The Streamlit reruns ensure that the `app.py` script continuously checks the state and updates the UI accordingly.

## Conclusion

The state machine, implemented using `st.session_state.current_state` and the `while True` loop structure in `app.py`, is the backbone of the Danganronpa simulator's game flow. It dictates which phase of the game is active, which logic should be executed, and how the application transitions between these phases based on game events or user input. While simple in concept (just changing a variable), it's a powerful pattern that brings structure and predictability to the complex flow of the simulation.

In the next chapter, we'll delve into the [Game Simulation Engine](05_game_simulation_engine.md), which contains the specific rules and logic that the state machine activates during each phase, such as resolving night actions or managing the Class Trial.

[Next Chapter: Game Simulation Engine](05_game_simulation_engine.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)