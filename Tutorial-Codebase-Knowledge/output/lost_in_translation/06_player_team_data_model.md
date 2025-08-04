# Chapter 6: Player/Team Data Model

In [Chapter 5: Semantic Scoring](05_semantic_scoring.md), we learned how to measure the similarity between the original prompt and a player's guess, resulting in a score. But where do we keep track of these scores? How do we remember which player submitted which prompt, or made which guess, especially across multiple rounds? This chapter introduces the **Player/Team Data Model**, the backbone for organizing participant information in `Lost-in-translation`.

## Motivation: Keeping Score and History

Imagine reaching the end of a round in `Lost-in-translation`. You want to see a summary: which player submitted the original prompt, what the AI image looked like, who guessed what, and how many points each player earned. Or at the very end, you need a final scoreboard showing total points.

To achieve this, we need a consistent way to store data *specific* to each player or team. We can't just use scattered variables; we need a structured approach. Think of it like having a dedicated scorecard or profile page for every participant. This "profile" needs to hold their name, a history of their prompts, their guesses, and their scores for each round.

The **Player/Team Data Model** defines this structure, ensuring that all player-related information is organized logically and is easy to access and update throughout the game.

## Key Concepts

### 1. The Need for Structure

As the game progresses, we accumulate a lot of information: Player 1's prompt in Round 1, Player 2's guess for Player 1's prompt, Player 2's score for that guess, then Player 1's prompt in Round 2, and so on. Managing this with separate variables for each piece of data would quickly become chaotic. A defined structure makes data management predictable and scalable, especially as we add more players or rounds.

### 2. The Player/Team Profile

We conceptualize the data for each participant as a single unit or profile. In `Lost-in-translation`, this profile is represented using a Python dictionary. Each dictionary holds all the relevant information for one player or one team.

### 3. Data Fields

What information does each profile need? Our model uses the following key fields within each player/team dictionary:

*   `player_name` (or `team_name`): A string holding the participant's identifier (e.g., "Team 1", "Player 3").
*   `prompts`: A dictionary storing the prompts submitted by this player/team. The keys are round identifiers (e.g., "Round 1", "Round 2"), and the values are lists of prompts submitted in that round (usually just one per round in the current logic).
*   `guesses`: A dictionary storing the guesses made by this player/team. Similar to `prompts`, it's keyed by round identifier, and the values are lists of guesses made in that round.
*   `score`: A dictionary storing the scores achieved by this player/team. Also keyed by round identifier, the values are lists of scores obtained in that round.

Using dictionaries for `prompts`, `guesses`, and `score` allows us to easily associate these items with the specific round they occurred in.

**Example Structure (for one player/team after Round 1):**

```python
{
  'player_name': 'Team 1',
  'score': {
    'Round 1': [0, 8] # Score from prompting (0), Score from guessing (8)
  },
  'prompts': {
    'Round 1': ['A cat riding a bicycle'] 
  },
  'guesses': {
    'Round 1': ['---', 'Feline on two wheels'] # Placeholder for own prompt, Guess for another prompt
  } 
}
```

## How the Data Model is Used

### 1. Initialization

At the beginning of the game, after the user selects the game mode and number of participants, we create a list containing one dictionary structure for each player or team. This list represents the state of all participants. This happens in `ServerLogic.py`.

```python
# --- File: ServerLogic.py (Simplified initiliase_team_mode) ---
from GameLogic import Player # Imports the Player class definition
from flask import session, request

def initiliase_team_mode(): 
    num_teams = int(request.form['num-teams'])
    # ... other setup ...
    
    # Create a list of dictionaries, one for each team.
    # Player(...).__dict__ creates a dictionary from a Player object.
    teams = [Player(f"Team {i + 1}").__dict__ for i in range(num_teams)] 
    
    # Store this list in the session (more in Chapter 7)
    session["teams"] = teams 
    # ... store other game settings ...
```

*   This code creates a list called `teams`.
*   Each element in the list is a dictionary representing a team, initialized with a name (e.g., "Team 1", "Team 2") and empty dictionaries for `prompts`, `guesses`, and `score`.
*   This entire list of team dictionaries is then stored using [Session Management](07_session_management.md) under the key `"teams"`.

### 2. Updating Data During Gameplay

As the game progresses, functions in `GameLogic.py` are used to update the relevant player/team dictionary within the list stored in the session.

**Example: Adding a Prompt (Phase 1)**

When a player submits a prompt, `update_playing_team` adds it to their profile.

```python
# --- File: GameLogic.py (Simplified update_playing_team) ---

def update_playing_team(current_team_index, current_round, teams, user_prompt):
    round_key = "Round " + str(current_round)
    
    # Ensure the dictionary keys exist for this round
    if round_key not in teams[current_team_index]["prompts"]:
        teams[current_team_index]["prompts"][round_key] = []
        teams[current_team_index]["score"][round_key] = []
        teams[current_team_index]["guesses"][round_key] = []

    # Append the new prompt
    teams[current_team_index]["prompts"][round_key].append(user_prompt)
    # Add placeholder score/guess for the prompter's turn
    teams[current_team_index]["score"][round_key].append(0) 
    teams[current_team_index]["guesses"][round_key].append("---") 
    
    return teams # Return the modified list of team dictionaries
```

*   This function takes the list of `teams`, the index of the current team (`current_team_index`), the round number, and the submitted `user_prompt`.
*   It accesses the specific team's dictionary (`teams[current_team_index]`).
*   It navigates to the `prompts` dictionary within that team's profile, finds the list for the current `round_key`, and appends the `user_prompt`.
*   It also adds placeholder entries for score (0, as you don't score for your own prompt) and guess ("---").

**Example: Adding a Guess and Score (Phase 2)**

When a player makes a guess, `update_score` adds the guess and the calculated score to their profile.

```python
# --- File: GameLogic.py (Simplified update_score) ---

def update_score(teams, current_guesser_index, current_round, score, guess):
    round_key = "Round " + str(current_round)
    
    # Ensure the dictionary keys exist for this round (important if guesser hasn't prompted yet)
    if round_key not in teams[current_guesser_index]["score"]:
        teams[current_guesser_index]["score"][round_key] = []
        teams[current_guesser_index]["guesses"][round_key] = []
        # Potentially initialize prompts too if necessary, though less likely here
        # teams[current_guesser_index]["prompts"][round_key] = [] 

    # Append the score and guess
    teams[current_guesser_index]["score"][round_key].append(score)
    teams[current_guesser_index]["guesses"][round_key].append(guess)
    
    return teams # Return the modified list
```

*   This function takes the `teams` list, the index of the guessing player, the round, the calculated `score`, and the `guess` string.
*   It accesses the correct player's dictionary (`teams[current_guesser_index]`).
*   It appends the `score` to the list under the `score` key for the current round.
*   It appends the `guess` to the list under the `guesses` key for the current round.

These updated `teams` lists are then saved back into the session, preserving the state for the next request.

## Under the Hood: A List of Dictionaries

The core data structure is straightforward: a standard Python list where each element is a dictionary representing a player or team.

```mermaid
graph TD
    A[Game Session Data] --> B(List: `session['teams']`);
    B --> C{Player/Team 1 Dictionary};
    B --> D{Player/Team 2 Dictionary};
    B --> E(...);

    C --> C1[player_name: "Team 1"];
    C --> C2[prompts: { "Round 1": [...] }];
    C --> C3[guesses: { "Round 1": [...] }];
    C --> C4[score: { "Round 1": [...] }];

    D --> D1[player_name: "Team 2"];
    D --> D2[prompts: { "Round 1": [...] }];
    D --> D3[guesses: { "Round 1": [...] }];
    D --> D4[score: { "Round 1": [...] }];

    subgraph Player/Team Dictionary Structure
        direction LR
        X1[player_name]
        X2[prompts]
        X3[guesses]
        X4[score]
    end

    style C fill:#f9f,stroke:#333,stroke-width:2px
    style D fill:#f9f,stroke:#333,stroke-width:2px
```

This list structure makes it easy to:
*   Iterate through all players (e.g., to display scores).
*   Access a specific player's data using their index (e.g., `teams[current_guesser_index]`).

### Code Implementation Details

**The `Player` Class (Foundation)**

While we primarily work with dictionaries in the session, the structure originates from a simple `Player` class in `GameLogic.py`. Using `__dict__` on an instance of this class conveniently creates the dictionary structure we need.

```python
# --- File: GameLogic.py ---

class Player:
    def __init__(self, name):
        self.player_name = name
        # Initialize with empty dictionaries for round-based data
        self.score = {} 
        self.prompts = {}
        self.guesses = {}
```

*   This class simply defines the blueprint for a player's data.
*   When `Player("Team 1").__dict__` is called, it produces: `{'player_name': 'Team 1', 'score': {}, 'prompts': {}, 'guesses': {}}`.

**Accessing and Modifying Data**

The `update_playing_team` and `update_score` functions demonstrate standard Python dictionary and list manipulation:

```python
# Accessing the list for Round 1 scores for team at index 0
team_0_round_1_scores = teams[0]["score"]["Round 1"] 

# Appending a new score
new_score = 9
teams[0]["score"]["Round 1"].append(new_score) 
```

This dictionary-based approach provides flexibility. We can easily add new rounds keys (like "Round 2", "Round 3") as the game progresses without needing to predefine the entire structure rigidly.

## Conclusion

The Player/Team Data Model provides the essential structure for organizing participant information in `Lost-in-translation`. By using a list of dictionaries, where each dictionary represents a player/team profile containing their name, prompts, guesses, and scores keyed by round, we create a manageable and accessible way to track game progress. This model is crucial for calculating results, displaying summaries, and managing the overall state of the game.

But how does this list of dictionaries persist between different user actions (like submitting a prompt and then later making a guess)? How does the application remember the game state across multiple web page requests? The next chapter delves into this critical aspect.

**Next:** [Chapter 7: Session Management](07_session_management.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)