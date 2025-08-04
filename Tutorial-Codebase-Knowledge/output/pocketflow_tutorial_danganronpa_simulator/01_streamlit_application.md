# Chapter 1: Streamlit Application

Welcome to the first chapter of the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In this chapter, we'll introduce the foundation of our interactive simulator: the Streamlit application.

## What is Streamlit?

At its core, Streamlit is an open-source Python library that makes it incredibly easy to create and share beautiful, custom web applications for machine learning and data science. However, its simplicity and power extend far beyond that. It allows you to turn data scripts into interactive web apps with minimal front-end code.

Think of it this way: instead of writing complex HTML, CSS, and JavaScript to build a user interface, you can use simple Python commands provided by Streamlit to display text, images, charts, buttons, and input fields directly from your script. Streamlit handles all the web development complexities for you.

## Streamlit in the Danganronpa Simulator

In our `PocketFlow-Tutorial-Danganronpa-Simulator` project, Streamlit serves as the primary user interface. It's the part of the project you interact with directly in your web browser. Specifically, the `app.py` file is where the Streamlit application is defined.

The Streamlit app is responsible for:

1.  **Displaying Game Information:** Showing the game title, introductory text, character messages, trial progress, and final results.
2.  **Handling User Input:** Providing buttons to start the game, forms to submit decisions (like who to investigate or vote for), and potentially text inputs for player actions (in Player Mode).
3.  **Managing Application State:** Keeping track of the current game state (e.g., pre-game, night phase, trial), the current day, the message history, and other crucial data that persists as the user interacts with the app.
4.  **Triggering Game Logic:** While Streamlit *displays* what's happening and collects user input, it doesn't contain the deep game simulation logic itself. Instead, it acts as a trigger, calling functions and flows (which we'll discuss in later chapters like [Game Simulation Engine](05_game_simulation_engine.md) and [Workflows (Flows)](08_workflows__flows_.md)) based on user actions or state changes.

## Core Streamlit Concepts

Let's look at some key Streamlit concepts used in `app.py`:

### Page Configuration

Every Streamlit app usually starts by configuring the page settings like the title, favicon, and initial sidebar state. This is done using `st.set_page_config`.

```python
# --- Page Config (MUST be the first Streamlit command) ---
st.set_page_config(
    page_title="Danganronpa Simulator",
    page_icon="./assets/monukuma_icon.webp", # Monokuma emoji or provide path to favicon
    initial_sidebar_state="collapsed",
)
```

This snippet sets the title that appears in the browser tab and specifies a custom icon.

### Displaying Content

Streamlit provides various functions to display different types of content.

*   `st.markdown`: Used for writing text formatted with Markdown, including injecting raw HTML or CSS.
*   `st.image`: Displays an image.
*   `st.caption`: Displays small text, often used for footnotes or descriptions.
*   `st.info`, `st.success`, `st.error`, `st.warning`: Display colored information boxes.
*   `st.chat_message`: A special container used to format messages in a chat-like interface, complete with avatars.

Here's how `app.py` uses `st.chat_message` to display dialogue:

```python
with st.chat_message(character_name, avatar=display_avatar):
    # Generate audio HTML (omitted for brevity, see app.py)
    # if audio_html:
    #    st.markdown(audio_html, unsafe_allow_html=True)
    # Prepend character name in bold
    st.markdown(content)
```

This code block, when executed, renders a message bubble with the specified `character_name` and `avatar`, containing the `content` formatted as Markdown.

### Session State (`st.session_state`)

This is perhaps the most critical concept for building multi-turn or stateful applications in Streamlit. Streamlit applications run from top to bottom *every time* a user interacts with them (like clicking a button or submitting a form). Without `st.session_state`, all variables would be reset on each interaction.

`st.session_state` is like a Python dictionary that persists across these reruns. It allows you to store and retrieve information throughout the user's session.

**Analogy:** Imagine your Streamlit app script is a quick sketch artist who redraws everything on a canvas whenever you ask for a change. `st.session_state` is like a special whiteboard next to the artist where you can write down important notes (the application's state) that the artist reads *before* starting the new sketch.

In `app.py`, `st.session_state` is used extensively to store:

*   `current_state`: The current phase of the game (e.g., "SHOW_PRE_GAME_OPTIONS", "NIGHT_PHASE_BLACKENED_DISCUSSION").
*   `current_day`: The current day in the game.
*   `db_conn`: The connection to the in-memory SQLite database (more on this in [In-Memory SQLite Database](11_in_memory_sqlite_database.md)).
*   `messages`: A list holding the history of all displayed messages.
*   `buttons_used`: Tracks which initial buttons have been clicked.
*   `shuffled_character_order`, `character_profiles`, `hint_text`: Game setup data.
*   `user_input`: Stores input from text boxes or forms temporarily.
*   And many others to track game progress, active characters in a phase, etc.

Here's a snippet showing how `st.session_state` is initialized at the start of `app.py`:

```python
# --- Session State Initialization ---
# Initialize only if keys don't exist
if 'current_state' not in st.session_state:
    # Core State
    st.session_state.current_state = "SHOW_PRE_GAME_OPTIONS"
    st.session_state.current_day = 0
    st.session_state.db_conn = init_db() # Initialize DB
    st.session_state.task_queue = []
    st.session_state.user_character_name = "Shuichi" # Hardcoded assumption
    # ... other state variables ...
    st.session_state.messages = []
    # ... add initial message ...
```

This `if` block ensures that these variables are only set the *first time* the script runs for a new user session. On subsequent reruns triggered by user interaction, this block is skipped, and the existing values in `st.session_state` are preserved.

### User Input and Forms

Streamlit provides various widgets for user interaction:

*   `st.button`: Creates a clickable button. You can assign an `on_click` function.
*   `st.radio`, `st.selectbox`: Allow users to select from options.
*   `st.text_input`: A single-line text input box.
*   `st.form`: Groups input widgets together. When a form's submit button is clicked, all widgets *within* the form are processed atomically, and the script reruns. This is useful for collecting multiple inputs before taking an action.

Here's a simplified example of how a button and a form are used:

```python
# Example of a button calling a handler
st.button(
    "Talk to Monokuma",
    key="choice_tutorial",
    on_click=handle_button_click,
    args=("tutorial", "Talk to Monokuma"),
    use_container_width=True,
)

# Example of a form
with st.form(key="blackened_input_form"):
    user_thought = st.text_input(
        "Whisper your dark design...",
        max_chars=100,
        key="blackened_thought_input",
        disabled=st.session_state.inner_thought_submitted # Disable after submitting
    )
    submitted = st.form_submit_button(
        "Confirm Sinister Plot",
        type="primary",
        use_container_width=True,
        disabled=st.session_state.inner_thought_submitted
    )
    # Logic after submission goes here (or triggered by state change after rerun)
```

When a button is clicked or a form is submitted, Streamlit triggers a rerun of the entire `app.py` script.

### Reruns (`st.rerun`)

Understanding the rerun model is key to understanding Streamlit. Every user interaction (button click, input change, form submission) causes the entire script to be executed again from the top. `st.session_state` is what saves your progress between these reruns.

`st.rerun()` is explicitly called when you need to force a re-execution of the script, often after updating `st.session_state` in a callback function (like an `on_click`) or after processing user input to transition the UI state.

## How Streamlit Handles the Game Flow (UI Perspective)

Let's trace a simple interaction, like clicking the "Talk to Monokuma" button:

1.  **Initial Load:** `app.py` runs. `st.session_state` is initialized. `current_state` is "SHOW_PRE_GAME_OPTIONS". The `while True` loop starts. The code checks `st.session_state.current_state` and enters the `if st.session_state.current_state == "SHOW_PRE_GAME_OPTIONS":` block.
2.  **Display Buttons:** `display_pre_game_buttons()` is called. It checks `st.session_state.buttons_used` and displays the "Talk to Monokuma", "Talk to Other Students", and "Start Game" buttons using `st.button`. The `while True` loop breaks as there are no more state transitions triggered in this run. The app waits for user input.
3.  **User Clicks "Talk to Monokuma":** Streamlit detects the click. It triggers a rerun of `app.py`.
4.  **First Rerun (Button Click):** `app.py` runs again from the top. `st.session_state` is preserved. The `handle_button_click("tutorial", ...)` function is called *before* the script body executes. Inside `handle_button_click`, `st.session_state.buttons_used` is updated, `st.session_state.current_state` is set to "RUNNING_TUTORIAL", and `st.session_state.task_queue` is populated. After the handler finishes, the script continues.
5.  **Processing "RUNNING_TUTORIAL":** The `while True` loop starts. The code checks `st.session_state.current_state` and enters the `if st.session_state.current_state in ["RUNNING_TUTORIAL", "RUNNING_INTRO"]: ` block. It iterates through the `task_queue`, calling `display_interactive_message` for each line of Monokuma's tutorial. Each call to `display_interactive_message` uses `st.chat_message` to render the dialogue and adds it to `st.session_state.messages`.
6.  **End of Tutorial Processing:** After processing all tasks, `st.session_state.task_queue` is cleared, and `st.session_state.current_state` is set back to "SHOW_PRE_GAME_OPTIONS". `st.rerun()` is called.
7.  **Second Rerun (After Tutorial):** `app.py` runs again. `st.session_state` is preserved. The `while True` loop starts. The code enters the `if st.session_state.current_state == "SHOW_PRE_GAME_OPTIONS":` block.
8.  **Redisplay Buttons:** `display_pre_game_buttons()` is called. It checks `st.session_state.buttons_used`. Since "tutorial" is now in the set, the "Talk to Monokuma" button is *not* displayed. The other available buttons ("Talk to Other Students", "Start Game") are shown. The message history (`st.session_state.messages`) is displayed using the loop near the top of the script, showing all the tutorial messages. The `while True` loop breaks again, and the app waits for the next user interaction.

This cycle of user interaction -> rerun -> update state -> display based on state -> wait for interaction (or force rerun) is fundamental to how this Streamlit app works.

Here's a simplified sequence diagram illustrating this flow:

```mermaid
sequenceDiagram
    participant User
    participant Browser
    participant StreamlitServer as Streamlit Server
    participant AppScript as app.py (Reruns)
    participant SessionState as st.session_state

    User->>Browser: Visits URL
    Browser->>StreamlitServer: Request Page
    StreamlitServer->>AppScript: Execute Script (Run 1)
    AppScript->>SessionState: Initialize state
    AppScript->>Browser: Render UI (Show buttons based on state)
    Browser->>User: Displays UI

    User->>Browser: Clicks Button
    Browser->>StreamlitServer: Post Interaction
    StreamlitServer->>AppScript: Execute Script (Run 2)
    AppScript->>SessionState: Read state (preserved)
    AppScript->>AppScript: Execute button handler (updates state, task queue)
    AppScript->>SessionState: Update state
    AppScript->>Browser: Render UI (Now in "RUNNING_TUTORIAL" state)
    Browser->>User: Displays UI (Shows first tutorial message)

    AppScript->>SessionState: Read state ("RUNNING_TUTORIAL")
    AppScript->>AppScript: Process task queue (loop)
    AppScript->>Browser: Render UI (Shows next messages)
    ... (continues for each task) ...
    AppScript->>SessionState: Update state ("SHOW_PRE_GAME_OPTIONS")
    AppScript->>AppScript: Call st.rerun()
    StreamlitServer->>AppScript: Execute Script (Run 3)
    AppScript->>SessionState: Read state (preserved)
    AppScript->>Browser: Render UI (Shows message history, new buttons)
    Browser->>User: Displays UI

    User->>Browser: Clicks "Start Game"
    Browser->>StreamlitServer: Post Interaction
    StreamlitServer->>AppScript: Execute Script (Run 4)
    AppScript->>SessionState: Read state
    AppScript->>AppScript: Execute start game handler (updates state)
    AppScript->>SessionState: Update state ("GAME_START_INFO")
    AppScript->>Browser: Render UI
    Browser->>User: Displays UI (Monokuma reveals role)
```

*(Note: This is a simplified view. In reality, each `st.chat_message` call also triggers a micro-update, and `st.rerun` is used strategically to force the script to re-evaluate the *main loop* state checks immediately after a significant state change like form submission or finishing a processing block.)*

## Running the Application

The project includes a `custom_script.py` file which is a simple wrapper to run the `app.py` Streamlit application. This script handles finding the `app.py` file within the package structure and launches Streamlit with specific configuration options (like port, address, and suppressing excessive logging).

```python
# custom_script.py (Simplified)
import streamlit.web.cli as stcli
import sys
import os
from pathlib import Path

def main():
    package_dir = Path(__file__).parent.absolute()
    app_path = package_dir / "app.py"

    # Read port and address from environment variables
    port = os.environ.get("STREAMLIT_SERVER_PORT", "8501")
    address = os.environ.get("STREAMLIT_SERVER_ADDRESS", "localhost")

    # Configure Streamlit command line arguments
    sys.argv = [
        "streamlit", "run", str(app_path),
        "--server.port", port,
        "--server.address", address,
        "--browser.gatherUsageStats=false",
        "--server.runOnSave=false", # Important for stability
        "--server.fileWatcherType=none", # Avoids reruns on file changes
        "--logger.level=error" # Reduce logging noise
    ]

    stcli.main() # Launches Streamlit

if __name__ == '__main__':
    main()
```

This script is the entry point when you run the project. It essentially executes `streamlit run app.py` with some helpful settings.

## Conclusion

In this chapter, we've learned that Streamlit is the web framework powering the Danganronpa simulator's user interface, defined primarily in `app.py`. We explored how Streamlit components like `st.set_page_config`, display functions (`st.markdown`, `st.chat_message`), input widgets (`st.button`, forms), and crucially, `st.session_state` work together. We also saw how the Streamlit rerun model, managed by state changes and `st.rerun`, drives the application's flow and interaction loop. While Streamlit provides the visible interface and handles user input, the actual characters, roles, and game events are managed by other parts of the system.

In the next chapter, we'll dive into how the simulator represents the participants in the killing game – the [Characters/Players](02_characters_players.md).

[Next Chapter: Characters/Players](02_characters_players.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)