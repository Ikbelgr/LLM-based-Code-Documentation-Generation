# Chapter 6: AI Agents / Characters

Welcome back to the `PocketFlow-Tutorial-Danganronpa-Simulator` tutorial! In the [previous chapter](05_game_simulation_engine.md), we explored the **Game Simulation Engine**, the logic that enforces the rules of the killing game and determines outcomes like who gets killed or executed. But the Engine needs input – it needs characters to *act*.

In the twisted world of Danganronpa, characters don't just follow a script; they have personalities, secrets, and goals (driven by their [Roles](03_roles.md)). They need to observe the situation, think (or scheme!), make decisions, and communicate. How do we breathe this kind of dynamic behavior into the simulator's participants?

This is the role of the **AI Agents / Characters**.

## What are AI Agents / Characters?

In this project, an AI Agent (or simply "Agent" when referring to the AI component) represents one of the characters participating in the game. Each Agent is powered by an AI model (specifically, a Large Language Model or LLM, which we'll cover in [LLM Integration](07_llm_integration.md)) and is designed to embody the character's personality and role.

These Agents are the active decision-makers and communicators in the simulation. When it's a character's turn to act in a specific game phase, their corresponding AI Agent "wakes up," assesses the situation, and generates a response or decision. This response is then fed back into the [Game Simulation Engine](05_game_simulation_engine.md) via the [In-Memory SQLite Database](11_in_memory_sqlite_database.md).

Think of the characters ([Characters/Players](02_characters_players.md)) as the physical bodies in the game world, their [Roles](03_roles.md) as their secret identities and objectives, and the AI Agents as the *minds* controlling those bodies, driven by those roles and objectives.

## The Need for AI Agents

Without AI Agents, the simulation would be static. Characters wouldn't discuss, debate, investigate, or vote. The game needs entities capable of:

1.  **Understanding Context:** Taking in information about the current day, phase, living players, recent events, and their own role and personality.
2.  **Reasoning:** Processing the context to form opinions, suspicions, or plans based on their goals.
3.  **Generating Actions:** Producing a statement, choosing a target to investigate/protect/kill, or casting a vote.

AI Agents, powered by LLMs, are well-suited for these tasks, allowing for emergent behavior and dynamic interactions between characters.

## How AI Agents are Implemented using PocketFlow

Our AI Agents are built using the core abstractions of the PocketFlow framework:

*   **[Nodes](09_nodes.md):** The fundamental unit of work. Each character's decision-making process is primarily handled by a single type of Node: the `DecisionNode`.
*   **[Workflows (Flows)](08_workflows__flows_.md):** Orchestrate the execution of Nodes. A simple Flow can run a single `DecisionNode` for one character's turn. More complex Flows, particularly [Parallel Batch Flows](docs/core_abstraction/parallel.md), are used to run multiple `DecisionNode`s concurrently when many characters need to act in the same phase (like voting).
*   **[Shared Store](10_shared_store.md):** How Nodes/Flows access the global game state. In our case, the Streamlit `st.session_state` acts as the primary shared store, holding crucial references like the `db_conn` (the database connection).
*   **[LLM Integration](07_llm_integration.md):** How the Nodes communicate with the AI model to generate responses.

Let's dive into the `DecisionNode`, which is the heart of each character's AI.

## The `DecisionNode`: An Agent's Mind

The `DecisionNode` (found in `nodes.py`) is an [AsyncNode](docs/core_abstraction/async.md) designed to perform the decision-making process for a single character. It follows the standard PocketFlow Node lifecycle: `prep_async` -> `exec_async` -> `post_async`.

```mermaid
sequenceDiagram
    participant GameLogic as Game Logic (in app.py)
    participant DecisionNode as DecisionNode
    participant Database as In-Memory SQLite DB
    participant LLM as LLM Utility

    GameLogic->>DecisionNode: Start Node (via Flow.run_async)
    DecisionNode->>DecisionNode: prep_async()
    DecisionNode->>Database: Query Context (Role, History, etc.)
    Database-->>DecisionNode: Relevant Game State
    DecisionNode->>DecisionNode: Prepare LLM Prompt
    DecisionNode->>DecisionNode: exec_async()
    DecisionNode->>LLM: Send Prompt
    LLM-->>DecisionNode: LLM Response (YAML)
    DecisionNode->>DecisionNode: Parse & Validate Response
    DecisionNode->>DecisionNode: post_async()
    DecisionNode->>Database: Log Actions (Thinking, Statement/Decision)
    Database-->>DecisionNode: Confirmation
    DecisionNode-->>GameLogic: Node Complete
```
*Explanation:* This diagram shows the steps a single `DecisionNode` takes when triggered by the game logic. It gathers data from the database, uses it to ask the LLM for a decision/statement, and then logs the result back to the database.

Let's look at what happens in each step of the `DecisionNode`:

### 1. Gathering Context (`prep_async`)

Before the AI can make a decision, it needs information. The `prep_async` method is responsible for collecting all the relevant data from the `shared` state (specifically, the `db_conn` within `st.session_state`) and the Node's `params` (which contain the `character_name`).

```python
# Simplified snippet from nodes.py -> DecisionNode.prep_async

async def prep_async(self, shared):
    character_name = self.params.get('character_name')
    # ... (error handling for missing character_name) ...

    current_day = shared.get("current_day", 0)
    current_phase = shared.get("current_state", "UNKNOWN_STATE")
    db_conn = shared.get("db_conn")
    # ... get character_profiles, hint_text, etc. from shared ...
    user_input_for_prompt = None

    # Get user input if this is the user's character
    if character_name == shared.get("user_character_name"):
        user_input_for_prompt = shared.get("user_input")

    # Use synchronous DB operations within the async method
    cursor = db_conn.cursor()

    # Query my role
    cursor.execute("SELECT role FROM roles WHERE name = ? AND is_alive = 1", (character_name,))
    role_result = cursor.fetchone()
    my_role = role_result[0] if role_result else "Unknown"

    # Query all living players (for general context and valid targets)
    cursor.execute("SELECT id, name, role FROM roles WHERE is_alive = 1 ORDER BY id")
    living_players_tuples = cursor.fetchall()
    all_living_player_names = [name for pid, name, role in living_players_tuples]

    # Query relevant history from the actions table
    # This involves filtering based on the *character's* perspective and role
    # Example: Blackened see Blackened discussions, Truth-Seeker sees their investigation results, etc.
    # Private thoughts of others are always hidden.
    # (Filtering logic is complex and omitted here, see full nodes.py)
    cursor.execute(
        """SELECT day, phase, actor_name, action_type, content, target_name, emotion
           FROM actions
           ORDER BY id ASC""" # Example query - actual filtering is more complex
    )
    all_actions = cursor.fetchall()
    formatted_history = [] # Process all_actions to create character-specific view

    # ... logic to filter and format history based on character_name and my_role ...

    history_log_str = "\n".join(formatted_history) if formatted_history else "No game events logged yet."

    # Determine valid targets for voting/targeting phases
    valid_target_names = []
    indexed_target_list_str = "N/A"
    # ... logic to populate valid_target_names based on phase and role (e.g., Guardian exclusion) ...
    if valid_target_names:
        indexed_target_list_str = "\n0. Abstain\n" + "\n".join([f"{i+1}. {name}" for i, name in enumerate(valid_target_names)])

    # Return a dictionary containing all context needed for exec_async
    return {
        "character_name": character_name,
        "character_profile": shared.get("character_profiles", {}).get(character_name, {}),
        "my_role": my_role,
        "current_day": current_day,
        "current_phase": current_phase,
        "living_players_tuples": living_players_tuples, # Detailed living player info
        "all_living_player_names": all_living_player_names, # Simple list of names
        "valid_target_names": valid_target_names, # List of valid targets
        "indexed_target_list_str": indexed_target_list_str, # Formatted list for prompt
        "recent_history": history_log_str, # Filtered history
        "blackened_teammates": [], # Populate this if role is Blackened
        "last_guardian_target": None, # Populate this if role is Guardian
        "user_input": user_input_for_prompt, # Include user input if available
        # ... include other relevant info like game_introduction, hint_text ...
    }
```
*Explanation:* The `prep_async` method queries the database extensively to build a detailed picture of the game state *from the perspective of the character* this Agent represents. It retrieves the character's role, lists of living players, and a filtered history log. Crucially, if the user is playing this character and has provided input, that input is also included in the context dictionary returned by this method. This dictionary is passed to the next step.

### 2. Making the Decision (`exec_async`)

The `exec_async` method receives the context dictionary prepared by `prep_async`. Its main job is to formulate a detailed prompt for the LLM, send the request, and parse/validate the LLM's response.

```python
# Simplified snippet from nodes.py -> DecisionNode.exec_async

async def exec_async(self, context):
    character_name = context["character_name"]
    personality = context["character_profile"].get("personality", "")
    my_role = context["my_role"]
    current_phase = context["current_phase"]
    recent_history = context["recent_history"]
    indexed_target_list_str = context["indexed_target_list_str"]
    user_input = context["user_input"] # Get user input from context

    # Determine if it's a talking phase or a voting phase
    is_talking_phase = current_phase in ['NIGHT_PHASE_BLACKENED_DISCUSSION', 'CLASS_TRIAL_DISCUSSION', 'NIGHT_PHASE_BLACKENED_USER_INPUT', 'CLASS_TRIAL_USER_INPUT']
    is_voting_phase = current_phase in ['NIGHT_PHASE_BLACKENED_VOTE', 'NIGHT_PHASE_TRUTH_SEEKER', 'NIGHT_PHASE_GUARDIAN', 'CLASS_TRIAL_VOTE']
    requires_emotion = current_phase in ['CLASS_TRIAL_DISCUSSION', 'CLASS_TRIAL_USER_INPUT'] # Emotion needed for trial statements

    # Construct the core prompt parts
    prompt_parts = [
        f"You are acting as {character_name}.",
        f"Your personality: {personality}",
        f"Your role in this Killing Game is: {my_role}",
        # ... include other context like day, phase, team sizes, hints ...
        f"Recent History (Masked thoughts for others):\n{recent_history}",
    ]

    # Add phase-specific instructions and output format requirements
    if is_talking_phase:
        prompt_parts.append("Your Task: Formulate your internal thoughts and decide your statement.")
        # ... add speaking style examples ...
        yaml_output_instructions = "\nthinking: >\n  ...\ntalking: >\n  ..."
        if requires_emotion:
            yaml_output_instructions += "\nemotion: <normal|determined|think|worried>"

    elif is_voting_phase:
        prompt_parts.append("Your Task: Formulate your internal thoughts and choose one player to target from the list below.")
        prompt_parts.append(f"Available Targets for {current_phase}: {indexed_target_list_str}")
        yaml_output_instructions = "\nthinking: >\n  ...\nvote_target_index: <Index Number>"
    else:
         raise ValueError(f"DecisionNode exec doesn't handle phase: {current_phase}")

    # Add user input if available (wrapped in clear markers)
    if user_input:
        prompt_parts.append(f"\n### IMPORTANT USER INPUT ###\n{user_input}\n### END OF USER INPUT ###")
        prompt_parts.append("Follow the user input SERIOUSLY. Incorporate the user input into thinking, talking and emotion. However, don't mention that you were given user input.")


    # Combine everything into the final prompt
    prompt = "\n\n".join(prompt_parts) + f"\n\nOutput Format (Strictly follow this YAML format):\n```yaml\n{yaml_output_instructions}\n```\n\nNow, generate your response as {character_name}:"

    # --- Call the LLM (using the async utility function) ---
    llm_response_raw = await call_llm_async(prompt)

    # --- Parse and Validate the LLM Response ---
    # ... (logic to extract YAML from fences, parse, and validate required keys/types) ...
    # Validation ensures the output contains 'thinking' and either 'talking' or 'vote_target_index'
    # and that vote_target_index is a valid number corresponding to a valid target.
    # The parsed and validated dictionary is returned.
    parsed_output = {"thinking": "...", "talking": "...", "emotion": "...", "vote_target_index": ..., "validated_target_name": ...} # Simplified structure
    return parsed_output
```
*Explanation:* This method dynamically constructs the prompt based on the character's context and the current phase. It includes detailed instructions for the LLM, tells it what role to play, provides relevant game information, and specifies the required YAML output format. If the user is controlling this character, their input is seamlessly injected into the prompt. It then calls the asynchronous LLM utility function ([LLM Integration](07_llm_integration.md)) and validates the response to ensure it meets the expected structure before returning the parsed output dictionary.

### 3. Logging the Action (`post_async`)

The final step for the `DecisionNode` is to record the AI's decision or statement in the game history. The `post_async` method receives the validated output from `exec_async` and logs it to the `actions` table in the database.

```python
# Simplified snippet from nodes.py -> DecisionNode.post_async

async def post_async(self, shared, prep_res, exec_res):
    db_conn = shared.get("db_conn")
    character_name = prep_res["character_name"]
    current_day = shared.get("current_day", 0) # Get day from shared state
    current_phase = prep_res["current_phase"] # Get phase from prep_res
    thinking = exec_res.get("thinking", "No thinking process recorded.")

    cursor = db_conn.cursor()

    # Log the thinking process (always logged for internal view)
    # Use a mapped phase name if coming from a user input state
    logging_phase = current_phase # Simplified - actual mapping logic in nodes.py
    cursor.execute(
        """INSERT INTO actions (day, phase, actor_name, action_type, content, target_name, emotion)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (current_day, logging_phase, character_name, 'thinking', thinking, None, None)
    )
    db_conn.commit()

    # Log the primary action (statement or decision)
    action_type = None
    content = None
    target_name = None
    emotion_to_log = None

    # Determine action_type, content, target_name based on phase and exec_res
    is_talking_phase = current_phase in ['NIGHT_PHASE_BLACKENED_DISCUSSION', 'CLASS_TRIAL_DISCUSSION', 'NIGHT_PHASE_BLACKENED_USER_INPUT', 'CLASS_TRIAL_USER_INPUT']
    is_voting_phase = current_phase in ['NIGHT_PHASE_BLACKENED_VOTE', 'NIGHT_PHASE_TRUTH_SEEKER', 'NIGHT_PHASE_GUARDIAN', 'CLASS_TRIAL_VOTE']
    requires_emotion = current_phase in ['CLASS_TRIAL_DISCUSSION', 'CLASS_TRIAL_USER_INPUT']

    if is_talking_phase:
        action_type = 'statement'
        content = exec_res.get("talking", "No statement recorded.")
        if requires_emotion:
            emotion_to_log = exec_res.get("emotion", "") # Emotion validated in exec

    elif is_voting_phase:
        # validated_target_name is None if Abstain, or the target name otherwise
        action_type = {
             'NIGHT_PHASE_BLACKENED_VOTE': 'blackened_decision',
             'NIGHT_PHASE_TRUTH_SEEKER': 'truth_seeker_decision',
             'NIGHT_PHASE_GUARDIAN': 'guardian_decision',
             'CLASS_TRIAL_VOTE': 'vote',
        }.get(current_phase, 'unknown_decision')
        target_name = exec_res.get("validated_target_name") # Use the validated name or None

    # Log the primary action
    if action_type:
        cursor.execute(
            """INSERT INTO actions (day, phase, actor_name, action_type, content, target_name, emotion)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (current_day, logging_phase, character_name, action_type, content, target_name, emotion_to_log)
        )
        db_conn.commit()
    # Return None to indicate the node is complete and the flow should proceed
    return None
```
*Explanation:* This method takes the LLM's structured output and saves it to the database. It logs the character's 'thinking' and then logs the main action (either a 'statement' with content and possibly emotion, or a specific 'decision' like a vote or investigation target, including the target's name or None for Abstain). This persistent log in the database ([In-Memory SQLite Database](11_in_memory_sqlite_database.md)) becomes the historical record that future Agents will use as context.

## Orchestrating Agents with Flows

While a single `DecisionNode` handles one character's turn, game phases often involve multiple characters acting. PocketFlow [Workflows (Flows)](08_workflows__flows_.md) are used to manage this.

For phases where characters act sequentially (like the original single-speaker trial discussions), a simple Flow chaining `DecisionNode`s could be used (though in the current `app.py`, this sequential processing is handled within the main `while True` loop by iterating through a list of actors).

For phases where multiple characters act *at the same time* (like the Blackened discussion/vote, or the Class Trial vote), running `DecisionNode`s one after another would be slow. This is where [Parallel Batch Processing](16_parallel_batch_processing.md) shines.

The `create_parallel_decision_flow` function in `flow.py` defines an [AsyncParallelBatchFlow](docs/core_abstraction/parallel.md) that runs the `DecisionNode` concurrently for a list of actors.

```python
# Simplified snippet from flow.py

from pocketflow import AsyncParallelBatchFlow
from nodes import DecisionNode

class ParallelCharacterDecisionFlow(AsyncParallelBatchFlow):
    async def prep_async(self, shared: dict) -> list[dict]:
        """Identifies which characters need to act and returns a list of params."""
        # The list of actors for this phase is stored in shared state by app.py
        acting_characters = shared.get("acting_characters")
        if not acting_characters:
            return [] # No one acting this parallel turn

        # Create a list of parameter dictionaries for the batch flow
        # Each dict contains the character_name for the DecisionNode
        params_list = [{"character_name": name} for name in acting_characters]
        return params_list

def create_parallel_decision_flow() -> AsyncParallelBatchFlow:
    """Creates and returns the parallel decision flow."""
    # This flow runs the DecisionNode for each item in the batch list
    decision_node = DecisionNode(max_retries=3, wait=1)
    parallel_flow = ParallelCharacterDecisionFlow(start=decision_node)
    return parallel_flow
```
*Explanation:* The `ParallelCharacterDecisionFlow` is an `AsyncParallelBatchFlow`. Its `prep_async` method looks in the `shared` state (`st.session_state`) for a list called `acting_characters` (which the `app.py` state machine logic populates before calling this flow). It creates a list of parameter dictionaries, one for each character in that list. The `AsyncParallelBatchFlow` then takes this list and runs the `start` node (`DecisionNode`) for each character *concurrently*. This allows all Blackened to "think" and "talk" about their plan, or all living players to "think" and "vote," at roughly the same time, significantly speeding up the simulation.

The `app.py` script calls these parallel flows when needed:

```python
# Simplified snippet from app.py -> NIGHT_PHASE_BLACKENED_VOTE state

# Get list of all living Blackened players
cursor.execute("SELECT name FROM roles WHERE role = 'Blackened' AND is_alive = 1")
all_blackened_voters = [name for name, in cursor.fetchall()]

if all_blackened_voters:
    # Put the list of actors into shared state for the Parallel Flow
    st.session_state["acting_characters"] = all_blackened_voters
    # Create and run the parallel flow
    parallel_vote_flow = create_parallel_decision_flow()
    asyncio.run(parallel_vote_flow.run_async(st.session_state)) # Run concurrently
    # Clean up the temporary list from shared state
    st.session_state.pop("acting_characters", None)

# After the parallel flow finishes, the app proceeds to tally the votes (in the next state)
```
*Explanation:* Before triggering the parallel flow, the `app.py` logic queries the database to identify which characters should act in this phase (e.g., all living Blackened for the vote). It puts this list into `st.session_state.acting_characters`. It then creates and runs the `create_parallel_decision_flow`, passing the entire `st.session_state` as the `shared` state. The `ParallelCharacterDecisionFlow.prep_async` reads `acting_characters` from `shared` and sets up the parallel execution of `DecisionNode`s.

## Agentic Coding Methodology

This entire design, where humans define the high-level steps (the game states, the flow) and the AI Agents (powered by LLMs via Nodes) fill in the complex, dynamic behavior (the specific statements, the subtle reasoning, the vote targets), is an example of the [Agentic Coding Methodology](18_agentic_coding_methodology.md). The human defines the "what" and the "when" (the state machine, the flow structure), and the AI defines the "how" (the specific content and decision).

## Conclusion

AI Agents, implemented primarily as `DecisionNode`s within PocketFlow [Workflows (Flows)](08_workflows__flows_.md) (especially [Parallel Batch Flows](docs/core_abstraction/parallel.md)), are what drive the dynamic behavior of the characters in the Danganronpa simulator. They gather context from the [In-Memory SQLite Database](11_in_memory_sqlite_database.md) and their character profiles, use an LLM ([LLM Integration](07_llm_integration.md)) to generate thinking and actions based on their [Roles](03_roles.md) and personality, and log these actions back to the database for the [Game Simulation Engine](05_game_simulation_engine.md) to process. This allows the simulation to unfold with emergent character interactions.

In the next chapter, we will delve deeper into the [LLM Integration](07_llm_integration.md) itself, exploring how the simulator communicates with the AI models that power these Agents.

[Next Chapter: LLM Integration](07_llm_integration.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)