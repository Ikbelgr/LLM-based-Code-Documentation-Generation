# Chapter 15: Task Queue

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In our [previous chapter](14_asset_management.md), we learned how static resources like character avatars, audio clips, and text configurations are organized and accessed using **Asset Management**. These assets are crucial for making the user interface visually and audibly engaging.

Now, consider situations where the simulation needs to present a sequence of messages or events to the user in a specific order, one after another. This happens during Monokuma's lengthy tutorial, character introductions, or potentially during detailed game announcements. Simply generating all the messages at once would flood the UI. We need a way to manage and display these items sequentially over time, especially in a Streamlit application that reruns frequently.

This is where the **Task Queue** abstraction comes into play.

## What is the Task Queue?

The Task Queue, in this project, is a simple list (`st.session_state.task_queue`) used to manage and display a sequence of actions or messages one by one. It holds items representing steps that need to be presented to the user in a predefined order.

Think of it like a "to-do" list for the user interface. When the game logic determines that a series of messages or visual updates should occur sequentially, it adds them to this list. The main application loop then processes items from the front of the list, displaying one item at a time before moving to the next.

## The Need for a Task Queue

In a Danganronpa game, information is often revealed step by step. Monokuma doesn't dump the entire tutorial on you at once; he explains it piece by piece. Similarly, character introductions happen one character at a time.

Managing this sequential display is important for:

1.  **Controlled Pacing:** Presenting information gradually makes it easier for the user to follow.
2.  **Order Assurance:** Guarantees that messages appear in the intended sequence.
3.  **Streamlit Rerun Handling:** Provides a persistent structure (`st.session_state`) that survives Streamlit reruns, ensuring that the application knows where it left off in a sequence even after an interaction triggers a rerun.

Without a Task Queue, handling multi-step announcements or dialogues across Streamlit reruns would involve complex state variables to track the current step, making the code harder to manage.

## Solving the Use Case: Populating and Processing the Queue

The primary use case for the Task Queue in this project is displaying the tutorial and character introductions at the start of the game.

### 1. Populating the Queue

When the user clicks the "Show Tutorial" or "Introduce Classmates" button in the `SHOW_PRE_GAME_OPTIONS` state, the corresponding handler function populates `st.session_state.task_queue` with a list of dictionaries. Each dictionary represents a single message or task to be displayed.

```python
# Simplified snippet from app.py -> handle_button_click function

# Assume monokuma_tutorial and character_intros are loaded dictionaries/lists
# from assets.texts (via Shared Store/st.session_state)

def handle_button_click(button_type, button_label):
    # ... (logic to add button_type to buttons_used set) ...

    if button_type == "tutorial":
        print("Populating task queue with tutorial steps...") # Debug print
        # The tutorial steps are defined in assets/texts/monokuma_tutorial.py
        # Each step is a dictionary with 'actor_name', 'content', 'emotion', etc.
        st.session_state.task_queue.extend(monokuma_tutorial.tutorial_steps)
        st.session_state.current_state = "RUNNING_TUTORIAL" # Transition state
        st.rerun() # Force rerun to start processing the queue

    elif button_type == "intro":
        print("Populating task queue with intro steps...") # Debug print
        # Intro steps are defined in assets/texts/character_intros.py
        # Logic to format intros based on shuffled_character_order
        intro_tasks = []
        for char_name in st.session_state.shuffled_character_order:
             # Look up intro text and emotion for this character
             intro_data = character_intros.character_intros.get(char_name, {})
             intro_tasks.append({
                 "actor_name": char_name,
                 "content": intro_data.get("intro_text", f"Hello, I'm {char_name}!"),
                 "emotion": intro_data.get("emotion", "normal"),
                 "sleep_time": 20 # Example pacing
             })
        st.session_state.task_queue.extend(intro_tasks)
        st.session_state.current_state = "RUNNING_INTRO" # Transition state
        st.rerun() # Force rerun to start processing the queue

    # ... (other button types) ...
```
*Explanation:* When the user clicks "Show Tutorial" or "Introduce Classmates", the `handle_button_click` function is called. It loads the predefined steps (from the text assets stored in `st.session_state`), extends the `st.session_state.task_queue` list with these steps, updates the `current_state` to indicate that a sequence is running, and calls `st.rerun()` to immediately trigger a new Streamlit execution cycle. This new cycle will start processing the now-populated task queue.

### 2. Processing the Queue

The main `while True` loop in `app.py` checks if the Task Queue is not empty when the application is in a state designated for sequential task processing (`RUNNING_TUTORIAL` or `RUNNING_INTRO`). If the queue has items, it processes the first item.

```python
# Simplified snippet from app.py -> main while True loop

# Display all messages currently in history (processed tasks already shown)
for message in st.session_state.messages:
    # Use st.chat_message to display historical messages quickly
    display_interactive_message(
        message["actor_name"],
        message["content"],
        message.get("emotion", "normal"),
        sleep_time=0, # No sleep for historical messages
        avatar=message.get("avatar"), # Use stored avatar path if available
        audio_path=None # Do not replay audio
    )

# --- Main State Machine / Task Queue Processing ---
while True:
    current_state = st.session_state.current_state

    # Check and process the Task Queue if in a queue-driven state
    if current_state in ["RUNNING_TUTORIAL", "RUNNING_INTRO"] and st.session_state.task_queue:
        # Get the next task from the front of the queue
        next_task = st.session_state.task_queue.pop(0) # Remove and get the first item
        print(f"Processing task: {next_task['actor_name']} - {next_task['content'][:50]}...") # Debug print

        # Process the task - in this case, display a message
        display_interactive_message(
            next_task["actor_name"],
            next_task["content"],
            next_task.get("emotion", "normal"),
            next_task.get("sleep_time", 10), # Use sleep time from task
            audio_path=next_task.get("audio_path") # Pass audio path if any
        )
        # display_interactive_message also adds the message to st.session_state.messages

        # After processing a task, we need to force a rerun to check the queue again
        # This ensures the next task is processed in a new Streamlit cycle,
        # allowing the UI to update and any sleep time to register.
        st.rerun()
        # Note: The while loop will break here because st.rerun() restarts the script.
        # The next rerun will check the state and queue again.

    # --- State Machine Logic (If Task Queue is empty or not in queue state) ---
    elif current_state == "SHOW_PRE_GAME_OPTIONS":
        # ... (logic to display buttons) ...
        break # Wait for user interaction

    elif current_state == "GAME_START_INFO":
        # ... (logic to display game start info, then transitions state) ...
        # st.rerun() or continue implicitly transitions

    # ... other elif blocks for game phases ...

    elif current_state in ["GAME_OVER_HOPE", "GAME_OVER_DESPAIR"]:
        # ... (logic to display game over message) ...
        break # Game over, wait for user interaction

    else:
        # If in a game phase state and task queue is empty, continue main game logic
        # This part of the loop handles phases that are not driven by the task queue
        # but by actor lists or direct state transitions.
        # ... (Game Simulation Engine logic for current_state) ...
        pass # Continue loop or transition state within the logic block

    # If the loop didn't explicitly break or call st.rerun, break to wait for user interaction
    # This happens in states like SHOW_PRE_GAME_OPTIONS or user input states.
    break
```
*Explanation:* The main loop first displays all messages already added to `st.session_state.messages`. Then, it checks if the current state is one that uses the Task Queue (`RUNNING_TUTORIAL` or `RUNNING_INTRO`) *and* if `st.session_state.task_queue` is not empty. If both are true, it uses `pop(0)` to remove and get the first item from the queue. It then calls `display_interactive_message` with the details from that task. The `display_interactive_message` function handles rendering the message in the UI and adding it to the persistent `st.session_state.messages` list. Crucially, after processing one task, `st.rerun()` is called. This forces Streamlit to restart the script from the top. In the next rerun, the loop will run again, display the message that was just added to history, and if the queue is still not empty, it will process the *next* task. This continues until the queue is empty.

### `display_interactive_message` Utility

The `display_interactive_message` function (simplified in the snippet above) is a key utility that processes the individual tasks. It takes the message details (actor, content, emotion, etc.), uses the [Asset Management](14_asset_management.md) helpers (`get_asset_path`, `get_hidden_autoplay_html`) to get the correct avatar and audio, renders the message using Streamlit's `st.chat_message`, and adds the message (with the resolved avatar path) to `st.session_state.messages`. It also includes an optional `time.sleep` to pause between messages, although this can make the UI feel unresponsive if the sleep times are long.

```python
# Simplified snippet from app.py -> display_interactive_message

import time
import os # For os.path.exists

def display_interactive_message(character_name, content, emotion="normal", sleep_time=10, audio_path=None, avatar=None):
    """Displays a character's message with avatar, audio, text, and pause."""

    # Get avatar path (use provided avatar if any, otherwise use asset helper)
    display_avatar = avatar
    if not display_avatar:
         avatar_img_path = get_asset_path(character_name, "avatar", emotion)
         display_avatar = avatar_img_path if os.path.exists(avatar_img_path) else "❓" # Fallback placeholder

    # Get audio path (use provided audio_path if any, otherwise use asset helper)
    effective_audio_path = audio_path
    if not effective_audio_path:
         effective_audio_path = get_asset_path(character_name, "audio", emotion)

    # Generate audio HTML using utility
    audio_html = get_hidden_autoplay_html(effective_audio_path) # Assumes this utility exists

    # Display using Streamlit
    with st.chat_message(character_name, avatar=display_avatar):
        if audio_html:
            st.markdown(audio_html, unsafe_allow_html=True)
        st.markdown(content)

    # Add the displayed message to the session state history
    st.session_state.messages.append({
        "actor_name": character_name,
        "content": content,
        "emotion": emotion,
        "avatar": display_avatar, # Store the actual path/placeholder used
        # Audio path is not stored as we don't replay history audio
    })

    # Pause execution (Streamlit will be unresponsive during this time)
    if sleep_time > 0:
        time.sleep(sleep_time)

    # Note: This function does NOT call st.rerun(). The calling loop (Task Queue processing)
    # is responsible for calling st.rerun() *after* the message is displayed and added to history.
```
*Explanation:* This function takes a task's details, resolves asset paths (using `get_asset_path`), generates audio embedding HTML (using `get_hidden_autoplay_html`), displays the message in a `st.chat_message` block, adds the message to `st.session_state.messages` for persistence across reruns, and optionally pauses using `time.sleep`. The `st.rerun()` call *outside* this function, after it completes, is what drives the processing of the *next* task in the queue.

## Internal Implementation

The Task Queue is simply a standard Python list managed within `st.session_state`.

1.  **Initialization:** `st.session_state.task_queue = []` is done during the initial [Shared Store](10_shared_store.md) setup.
2.  **Adding Tasks:** `list.extend()` or `list.append()` is used to add task dictionaries to the end of the list.
3.  **Processing Tasks:** `list.pop(0)` is used to remove and retrieve the item at the beginning of the list.
4.  **Looping and Reruns:** The `while True` loop in `app.py` checks if the queue is non-empty. Inside the check, after processing one item, `st.rerun()` is called. This causes the script to execute again from the top. The loop condition is re-evaluated, and if the queue still has items, the next one is processed. This process repeats until the queue is empty.

This pattern effectively processes one task per Streamlit rerun when the application is in a queue-processing state.

## Diagram: Task Queue Processing Flow

```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant StreamlitServer as Streamlit Server
    participant AppScript as app.py (Reruns)
    participant SessionState as st.session_state
    participant DisplayUtil as display_interactive_message

    User->>Browser: Clicks "Show Tutorial"
    Browser->>StreamlitServer: Post Interaction
    StreamlitServer->>AppScript: Execute Script (Rerun 1)
    AppScript->>SessionState: Read current_state ("SHOW_PRE_GAME_OPTIONS")
    AppScript->>AppScript: Call handle_button_click("tutorial", ...)
    AppScript->>SessionState: Populate task_queue with [Task1, Task2, ...]
    AppScript->>SessionState: Set current_state = "RUNNING_TUTORIAL"
    AppScript->>AppScript: Call st.rerun()
    StreamlitServer->>AppScript: Execute Script (Rerun 2)
    AppScript->>SessionState: Read current_state ("RUNNING_TUTORIAL")
    AppScript->>SessionState: Check task_queue (not empty)
    AppScript->>SessionState: Pop Task1
    SessionState-->>AppScript: Task1
    AppScript->>DisplayUtil: Call display_interactive_message(Task1 details)
    DisplayUtil->>SessionState: Append Task1 to messages history
    DisplayUtil-->>AppScript: Return
    AppScript->>AppScript: Call st.rerun()
    StreamlitServer->>AppScript: Execute Script (Rerun 3)
    AppScript->>SessionState: Read current_state ("RUNNING_TUTORIAL")
    AppScript->>SessionState: Check task_queue (not empty)
    AppScript->>SessionState: Pop Task2
    SessionState-->>AppScript: Task2
    AppScript->>DisplayUtil: Call display_interactive_message(Task2 details)
    DisplayUtil->>SessionState: Append Task2 to messages history
    DisplayUtil-->>AppScript: Return
    AppScript->>AppScript: Call st.rerun()
    ... (continues for each task) ...
    StreamlitServer->>AppScript: Execute Script (Rerun N)
    AppScript->>SessionState: Read current_state ("RUNNING_TUTORIAL")
    AppScript->>SessionState: Check task_queue (empty)
    AppScript->>AppScript: Task queue is empty, transition state
    AppScript->>SessionState: Set current_state = "SHOW_PRE_GAME_OPTIONS"
    AppScript->>AppScript: Call st.rerun()
    StreamlitServer->>AppScript: Execute Script (Rerun N+1)
    AppScript->>SessionState: Read current_state ("SHOW_PRE_GAME_OPTIONS")
    AppScript->>Browser: Render UI (Show message history, show pre-game buttons)
    Browser->>User: Displays UI, waits for next interaction
```
*Explanation:* The diagram shows that after clicking a button, the first rerun populates the queue and transitions the state. Subsequent reruns (triggered by `st.rerun()`) process one task each: popping it from the queue, displaying it via the utility function, adding it to the message history, and triggering the *next* rerun. This continues until the queue is empty, at which point the state transitions, and the final rerun renders the UI for the next phase.

## Connection to Other Concepts

*   **[Streamlit Application](01_streamlit_application.md):** The Task Queue is a pattern implemented within the Streamlit application's script (`app.py`) to manage sequential UI updates.
*   **[State Machine](04_state_machine.md):** Specific states (`RUNNING_TUTORIAL`, `RUNNING_INTRO`) are dedicated to processing the Task Queue. State transitions trigger the population or cessation of queue processing.
*   **[Shared Store](10_shared_store.md):** The `task_queue` list itself is stored in `st.session_state`, making it persistent across Streamlit reruns and accessible within the application's main loop.
*   **[Utilities](13_utilities.md):** The `display_interactive_message` function (which in turn uses [Asset Management](14_asset_management.md) utilities) is the primary utility function called to process items from the queue.

The Task Queue is a simple yet effective pattern for controlling the flow and pacing of sequential UI elements in a stateful Streamlit application, particularly after asynchronous or batch processes might have generated a sequence of messages.

## Conclusion

The Task Queue is a pattern used in the Danganronpa simulator, implemented as a list in `st.session_state`, to manage the sequential display of messages and actions, especially during introductory sequences like the tutorial and character introductions. By populating this queue and processing one item per Streamlit rerun, the application ensures controlled pacing and correct ordering of information presented to the user. This contrasts with game phases where multiple characters act concurrently, which we will explore in the next chapter on [Parallel Batch Processing](16_parallel_batch_processing.md).

[Next Chapter: Parallel Batch Processing](16_parallel_batch_processing.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)