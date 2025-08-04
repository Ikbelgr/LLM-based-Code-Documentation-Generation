# Chapter 2: Characters/Players

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In our [previous chapter](01_streamlit_application.md), we explored the Streamlit application (`app.py`) and how it provides the user interface and manages the application's state using `st.session_state`. While Streamlit handles *how* information is displayed and user input is captured, it needs underlying game logic and data to simulate the Killing School Semester.

At the heart of this simulation are the participants themselves – the **Characters**, who also act as the **Players** within the game world.

## What are Characters/Players?

In the context of this simulator, Characters (or Players) are the individual entities who participate in the killing game. Think of them as the agents on the board. Each character is unique, possessing:

*   A distinct **name** (e.g., "Shuichi Saihara", "Kokichi Oma").
*   A **backstory** and **personality** (though the depth of this is managed by the AI agent logic we'll discuss later, the simulator needs to know *who* they are).
*   An assigned **role** (like Blackened, Truth-Seeker, Guardian, or Student). We'll dive deep into [Roles](03_roles.md) in the next chapter.
*   A current **status** (alive or deceased).

These characters are the active drivers of the simulation. Their actions, decisions, and interactions based on their roles and traits propel the narrative forward.

## The Need for Structured Character Data

For the simulation to run, it needs to know:
1.  Who are the characters participating in *this specific game instance*?
2.  What is their initial order (for things like speaking turns)?
3.  Crucially, what **role** has been assigned to each character?
4.  What is their current **status** (alive or dead)?

While `st.session_state` is great for managing UI state and temporary application variables, it's not ideal for storing structured, persistent game data like the list of players, their assigned roles, and their living status in a way that's easily queryable and manageable throughout the game flow.

This is where our **In-Memory SQLite Database** comes in. As outlined in the [App Design Document](docs/design.md), the database is used to store the core game state, including the definitive list of participants, their roles, and whether they are alive.

## Setting Up the Characters and Roles

The initial setup of characters and the assignment of their roles is a critical step that happens early in the application lifecycle, specifically when the user clicks the "Start Game" button in the Streamlit UI.

Here's a simplified breakdown of the process:

1.  **Load Potential Characters:** The simulator has a predefined list of potential characters. This list is loaded from external assets (which we'll cover in [Asset Management](14_asset_management.md)).
2.  **Shuffle the Order:** The list of participating characters is shuffled to determine their initial speaking order and ensure randomness in game setup. This shuffled list is stored in `st.session_state.shuffled_character_order` primarily for UI purposes (like displaying the speaking order).
3.  **Assign Roles:** Based on the game rules (e.g., 3 Blackened, 1 Truth-Seeker, etc., as seen in the [App Design Document](docs/design.md)), specific roles are assigned to characters from the shuffled list.
4.  **Store Persistent State in Database:** The character names, their assigned roles, their initial order (ID), and their living status (`is_alive = True`) are written into the `roles` table within the in-memory SQLite database. This database becomes the single source of truth for character game state.

Let's look at how this might be represented in code, simplifying the actual implementation found in `app.py` and utility functions.

```python
# Simplified representation - actual logic is in app.py and utility functions

import streamlit as st
# Assume these functions/data are loaded elsewhere
# from assets import get_character_list
# from utils.db import assign_roles_and_save_to_db, get_db_connection

def setup_game_characters():
    """Loads characters, shuffles, assigns roles, and saves to DB."""

    # Step 1: Load potential characters (simplified)
    all_characters = ["Shuichi Saihara", "Kaede Akamatsu", "Rantaro Amami",
                      "Kokichi Oma", "Kaito Momota", "Maki Harukawa",
                      "Himiko Yumeno", "Tenko Chabashira", "Gonta Gokuhara",
                      "Korekiyo Shinguji", "Kirumi Tojo", "Ryoma Hoshi"]
    print(f"Loaded {len(all_characters)} potential characters.") # Example log

    # Step 2: Shuffle the order
    import random
    shuffled_order = random.sample(all_characters, len(all_characters)) # Shuffle all for simplicity
    st.session_state.shuffled_character_order = shuffled_order
    print(f"Shuffled order: {shuffled_order}") # Example log

    # Step 3 & 4: Assign roles and save to DB (simplified)
    # In reality, role assignment logic is more complex.
    # This example just shows the DB interaction.
    db_conn = st.session_state.db_conn # Get DB connection from session state

    # Assume roles are assigned externally, e.g., by a function
    # assigned_roles = assign_roles(shuffled_order) # Not shown

    # Example assigned roles for the first few characters in shuffled_order
    example_roles = {
        shuffled_order[0]: "Blackened",
        shuffled_order[1]: "Truth-Seeker",
        shuffled_order[2]: "Guardian",
        # ... rest are Students
    }

    # Insert into the 'roles' table
    cursor = db_conn.cursor()
    for i, character_name in enumerate(shuffled_order):
        role = example_roles.get(character_name, "Student") # Default to Student
        # The 'id' column in the DB represents the initial shuffled order (1-based)
        insert_sql = """
        INSERT INTO roles (id, name, role, is_alive)
        VALUES (?, ?, ?, ?)
        """
        cursor.execute(insert_sql, (i + 1, character_name, role, True))
        print(f"Inserted {character_name} with role {role}") # Example log
    db_conn.commit()

    print("Character roles saved to database.") # Example log

# This function would be called during the initial game setup in app.py
# setup_game_characters()
```

This simplified code snippet illustrates the core idea: character names are loaded, shuffled, assigned roles (the logic for *which* role is assigned is omitted here but exists in the project), and then this crucial game state (name, role, alive status) is persisted in the `roles` table of our in-memory database.

## The `roles` Database Table

The `roles` table is central to tracking the state of each character throughout the game. Its schema is designed to hold the essential information:

*   `id` (INTEGER, PRIMARY KEY): This column stores the character's position in the *initial shuffled order*, starting from 1. This is useful for things like determining speaking order in the Class Trial.
*   `name` (TEXT, UNIQUE): The unique name of the character. This is the primary identifier for a character.
*   `role` (TEXT): The specific role assigned to the character for this game instance (e.g., 'Blackened', 'Truth-Seeker', 'Guardian', 'Student').
*   `is_alive` (BOOLEAN): A flag indicating whether the character is currently alive (`True`) or has been eliminated (`False`). This is initialized to `True` for all characters at the start.

This table is queried frequently by the game logic to determine which characters are alive, who has which role, and to update their status when they are eliminated.

## How Characters Drive the Simulation

Once the characters and their roles are set up in the database, they become the actors in the simulation. As the game state machine (which we'll explore in [State Machine](04_state_machine.md)) transitions through different phases (Night, Trial, etc.), the game simulation engine will:

1.  Query the database to find out which characters are relevant for the current phase (e.g., only living Blackened for the Night Phase discussion, all living players for the Class Trial vote).
2.  Pass information about these characters (their names, roles, history from the `actions` table, and potentially their personalities/profiles) to the AI agent logic.
3.  Receive decisions or statements back from the AI agents representing the characters.
4.  Log these actions and decisions back into the `actions` table in the database.
5.  Update the `is_alive` status in the `roles` table when a character is eliminated.

This cycle, driven by the characters' actions and status updates stored in the database, is the core of the simulation.

Here's a simple sequence diagram illustrating how the application script interacts with characters and the database during the initial setup:

```mermaid
sequenceDiagram
    participant AppScript as app.py
    participant SessionState as st.session_state
    participant CharacterData as Character List (Assets)
    participant Database as In-Memory SQLite DB

    AppScript->>CharacterData: Load initial character list
    AppScript->>AppScript: Shuffle list
    AppScript->>SessionState: Store shuffled_character_order
    AppScript->>Database: Get DB Connection (via st.session_state.db_conn)
    AppScript->>AppScript: Assign roles (logic not shown)
    AppScript->>Database: Insert characters, roles, status into 'roles' table
    Database-->>AppScript: Confirmation
    AppScript->>AppScript: Transition state to GAME_START_INFO
```

This diagram shows that the initial list comes from assets, the shuffled order is kept in `st.session_state` for UI purposes, but the crucial game state (roles, alive status) is immediately written to and managed by the database.

## Conclusion

In this chapter, we've established that Characters/Players are the fundamental participants in our Danganronpa simulator. We learned that while the Streamlit application provides the interface, the core game state about these characters – their assigned role and whether they are alive – is loaded, assigned during setup, and persistently managed within the in-memory SQLite database's `roles` table. This structured approach allows the simulation logic to easily query and update character states as the game progresses.

In the next chapter, we will delve deeper into the concept of [Roles](03_roles.md) and how the specific role assigned to a character influences their behavior and actions within the simulation.

[Next Chapter: Roles](03_roles.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)