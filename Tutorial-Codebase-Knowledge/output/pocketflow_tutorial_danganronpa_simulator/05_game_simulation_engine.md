# Chapter 5: Game Simulation Engine

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In the [previous chapter](04_state_machine.md), we explored the **State Machine**, the mechanism that structures the game's flow by defining distinct phases and managing transitions between them. The State Machine provides the *when* and the *what's next* of the game's progression.

But what about the *how*? How does the game actually *run* within each phase? Who gets killed? Who is protected? Who wins the trial? This is where the **Game Simulation Engine** comes in.

## What is the Game Simulation Engine?

The Game Simulation Engine is the core logic component that embodies the rules and mechanics of the Danganronpa killing game. It's the part of the application that takes the current game state, processes actions taken by the characters (both AI and potentially the human player), determines the outcomes according to the game rules, and updates the state accordingly.

Think of the State Machine as the director of a play, calling out which scene is next. The Game Simulation Engine is the script and the stagehands for that scene – it dictates what happens within the scene, resolves any conflicts, and sets the stage for the next one.

Its primary responsibility is to execute the rules outlined in the [App Design Document](docs/design.md#3-game-mechanics), such as:

*   Resolving the Night Phase actions (Blackened kill attempt vs. Guardian protection, Truth-Seeker investigation result).
*   Managing the turn order during the Class Trial discussion.
*   Tallying votes during both the Night Phase (for Blackened victims) and the Class Trial (for the accused).
*   Determining if an execution occurs based on the Class Trial vote outcome.
*   Updating the `is_alive` status of characters in the database.
*   Checking the win conditions for the Hope and Despair teams.

## Where is the Engine?

Unlike a single dedicated "Engine" class, the Game Simulation Engine logic in this project is distributed across various functions and code blocks within the main `app.py` file, specifically within the `elif` blocks corresponding to the different game states. It's the code that runs *when* the State Machine enters a particular phase.

For example, the logic for resolving the night's events – checking if a kill happened and who the victim is – resides within the `MORNING_ANNOUNCEMENT` state block in `app.py`. The logic for tallying Class Trial votes and determining if someone is executed is within the `EXECUTION_REVEAL` state block.

## How it Works: A Look at Key Engine Logic

Let's examine simplified snippets to understand how the Engine logic operates within the State Machine's flow.

### Resolving Night Actions (`MORNING_ANNOUNCEMENT` State)

When the State Machine transitions to `MORNING_ANNOUNCEMENT`, the Engine logic for this phase runs. It needs to know:
1.  Who the Blackened attempted to kill (if anyone).
2.  Who the Guardian attempted to protect (if anyone).

This information was logged in the [In-Memory SQLite Database](11_in_memory_sqlite_database.md) by the [AI Agents / Characters](06_ai_agents___characters.md) (or the user) during their respective night phases. The Engine queries the database to retrieve these crucial pieces of data.

```python
# Simplified snippet from app.py -> MORNING_ANNOUNCEMENT state

# --- Determine Final Blackened Target (Retrieve from DB) ---
# Query the database for the chosen target for the current day's Blackened decision
final_blackened_target = None
cursor.execute(
    """SELECT target_name FROM actions
    WHERE day = ? AND phase = ? AND action_type = 'blackened_decision_final'
    ORDER BY id DESC LIMIT 1""",
    (current_day, 'NIGHT_PHASE_BLACKENED_VOTE_REVEAL') # Query the phase where the final decision was logged
)
result = cursor.fetchone()
if result:
    final_blackened_target = result[0]

# --- Get Guardian Protection Target ---
protected_target = None
cursor.execute(
    """SELECT target_name FROM actions
    WHERE day = ? AND phase = ? AND action_type = 'guardian_decision' AND target_name IS NOT NULL
    ORDER BY id DESC LIMIT 1""",
    (current_day, 'NIGHT_PHASE_GUARDIAN') # Query the phase where the Guardian decision was logged
)
protection_result = cursor.fetchone()
if protection_result:
    protected_target = protection_result[0]
```
*Explanation:* These queries fetch the outcome of the Blackened vote and the Guardian's protection decision from the `actions` table for the current `current_day`.

Next, the Engine applies the game rule: if the target chosen by the Blackened is *not* the same as the target protected by the Guardian, the kill is successful.

```python
# Simplified snippet from app.py -> MORNING_ANNOUNCEMENT state

# --- Resolve Kill Attempt ---
victim_name = None
kill_successful = False
victim_role = None # Store the victim's role

if final_blackened_target: # Check if *any* target was chosen by Blackened
    if final_blackened_target != protected_target:
        # Kill successful! The target was chosen and NOT protected
        victim_name = final_blackened_target
        kill_successful = True

        # Get victim's role BEFORE updating status (for announcement)
        cursor.execute("SELECT role FROM roles WHERE name = ?", (victim_name,))
        role_result = cursor.fetchone()
        if role_result:
            victim_role = role_result[0]

        # Update victim's status in the database
        cursor.execute("UPDATE roles SET is_alive = ? WHERE name = ?", (False, victim_name))
        conn.commit() # Save the state change!

        # Log the outcome action (kill)
        action_to_log = "kill"
        target_for_log = victim_name
        content_for_log = f"Victim Role: {victim_role}"
    else:
        # Target was protected! No kill happened.
        kill_successful = False
        action_to_log = "safe_night"
        target_for_log = None
        content_for_log = None
else:
    # No one was targeted by the Blackened (e.g., they all abstained or no Blackened alive)
    kill_successful = False
    action_to_log = "safe_night"
    target_for_log = None
    content_for_log = None

# Log the final night outcome action (Monokuma's announcement)
cursor.execute(
    """INSERT INTO actions (day, phase, actor_name, action_type, target_name, content)
    VALUES (?, ?, ?, ?, ?, ?)""",
    (current_day, current_phase, "Monokuma", action_to_log, target_for_log, content_for_log)
)
conn.commit()

# Display announcement message based on kill_successful...
# ... (display logic omitted for brevity, see app.py)
```
*Explanation:* This code block implements the core night resolution logic. It checks the condition `final_blackened_target != protected_target`. If true, it identifies the victim, queries their role, updates their `is_alive` status in the `roles` table, and logs the `kill` action. If false or no target was chosen, it logs a `safe_night` action. Monokuma's announcement message logic then uses `kill_successful` and `victim_name`/`victim_role` to display the appropriate outcome to the user.

### Tallying Votes (`EXECUTION_REVEAL` State)

During the `EXECUTION_REVEAL` state (following the Class Trial vote), the Engine needs to collect all the votes cast by living players, determine who received the most votes, and resolve the outcome (execution or no execution).

```python
# Simplified snippet from app.py -> EXECUTION_REVEAL state

# --- Retrieve the Final Voted Player ---
# Query the database for all individual votes cast during the trial phase
vote_query = """SELECT actor_name, target_name FROM actions
               WHERE day = ? AND phase = ? AND action_type = 'vote'
               ORDER BY actor_name """
cursor.execute(vote_query, (current_day, 'CLASS_TRIAL_VOTE')) # Query the phase where votes were logged
individual_class_votes = cursor.fetchall()

# Tally votes using the dedicated utility function
# The tally_votes function implements the logic for plurality and tie-breaking
player_to_expel = tally_votes(individual_class_votes, tie_break_strategy='none') # Use 'none' for trial ties

# Log the final vote outcome (even if None for no one expelled)
cursor.execute(
    """INSERT INTO actions (day, phase, actor_name, action_type, target_name)
    VALUES (?, ?, ?, ?, ?)""",
    (current_day, execution_phase, "Monokuma", "class_trial_vote_final", player_to_expel)
)
conn.commit()

# Display Monokuma Vote Summary...
# ... (formatting and display logic omitted for brevity, see app.py)
```
*Explanation:* The Engine queries all `vote` actions from the `actions` table for the current trial day. It then calls the `tally_votes` utility function (which is part of the Engine's toolkit) to process these votes and determine the `player_to_expel`. This outcome is then logged.

If a player was chosen for expulsion, the Engine proceeds to implement the execution:

```python
# Simplified snippet from app.py -> EXECUTION_REVEAL state

# --- Resolve Execution and Reveal Role ---
player_role = "Unknown"
execution_occurred = False

if player_to_expel:
    # A player was chosen - proceed with execution logic
    cursor.execute("SELECT role FROM roles WHERE name = ?", (player_to_expel,))
    role_result = cursor.fetchone()

    if role_result: # Only proceed if player was found (should always be true if player_to_expel is not None)
        player_role = role_result[0]
        execution_occurred = True # Execution will happen

        # Update the expelled player's status in the database
        cursor.execute("UPDATE roles SET is_alive = ? WHERE name = ?", (False, player_to_expel))
        conn.commit() # Save the state change!

        # Log the execution action
        log_content = f"Executed: {player_to_expel}, Role: {player_role}"
        cursor.execute(
            """INSERT INTO actions (day, phase, actor_name, action_type, target_name, content)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (current_day, execution_phase, "Monokuma", "execution", player_to_expel, log_content)
        )
        conn.commit()

        # Display execution message...
        # ... (display logic omitted for brevity, see app.py)

if not execution_occurred: # Covers both no one chosen and player wasn't found
    # Log that no execution occurred (if player_to_expel was None initially)
    if player_to_expel is None:
        cursor.execute(
            """INSERT INTO actions (day, phase, actor_name, action_type)
            VALUES (?, ?, ?, ?)""",
            (current_day, execution_phase, "Monokuma", "no_execution")
        )
        conn.commit()
    # Display message for no execution...
    # ... (display logic omitted for brevity, see app.py)
```
*Explanation:* If `player_to_expel` is not None, the Engine queries the player's role, updates their `is_alive` status in the `roles` table, logs the `execution` action, and the UI displays the execution message and role reveal. If `player_to_expel` is None (due to a tie or only Abstain votes), the Engine logs `no_execution`.

### Checking Win Conditions

After resolving the night actions in `MORNING_ANNOUNCEMENT` or the trial outcome in `EXECUTION_REVEAL`, the Engine checks if either the Hope or Despair team has met their win condition.

```python
# Simplified snippet from app.py -> MORNING_ANNOUNCEMENT or EXECUTION_REVEAL states

# --- Check Win Conditions ---
# Query the database for counts of living players by role
cursor.execute("SELECT COUNT(*) FROM roles WHERE role = 'Blackened' AND is_alive = 1")
living_blackened_count = cursor.fetchone()[0]
cursor.execute("SELECT COUNT(*) FROM roles WHERE role != 'Blackened' AND is_alive = 1")
living_others_count = cursor.fetchone()[0]

next_state = None
if living_blackened_count == 0:
    # Hope Team wins if all Blackened are eliminated
    next_state = "GAME_OVER_HOPE"
elif living_blackened_count >= living_others_count:
    # Despair Team wins if Blackened count is >= others count
    next_state = "GAME_OVER_DESPAIR"
else:
    # Game continues
    st.session_state.current_phase_actors = None # Reset actors list for next phase
    # Determine the next phase based on the current state (e.g., Trial after Morning, Night after Execution)
    if st.session_state.current_state == "MORNING_ANNOUNCEMENT":
         next_state = "CLASS_TRIAL_DISCUSSION"
    elif st.session_state.current_state == "EXECUTION_REVEAL":
         next_state = "NIGHT_PHASE_BLACKENED_DISCUSSION"
    # ... other transitions ...

# Transition to the next state
st.session_state.current_state = next_state
```
*Explanation:* This code queries the `roles` table to get the counts of living Blackened and other players. It then applies the win condition rules: Hope wins if `living_blackened_count` is 0, Despair wins if `living_blackened_count` is greater than or equal to `living_others_count`. If neither condition is met, the game continues, and the State Machine is transitioned to the appropriate next phase (Trial after a Morning Announcement, Night after an Execution).

### Role of `tally_votes` Utility

The `tally_votes` function mentioned above is a perfect example of a utility function that is part of the Engine's toolkit but kept separate for reusability and clarity. It takes a list of individual votes (who voted for whom) and implements the specific Danganronpa voting rules (plurality wins, ties mean no expulsion in trials, random tie-break for Blackened votes).

```python
# Simplified snippet from app.py -> tally_votes function

from collections import Counter

def tally_votes(individual_votes, tie_break_strategy='none'):
    """Tally votes based on plurality, handling Abstain and tie-breaking."""
    if not individual_votes:
        return None

    # Count votes for each target, including None (Abstain)
    vote_counts = Counter(target for _, target in individual_votes)

    # Find the maximum vote count
    max_votes = 0
    for count in vote_counts.values():
        if count > max_votes:
            max_votes = count

    # Find all targets (including None) that received the maximum votes
    winners = [target for target, count in vote_counts.items() if count == max_votes]

    # --- Determine Outcome ---
    if None in winners:
        # Abstain received the highest votes (or tied), so no winner/target
        return None
    elif len(winners) == 1:
        # Exactly one non-abstain target received the most votes
        return winners[0]
    elif len(winners) > 1:
        # Tie between multiple non-abstain targets
        if tie_break_strategy == 'random':
            import random # Import random here if not globally available
            return random.choice(winners) # Randomly pick one of the tied winners
        else: # Default or 'none' strategy
            return None # Tie means no winner
    else:
        return None # Should not happen
```
*Explanation:* This function takes the raw vote data, counts occurrences, identifies the target(s) with the highest count, and applies the tie-breaking rule based on the `tie_break_strategy` parameter. It returns the name of the winning target or `None`.

## Engine Interaction Diagram

Here's how the Game Simulation Engine logic fits into the overall flow orchestrated by the State Machine:

```mermaid
sequenceDiagram
    participant GameState as Game State Machine (app.py)
    participant GameEngine as Game Simulation Engine Logic (in app.py)
    participant Database as In-Memory SQLite DB
    participant AIWorkflow as AI Workflows (Flow/Nodes)

    GameState->>GameEngine: Enter State (e.g., MORNING_ANNOUNCEMENT)
    GameEngine->>Database: Query Game State (e.g., Blackened Target, Guardian Target)
    Database-->>GameEngine: Game State Data
    GameEngine->>GameEngine: Apply Game Rules (e.g., Resolve Kill vs Protect)
    GameEngine->>Database: Update Game State (e.g., Set is_alive=False for victim)
    Database-->>GameEngine: Confirmation
    GameEngine->>Database: Log Outcomes (e.g., Kill, Safe Night)
    Database-->>GameEngine: Confirmation
    GameEngine->>Database: Query Living Counts (for Win Condition)
    Database-->>GameEngine: Counts
    GameEngine->>GameEngine: Check Win Condition

    alt If Game Continues
        GameEngine->>GameState: Transition to Next State (e.g., CLASS_TRIAL_DISCUSSION)
        GameState->>AIWorkflow: Trigger AI Workflow (e.g., DecisionNode for next speaker)
        AIWorkflow-->>GameState: Workflow Complete (Actions logged by Node to DB)
        GameState->>GameEngine: Enter State (e.g., CLASS_TRIAL_VOTE)
        GameEngine->>Database: Query Actions (e.g., Individual Votes)
        Database-->>GameEngine: Actions Data
        GameEngine->>GameEngine: Apply Game Rules (e.g., Tally Votes)
        GameEngine->>Database: Update/Log Outcomes (e.g., Expelled Player, Execution)
        Database-->>GameEngine: Confirmation
        GameEngine->>Database: Query Living Counts (for Win Condition)
        Database-->>GameEngine: Counts
        GameEngine->>GameEngine: Check Win Condition
        GameEngine->>GameState: Transition to Next State (e.g., EXECUTION_REVEAL -> NIGHT_PHASE_BLACKENED_DISCUSSION)
    else If Game Ends
        GameEngine->>GameState: Transition to Game Over State (HOPE/DESPAIR)
    end

```
*Explanation:* The diagram shows that the State Machine triggers the Engine's logic for a specific phase. The Engine interacts heavily with the Database to read the current state and write the results of its rule application. It also relies on AI Workflows (which we'll cover next) to generate the *actions* that it then processes and resolves. Finally, the Engine's outcome determines the *next* state the State Machine will transition to.

## Conclusion

The Game Simulation Engine is the rule-enforcing heart of the simulator. While the [State Machine](04_state_machine.md) manages the flow, the Engine, implemented within the state-specific logic blocks of `app.py` and supported by utilities like `tally_votes`, performs the crucial tasks of resolving game events, applying rules, updating the central [In-Memory SQLite Database](11_in_memory_sqlite_database.md), and determining win/loss conditions. Understanding the Engine is key to seeing how the game's narrative is shaped by the interplay of rules and character actions.

Speaking of character actions, in the next chapter, we will delve into the [AI Agents / Characters](06_ai_agents___characters.md) and how they generate the statements, decisions, and votes that the Game Simulation Engine then processes.

[Next Chapter: AI Agents / Characters](06_ai_agents___characters.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)