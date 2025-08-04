# Chapter 11: In-Memory SQLite Database

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In our [previous chapter](10_shared_store.md), we discussed the **Shared Store** and how we use Streamlit's `st.session_state` as a central dictionary to share application state and data between different parts of our system, including PocketFlow [Nodes](09_nodes.md) and [Workflows (Flows)](08_workflows__flows_.md).

While `st.session_state` is excellent for holding general application variables and temporary data, what about the core game information that needs to be structured, easily queried, and updated throughout a single game session? Information like:

*   Who are the characters playing?
*   What secret [Role](03_roles.md) was assigned to each of them?
*   Are they currently alive or deceased?
*   What actions have characters taken throughout the game (statements, votes, decisions)?

Storing this kind of relational data efficiently in a simple dictionary (`st.session_state`) would be cumbersome. We would need complex nested structures and manual searching through lists. We need a more robust way to manage this **persistent game state** *within a single user session*.

This is where the **In-Memory SQLite Database** comes in.

## What is an In-Memory SQLite Database?

An In-Memory SQLite Database is a small, self-contained database engine that operates entirely in your computer's **Random Access Memory (RAM)**. Unlike traditional databases that store data in files on your hard drive, an in-memory database:

1.  **Exists only while the application is running:** When you close the Streamlit application, the database and all its data are gone forever.
2.  **Is very fast:** Because data is stored in RAM, reading and writing is much quicker than accessing a disk.
3.  **Uses the standard SQL language:** You interact with it using familiar SQL commands (`SELECT`, `INSERT`, `UPDATE`, `DELETE`).
4.  **Is file-less:** There are no database files created on your system.

Think of it like a temporary, highly organized spreadsheet that lives only in your computer's active workspace. You can add rows, update cells, and filter/sort data using powerful commands (SQL), but when you close the spreadsheet program, it's wiped clean.

## The Need: Structured, Queryable Game State

In our Danganronpa simulator, we need to track the game's state in a way that allows for easy lookups and updates based on relationships between data points. For example:

*   "Give me the names and roles of all players who are currently alive." (Requires joining or filtering based on `is_alive` status and `role`).
*   "What was the target chosen by the Blackened on Day 2?" (Requires filtering actions by `day`, `phase`, `actor_name`, and `action_type`).
*   "Update the status of Character X to dead." (Requires updating a specific row).

An in-memory SQLite database is perfect for this:

*   It provides a **structured way** to store related data (characters, roles, actions) in different tables.
*   It allows for **efficient querying** using SQL, making it easy for the [Game Simulation Engine](05_game_simulation_engine.md) and [Nodes](09_nodes.md) to retrieve the exact information they need.
*   Since each game session is independent and temporary (tied to the Streamlit session), an **in-memory database is sufficient**; we don't need the data to persist between application runs or user sessions.
*   It's **lightweight** and easy to integrate into a Python application using the built-in `sqlite3` library.

The database becomes the central source of truth for the dynamic game state throughout a single playthrough.

## Database Schema: `roles` and `actions` Tables

Based on the [App Design Document](docs/design.md#6-database-schema-in-memory-sqlite), our in-memory database contains two main tables to store the core game state:

1.  **`roles` Table:**
    *   Purpose: Stores information about each character participating in the current game instance.
    *   Columns:
        *   `id` (INTEGER, PRIMARY KEY): Represents the character's position in the *initial shuffled order* (1-based). Useful for turn order.
        *   `name` (TEXT, UNIQUE): The character's unique name.
        *   `role` (TEXT): The secret role assigned ('Blackened', 'Truth-Seeker', 'Guardian', 'Student').
        *   `is_alive` (BOOLEAN): `1` if the character is alive, `0` if deceased.

    ```sql
    -- Simplified SQL CREATE TABLE statement for 'roles'
    CREATE TABLE roles (
        id INTEGER PRIMARY KEY,
        name TEXT UNIQUE,
        role TEXT,
        is_alive BOOLEAN
    );
    ```

2.  **`actions` Table:**
    *   Purpose: Logs a chronological history of significant events and character actions throughout the game. This log is crucial context for [AI Agents / Characters](06_ai_agents___characters.md) and the [Game Simulation Engine](05_game_simulation_engine.md).
    *   Columns:
        *   `id` (INTEGER, PRIMARY KEY, AUTOINCREMENT): A unique identifier for each action entry.
        *   `day` (INTEGER): The game day/round when the action occurred.
        *   `phase` (TEXT): The game state/phase (e.g., 'CLASS_TRIAL_DISCUSSION', 'NIGHT_PHASE_BLACKENED_VOTE').
        *   `actor_name` (TEXT): The character performing the action (or 'Monokuma').
        *   `action_type` (TEXT): What kind of action ('statement', 'vote', 'kill', 'thinking', etc.).
        *   `content` (TEXT, NULLABLE): Details like dialogue text or thinking process.
        *   `target_name` (TEXT, NULLABLE): The character targeted by the action (if any).
        *   `emotion` (TEXT, NULLABLE): Emotional state for statements.

    ```sql
    -- Simplified SQL CREATE TABLE statement for 'actions'
    CREATE TABLE actions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day INTEGER,
        phase TEXT,
        actor_name TEXT,
        action_type TEXT,
        content TEXT,
        target_name TEXT,
        emotion TEXT
    );
    ```

These two tables, linked implicitly by the `name` column (character name), provide a structured record of the entire game's progress.

## How it's Used: Initialization

The in-memory database is created and initialized once when the Streamlit application starts for a new user session. This happens within the `init_db()` function, which is called during the [Shared Store](10_shared_store.md) initialization in `app.py`.

```python
# Simplified snippet from app.py -> Session State Initialization

if 'current_state' not in st.session_state:
    # ... other initializations ...
    # Initialize the database and store the connection in session state
    st.session_state.db_conn = init_db()
    # ... rest of initializations ...
```

The `init_db()` function (found in `utils/db.py`) handles connecting to the in-memory database and creating the necessary tables.

```python
# Simplified snippet from utils/db.py -> init_db()

import sqlite3

def init_db():
    """Initializes the in-memory SQLite database and creates tables."""
    # Connect to an in-memory database
    # The ':memory:' string tells sqlite3 to create the database in RAM
    conn = sqlite3.connect(':memory:')
    cursor = conn.cursor()

    # Create the 'roles' table
    cursor.execute("""
        CREATE TABLE roles (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE,
            role TEXT,
            is_alive BOOLEAN
        )
    """)

    # Create the 'actions' table
    cursor.execute("""
        CREATE TABLE actions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day INTEGER,
            phase TEXT,
            actor_name TEXT,
            action_type TEXT,
            content TEXT,
            target_name TEXT,
            emotion TEXT
        )
    """)

    conn.commit() # Save the table structure changes
    print("In-memory database initialized with roles and actions tables.") # Debug print
    return conn # Return the connection object
```
*Explanation:* The `init_db()` function establishes a connection to the `:memory:` database using `sqlite3.connect()`. It then obtains a `cursor` object, which is used to execute SQL commands. `CREATE TABLE` statements are executed to define the structure of the `roles` and `actions` tables. `conn.commit()` saves these structural changes. Finally, the `conn` (connection) object is returned. This connection object is then stored in `st.session_state.db_conn`, making the database accessible throughout the application via the [Shared Store](10_shared_store.md).

## How it's Used: Storing Data

Data is inserted into the database at various points in the game:

*   **Game Setup:** When the game starts, characters' assigned roles and initial status (`is_alive = True`) are inserted into the `roles` table.

    ```python
    # Simplified snippet from game setup logic (e.g., in app.py or a setup utility)

    db_conn = st.session_state.db_conn # Get connection from Shared Store
    cursor = db_conn.cursor()

    # Assume character_list and assigned_roles_map are determined previously
    # e.g., character_list = ["Shuichi", "Kaede", ...], assigned_roles_map = {"Shuichi": "Truth-Seeker", ...}

    for i, name in enumerate(character_list):
        role = assigned_roles_map.get(name, "Student")
        player_order = i + 1
        # Insert into the roles table
        cursor.execute(
            "INSERT INTO roles (id, name, role, is_alive) VALUES (?, ?, ?, ?)",
            (player_order, name, role, True) # Initially all are alive (True is 1 in SQLite BOOLEAN)
        )

    db_conn.commit() # Save the inserts
    print("Initial roles saved to database.")
    ```
    *Explanation:* This loop iterates through the characters, retrieves their assigned role, and executes an `INSERT` SQL statement for each, storing their initial game state in the `roles` table. `db_conn.commit()` is essential to make the changes permanent within the database.

*   **Character Actions & Game Events:** When an [AI Agent / Character](06_ai_agents___characters.md) takes a turn or the [Game Simulation Engine](05_game_simulation_engine.md) resolves an event, details are logged into the `actions` table. This happens primarily in the `post_async` method of the `DecisionNode` ([Nodes](09_nodes.md)) and within the state logic blocks in `app.py`.

    ```python
    # Simplified snippet from DecisionNode.post_async

    db_conn = shared.get("db_conn") # Get connection from Shared Store
    cursor = db_conn.cursor()

    # Assume character_name, current_day, current_phase, thinking, talking etc. are available

    # Log the thinking process
    cursor.execute(
        """INSERT INTO actions (day, phase, actor_name, action_type, content)
           VALUES (?, ?, ?, ?, ?)""",
        (current_day, current_phase, character_name, 'thinking', thinking)
    )

    # Log the character's statement (if applicable)
    if talking:
        cursor.execute(
            """INSERT INTO actions (day, phase, actor_name, action_type, content, emotion)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (current_day, current_phase, character_name, 'statement', talking, emotion)
        )

    db_conn.commit() # Save the inserts
    print(f"Logged thinking and statement for {character_name}.")
    ```
    *Explanation:* The `post_async` method gets the database connection from the `shared` dictionary. It then executes `INSERT` statements to add rows to the `actions` table, capturing the character's thinking process and public statement (or vote/decision target) along with the relevant day and phase. `db_conn.commit()` saves these action logs.

## How it's Used: Querying Data

Reading data from the database is fundamental for the simulation logic and AI agents.

*   **Getting Character Info:** Logic needs to know who is alive, their roles, etc.

    ```python
    # Example: Get all living Blackened players (used in Night Phase logic)
    db_conn = st.session_state.db_conn # Get connection from Shared Store
    cursor = db_conn.cursor()
    cursor.execute("SELECT name FROM roles WHERE role = 'Blackened' AND is_alive = 1 ORDER BY id")
    living_blackened_names = [row[0] for row in cursor.fetchall()]
    print(f"Living Blackened: {living_blackened_names}") # Example output: ['Kaede Akamatsu', 'Kokichi Oma']
    ```
    *Explanation:* This query selects the `name` column from the `roles` table, filtering for rows where `role` is 'Blackened' and `is_alive` is `1` (True). `cursor.fetchall()` retrieves all matching rows, and a list comprehension extracts just the names.

*   **Retrieving Action History:** [Nodes](09_nodes.md) need past actions as context for the LLM.

    ```python
    # Example: Get recent statements for Class Trial Discussion context
    db_conn = shared.get("db_conn") # Get connection from Shared Store (inside a Node/Flow)
    cursor = db_conn.cursor()
    # Query actions from the current trial day, ordered chronologically
    cursor.execute(
        """SELECT actor_name, content, emotion FROM actions
           WHERE day = ? AND phase = ? AND action_type = 'statement'
           ORDER BY id ASC""",
        (current_day, 'CLASS_TRIAL_DISCUSSION')
    )
    statements = cursor.fetchall()
    # statements would be a list of tuples like [('Shuichi', 'My thoughts...', 'thinking'), ('Kaede', 'I suspect...', 'normal'), ...]
    print(f"Statements from trial: {statements}")
    ```
    *Explanation:* This query fetches the `actor_name`, `content`, and `emotion` for all rows in the `actions` table matching the current `day`, the 'CLASS_TRIAL_DISCUSSION' `phase`, and the 'statement' `action_type`, ordered by the action `id` to maintain chronology. The results are used to build the history string for the LLM prompt.

## How it's Used: Updating Data

The database is updated when a character's state changes, most notably when they are eliminated.

*   **Updating Player Status:** When a character is killed at night or executed in a trial, their `is_alive` status is set to `0` (False) in the `roles` table. This happens within the [Game Simulation Engine](05_game_simulation_engine.md) logic in `app.py`.

    ```python
    # Simplified snippet from MORNING_ANNOUNCEMENT or EXECUTION_REVEAL logic

    db_conn = st.session_state.db_conn # Get connection from Shared Store
    cursor = db_conn.cursor()

    # Assume victim_name or player_to_expel is determined

    # Update the is_alive status for the eliminated character
    cursor.execute(
        "UPDATE roles SET is_alive = ? WHERE name = ?",
        (False, victim_name) # Setting is_alive to False (0)
    )
    db_conn.commit() # Save the update
    print(f"Updated status of {victim_name} to deceased.")
    ```
    *Explanation:* This `UPDATE` SQL statement modifies the `is_alive` column in the `roles` table, setting it to `False` (`0` in SQLite) for the row where the `name` matches the `victim_name`. `db_conn.commit()` applies the change. Subsequent queries for living players will exclude this character.

## Internal Implementation (Simplified)

Under the hood, Python's standard library `sqlite3` module provides the interface to work with SQLite databases.

1.  `sqlite3.connect(':memory:')`: This function establishes a connection to a new, empty database that exists only in RAM.
2.  `conn.cursor()`: Connection objects provide a `cursor`. The cursor is like a pointer that you use to execute SQL commands and fetch results.
3.  `cursor.execute(sql_query, params)`: This is the main method for running SQL. You can use placeholders (`?`) in your SQL query and provide the actual values as a tuple in the second argument. This is the **recommended and safe way** to pass values, as it prevents SQL injection vulnerabilities.
4.  `conn.commit()`: Changes you make (like `INSERT`, `UPDATE`, `DELETE`, `CREATE TABLE`) are not saved permanently until you call `commit()`.
5.  `cursor.fetchone()`: Retrieves the next single row from the results of a `SELECT` query.
6.  `cursor.fetchall()`: Retrieves all remaining rows from the results of a `SELECT` query as a list of tuples.

The `sqlite3` module handles the interaction with the underlying SQLite C library. The "in-memory" aspect is handled by the library itself when you specify `:memory:` as the database name.

## Diagram: Database Interaction via Shared Store

Here's how the in-memory database fits into the overall flow, accessed via the Shared Store:

```mermaid
sequenceDiagram
    participant AppLogic as App Logic (app.py)
    participant SharedStore as Shared Store (st.session_state)
    participant Database as In-Memory SQLite DB
    participant PocketFlow as PocketFlow Flow/Node

    AppLogic->>Database: init_db() (Connect to :memory:)
    Database-->>AppLogic: Return connection object
    AppLogic->>SharedStore: Store connection object (db_conn)
    AppLogic->>AppLogic: (Game Setup Logic)
    AppLogic->>SharedStore: Get connection object
    SharedStore-->>AppLogic: db_conn_obj
    AppLogic->>Database: Use db_conn_obj to INSERT initial roles
    Database-->>AppLogic: Confirmation

    AppLogic->>PocketFlow: Run Flow (pass shared=st.session_state)
    PocketFlow->>SharedStore: Get connection object
    SharedStore-->>PocketFlow: db_conn_obj
    PocketFlow->>Database: Use db_conn_obj to QUERY game state (e.g., living players, history)
    Database-->>PocketFlow: Query results
    PocketFlow->>PocketFlow: (Process/LLM Call)
    PocketFlow->>SharedStore: Get connection object
    SharedStore-->>PocketFlow: db_conn_obj
    PocketFlow->>Database: Use db_conn_obj to INSERT action logs / UPDATE status
    Database-->>PocketFlow: Confirmation
    PocketFlow-->>AppLogic: Flow/Node complete

    AppLogic->>SharedStore: Get connection object
    SharedStore-->>AppLogic: db_conn_obj
    AppLogic->>Database: Use db_conn_obj for Game Logic (e.g., tally votes, check win conditions)
    Database-->>AppLogic: Results/Status
    AppLogic->>Database: Use db_conn_obj to UPDATE status / INSERT outcome logs
    Database-->>AppLogic: Confirmation
```
*Explanation:* The diagram shows the `AppLogic` initializing the `Database` and storing the returned `db_conn` object in the `SharedStore`. Both `AppLogic` itself (for setup and game engine logic) and `PocketFlow` elements ([Nodes](09_nodes.md) and [Workflows (Flows)](08_workflows__flows_.md)) retrieve this `db_conn` object *from the Shared Store* whenever they need to interact with the database (query, insert, update). This reinforces the idea that the database is a resource managed *via* the Shared Store.

## Connection to the Shared Store

As highlighted repeatedly, the `db_conn` object is a key element stored within our [Shared Store](10_shared_store.md) (`st.session_state`). This is crucial because:

*   **Accessibility:** Any part of the application that receives the `st.session_state` dictionary (which includes all PocketFlow Nodes and Flows via their `shared` argument) can access the database.
*   **Persistence (within session):** The connection object itself persists across Streamlit reruns because it's in `st.session_state`. This means the connection to the *same* in-memory database instance is maintained throughout the user's session.

The in-memory database provides the structured storage for the core game state, and the Shared Store (specifically `st.session_state`) provides the mechanism for all components to access and modify that state via the database connection.

## Conclusion

The In-Memory SQLite Database is a fundamental component of the Danganronpa simulator, providing a structured, queryable, and efficient way to store the dynamic game state – character roles, living status, and the complete history of actions – within a single user session. Initialized once at startup and accessed throughout the application via the database connection stored in the [Shared Store](10_shared_store.md) (`st.session_state`), it serves as the central source of truth that enables the [Game Simulation Engine](05_game_simulation_engine.md) and [AI Agents / Characters](06_ai_agents___characters.md) ([Nodes](09_nodes.md) orchestrated by [Workflows (Flows)](08_workflows__flows_.md)) to function correctly.

In the next chapter, we will look at [Utility Function](12_utility_function.md), exploring how smaller, reusable pieces of logic are encapsulated to support the main components like the Game Simulation Engine and Nodes.

[Next Chapter: Utility Function](12_utility_function.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)