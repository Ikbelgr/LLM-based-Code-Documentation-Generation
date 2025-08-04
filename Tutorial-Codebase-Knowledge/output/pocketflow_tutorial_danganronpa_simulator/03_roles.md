# Chapter 3: Roles

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In the [previous chapter](02_characters_players.md), we learned about the individual **Characters** who participate in the game and how their basic presence and status (alive/dead) are managed in the database. But what makes each character unique in their behavior, goals, and knowledge within the twisted world of the Killing School Semester?

This is where the concept of **Roles** comes in. Simply having characters isn't enough for a social deduction game; you need asymmetry, secrets, and conflicting objectives to drive the drama and mystery. Roles provide this crucial layer of complexity.

## What are Roles?

Roles are specific identities secretly assigned to each character at the start of the game. They are more than just labels; they fundamentally define:

*   **Secret Objectives:** What does this character *really* want to achieve? (e.g., The Blackened wants to kill and get away with it; the Truth-Seeker wants to find the killer).
*   **Special Knowledge:** Does this character know something others don't? (e.g., The Blackened know who their partners are; the Truth-Seeker learns a player's alignment).
*   **Night Actions:** Does this character perform a special action during the night phase? (e.g., Blackened choose a victim, Truth-Seeker investigates, Guardian protects).
*   **Behavioral Tendencies:** How might this character act during discussions or trials based on their identity? (e.g., A Blackened might try to deflect suspicion, a Truth-Seeker might push for certain evidence).

Think of roles like the hidden cards dealt in a game of Mafia or Werewolf. They dictate your allegiances and capabilities. In our simulator, the specific roles and their rules are outlined in the [App Design Document](docs/design.md) and include **Blackened**, **Truth-Seeker**, **Guardian**, and **Student**.

## Role Assignment and Storage

As touched upon in the previous chapter, roles are assigned during the initial game setup phase, specifically after the characters are loaded and their initial order is determined. This assignment follows the predefined counts for each role (e.g., 3 Blackened, 1 Truth-Seeker, etc.) and is done randomly among the participants.

The critical point is that **once assigned, a character's role is a piece of persistent game state.** It needs to be stored reliably so that the game logic and AI agents can access it throughout the entire simulation.

This is why we store the assigned roles in the `roles` table within our in-memory SQLite database. This table serves as the central registry for each character's identity and current living status.

Recall the `roles` table schema:

*   `id` (INTEGER, PRIMARY KEY): Initial shuffled order.
*   `name` (TEXT, UNIQUE): Character name.
*   `role` (TEXT): The assigned role ('Blackened', 'Truth-Seeker', 'Guardian', 'Student').
*   `is_alive` (BOOLEAN): Current status (True/False).

During the game setup (`assign_roles_and_log` function called in `app.py`), after shuffling characters and determining roles, this information is written into the database:

```python
# Simplified representation - actual logic is in app.py and utility functions

# Assume db_conn is the active SQLite connection
cursor = db_conn.cursor()

# Example character list and assigned roles (determined by logic elsewhere)
character_list = ["Shuichi Saihara", "Kaede Akamatsu", "Rantaro Amami", ...]
assigned_roles_map = {
    "Shuichi Saihara": "Truth-Seeker",
    "Kaede Akamatsu": "Blackened",
    "Rantaro Amami": "Student",
    # ... and so on for all characters
}

for i, name in enumerate(character_list):
    role = assigned_roles_map.get(name, "Student") # Get assigned role, default to Student
    player_order = i + 1 # 1-based initial order

    # Insert the character, their assigned role, and initial status into the table
    insert_sql = """
    INSERT INTO roles (id, name, role, is_alive)
    VALUES (?, ?, ?, ?)
    """
    cursor.execute(insert_sql, (player_order, name, role, True))

db_conn.commit()
print("Character roles saved to database.") # Example log
```

This ensures that the simulator always knows who is who, regardless of the current phase or how many times the Streamlit script reruns.

## Roles Driving the Simulation and AI Behavior

The assigned roles are not just static data; they are actively used by the game's core logic and the AI agents. As the [State Machine](04_state_machine.md) progresses through different phases (Night, Trial, etc.), the simulation engine needs to know which characters are eligible to act or what information is relevant to them.

The AI agents, powered by LLMs and orchestrated by [Nodes](09_nodes.md) and [Workflows (Flows)](08_workflows__flows_.md), rely heavily on their assigned role to determine their "thinking" process and their subsequent actions.

Here's how roles influence the flow:

1.  **Phase Eligibility:** The game logic queries the `roles` table to find out which characters are alive and have the specific role required for the current phase.
    *   *Example:* `NIGHT_PHASE_BLACKENED_DISCUSSION` state in `app.py` queries:
        ```sql
        SELECT name FROM roles WHERE role = 'Blackened' AND is_alive = 1 ORDER BY id
        ```
        This query retrieves the names of all currently living characters who were assigned the 'Blackened' role, ordered by their initial ID. Only these characters will participate in this phase.

2.  **Context for AI Agents:** When it's a character's turn to act (either in an iterative discussion phase or a decision phase like voting/investigating), the game logic prepares the context for their dedicated AI agent (specifically, the `DecisionNode`). This context *must* include the character's own role and potentially the roles/statuses of others (depending on the viewer mode).
    *   The `prep_async` method of the `DecisionNode` reads the character's name from its `params` and accesses the `db_conn` from the `shared` state (`st.session_state`).
    *   It queries the database:
        ```sql
        -- Get the actor's own role
        SELECT role FROM roles WHERE name = ?
        ```
        ```sql
        -- Get living players and their roles (might be filtered/masked later)
        SELECT name, role, is_alive FROM roles WHERE is_alive = 1
        ```
    *   This retrieved information (the character's identity as, say, 'Truth-Seeker') is bundled and passed to the `exec_async` method.

3.  **LLM Prompting:** Inside the `exec_async` method of the `DecisionNode`, the character's role is a crucial piece of information included in the prompt sent to the LLM. The prompt explicitly instructs the LLM to act *as* that character with their specific role and goals.
    *   *Example Prompt Snippet:* "You are **Shuichi Saihara**, a **Truth-Seeker**. Your goal is to find the Blackened and survive... Based on the discussion so far... what are your thoughts and statement? Remember you know the result of your investigation from last night (if any)."

4.  **Decision Making:** Based on their role, the AI agent makes decisions.
    *   A Blackened agent prompted during `NIGHT_PHASE_BLACKENED_VOTE` will decide who to eliminate, guided by their objective to reduce the number of non-Blackened.
    *   A Truth-Seeker agent prompted during `NIGHT_PHASE_TRUTH_SEEKER` will choose a player to investigate, likely based on suspicion or a need to confirm/deny someone's role.
    *   Agents prompted during `CLASS_TRIAL_VOTE` will decide who to vote for, based on their role's win condition and the evidence/arguments presented during the trial.

5.  **Action Logging:** The AI agent (via the `post_async` method of the `DecisionNode`) logs its generated "thinking" and "statement" or "decision" (including the `target_name` if applicable) back into the `actions` table of the database. This creates a historical record of the game that future AI agents can query.

This sequence, where the game state queries the DB for role information, passes it to AI agents, who then use it to generate actions based on their role's objectives, and finally log the results back to the DB, forms a core loop driving the simulation.

Here's a simplified sequence diagram illustrating how roles are used in this loop:

```mermaid
sequenceDiagram
    participant GameState as Game State Machine (app.py)
    participant Database as In-Memory SQLite DB
    participant AIWorkflow as AI Workflow (Flow/Nodes)
    participant DecisionNode as DecisionNode (prep/exec/post)
    participant LLM as LLM Utility

    GameState->>Database: Query living characters by Role (e.g., Blackened)
    Database-->>GameState: List of Names (e.g., ["Kaede", "Kokichi"])

    loop For Each Actor in List
        GameState->>AIWorkflow: Start Workflow for Actor
        AIWorkflow->>DecisionNode: Run Node (params={'character_name': ActorName})
        DecisionNode->>Database: Query Actor's Role & other game state (e.g., living roles)
        Database-->>DecisionNode: Role Info & Game State
        DecisionNode->>DecisionNode: Prepare Context (includes Role)
        DecisionNode->>LLM: Send Prompt (includes Role, Context)
        LLM-->>DecisionNode: LLM Output (e.g., Thinking, Statement/Decision)
        DecisionNode->>Database: Log Actions (Thinking, Statement/Decision, Target if any)
        Database-->>DecisionNode: Confirmation
        DecisionNode-->>AIWorkflow: Return Action (e.g., None)
        AIWorkflow-->>GameState: Workflow Complete for Actor
    end

    GameState->>GameState: Update State (e.g., proceed to next phase)
```

This diagram shows that the `GameState` determines *who* acts based on roles, the `DecisionNode` uses the *actor's specific role* (and others' roles/status) to prompt the LLM, and the LLM's output *reflects that role*.

## Roles and User Interaction

Finally, roles also directly impact the user experience in Player Mode. The `app.py` script checks the user character's role to determine which specific input forms or messages to display during the night phase:

*   If the user is the Blackened, the app transitions to `NIGHT_PHASE_BLACKENED_USER_INPUT` to show the input form for their "sinister plot" and later `NIGHT_PHASE_BLACKENED_VOTE_USER_INPUT` for their victim choice.
*   If the user is the Truth-Seeker, the app transitions to `NIGHT_PHASE_TRUTH_SEEKER_USER_INPUT` to show the form for selecting an investigation target.
*   If the user is the Guardian, the app transitions to `NIGHT_PHASE_GUARDIAN_USER_INPUT` to show the form for selecting a protection target.

These state transitions and UI elements are directly conditional on the user's assigned role, retrieved from the database.

## Conclusion

Roles are a fundamental concept in the Danganronpa simulator, injecting complexity, secrets, and asymmetry into the game. They are assigned during setup, stored persistently in the in-memory SQLite database, and critically, are used by the game logic to determine phase eligibility and by the AI agents as primary context for generating behavior. Understanding roles is key to understanding how the characters act and interact within the simulation.

In the next chapter, we will explore the [State Machine](04_state_machine.md), which orchestrates the flow of the game through its various phases (Night, Morning, Trial), activating roles and processing actions at the appropriate times.

[Next Chapter: State Machine](04_state_machine.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)