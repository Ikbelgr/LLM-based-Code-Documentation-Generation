# Chapter 3: Game Flow Control

In [Chapter 2: Visual Styling (CSS)](02_visual_styling__css_.md), we focused on making our game look visually appealing. We now have structured pages (HTML) and styles (CSS). But how does the game actually *play*? How do we move from selecting a game mode, to entering a prompt, to seeing an AI image, to guessing, and finally to seeing the results? This chapter focuses on the "director" of our game: **Game Flow Control**.

## Motivation: Orchestrating the Game Experience

Imagine playing `Lost-in-translation`. You start by choosing 'Individual Mode'. Then, you're shown a screen to enter your creative prompt (Phase 1). After submitting, the AI generates an image, and the *next* screen asks another player to guess the original prompt based on that image (Phase 2). After everyone has guessed (or taken their turn prompting), you might see a summary for the round, and then either proceed to the next round or see the final game over screen.

How does the application know which screen to show next? How does it keep track of whose turn it is, what round we're in, and whether the game should continue?

This is the role of **Game Flow Control**. It's the logic, primarily implemented within our [Web Application Framework (Flask)](08_web_application_framework__flask_.md) routes in `LostInTranslation.py`, that manages the sequence of events and screens presented to the players. It acts like the game's conductor, ensuring each part happens in the correct order based on player actions and the game's rules.

## Key Concepts

### 1. Flask Routes as Game States/Actions

As we saw briefly in previous chapters, Flask uses decorators like `@app.route('/some-url')` to link a specific web address (URL) to a Python function. In `Lost-in-translation`, these routes often represent distinct phases or actions within the game:

*   `/welcome`: The initial screen for choosing a game mode.
*   `/phase1`: The screen where the current player inputs their prompt.
*   `/phase2`: The screen where other players guess the prompt based on the AI image.
*   `/roundover`: A summary screen shown after a round completes.
*   `/gameover`: The final screen showing scores and results.

Each function tied to a route is responsible for handling what happens when a user lands on that URL.

### 2. Handling User Actions: GET vs. POST

Web browsers typically interact with servers using different methods. The two most important for us are:

*   **GET:** Used when simply requesting to *view* a page. When you type a URL in your browser or click a regular link, it's usually a GET request. In our game, GET requests typically result in showing the user a specific screen (e.g., displaying the Phase 1 prompt input form).
*   **POST:** Used when submitting data *to* the server, usually from an HTML form. When you type a prompt and click "Submit" in Phase 1, or enter a guess and click "Submit" in Phase 2, your browser sends a POST request containing the data you entered. In our game, POST requests trigger processing logic (like generating an image or calculating a score) and usually lead to a change in the game state.

Our Flask route functions often check `request.method` to differentiate between these:

```python
# --- Simplified Example ---
@app.route('/some_game_step', methods=['GET', 'POST'])
def some_game_step():
    if request.method == 'POST':
        # Process submitted data (e.g., a prompt or guess)
        # Update game state
        # Decide where to go next...
        return redirect(url_for('next_game_step'))
    else: # request.method == 'GET'
        # Prepare data needed for the screen
        # Show the appropriate HTML template
        return render_template('some_template.html', data=some_data)
```
This structure allows a single URL endpoint (like `/phase1`) to handle both displaying the input form (GET) and processing the submitted prompt (POST).

### 3. Redirecting the Flow: `redirect(url_for(...))`

After processing user input (a POST request), we usually don't just show the same page again. Instead, we need to send the user to the *next* appropriate screen in the game flow. Flask's `redirect()` function, often combined with `url_for()`, achieves this.

*   `redirect()`: Tells the user's browser to navigate to a different URL.
*   `url_for('function_name')`: A helpful Flask function that generates the correct URL for a given route function name (e.g., `url_for('phase2')` might generate the string `/phase2`). Using `url_for` is better than hardcoding URLs, as it adapts if you change the route path later.

So, `return redirect(url_for('phase2'))` tells the browser: "Okay, I've processed your input. Now, please go to the URL associated with the `phase2` function." This is the core mechanism for moving between game phases.

### 4. Game State and Conditional Logic

The game's flow isn't always linear. It depends on factors like:

*   How many players are there?
*   Whose turn is it?
*   Which round are we in?
*   Is the game over?

This information constitutes the **game state**. It needs to be tracked across different requests. We use [Session Management](07_session_management.md) to store and retrieve this state.

The route functions use standard Python `if/else` statements to check the game state and decide where to redirect the user. For example, in `phase2`, after processing a guess, the logic might check:

*   Are there more players who need to guess this round?
    *   If yes, redirect back to `/phase2` (updating whose turn it is).
    *   If no, has the current prompter finished their turn?
        *   If yes, move to the next prompter via redirecting to `/phase1`.
        *   If no (everyone has prompted and guessed for the round), redirect to `/roundover`.

This conditional logic, based on the current game state, directs the flow dynamically.

## How Flow Control Works in `Lost-in-translation`

Let's trace a simplified path from submitting a prompt in Phase 1 to guessing in Phase 2.

**Step 1: Submitting a Prompt (Phase 1)**

The player is on the `/phase1` screen (served by a GET request). They type a prompt and click "Submit". This sends a POST request back to the `/phase1` route.

```python
# --- File: LostInTranslation.py (Simplified phase1) ---
@app.route('/phase1', methods=['GET', 'POST'])
def phase1():
    # Restore necessary game state (whose turn, round number, etc.)
    teams, current_team, current_round = restore_session(...) 

    if request.method == 'POST':
        # 1. Get prompt from the submitted form
        user_prompt = request.form.get('prompt')

        # 2. Call AI to generate image (details in Chapter 4)
        full_filepath = generate_image(api_key, user_prompt, IMAGE_FOLDER, ...)
        
        # 3. Update the game state (store image path, set who guesses next)
        #    (Uses Session Management - Chapter 7)
        update_session(elements=["img_path", "current_guesser", ...],
                       values=[full_filepath, next_guesser_id, ...])

        # 4. Redirect the user to the guessing screen (Phase 2)
        return redirect(url_for('phase2'))

    # If GET request, just show the prompt input form
    return render_template('phase1.html', current_player=current_team, ...) 
```
*   The code checks if it's a POST request.
*   It retrieves the `user_prompt` from the submitted form data.
*   It triggers the [AI Image Generation](04_ai_image_generation.md).
*   Crucially, it updates the game state using [Session Management](07_session_management.md) to store the generated image path (`img_path`) and determine the ID of the player who should guess next (`current_guesser`).
*   Finally, `redirect(url_for('phase2'))` sends the user's browser to the `/phase2` URL.

**Step 2: Guessing the Prompt (Phase 2)**

The browser, having been redirected, now sends a GET request to `/phase2`.

```python
# --- File: LostInTranslation.py (Simplified phase2) ---
@app.route('/phase2', methods=['GET', 'POST'])
def phase2():
    # Restore game state (image path, whose turn to guess, scores, etc.)
    img, current_guesser, teams, current_round, ... = restore_session(...)

    # --- Check if the round/game should transition ---
    if should_move_to_next_prompter_or_round(current_guesser, teams):
        # ... Logic to update state for next prompter/round ...
        update_session(...) 
        if should_go_to_round_over_screen(...):
             return redirect(url_for('roundover'))
        else:
             return redirect(url_for('phase1')) # Next prompter

    # --- Handle Guess Submission (POST) ---
    if request.method == 'POST':
        user_guess = request.form.get('guess')
        
        # Calculate score (details in Chapter 5)
        score = calculate_score(prompt, user_guess) 
        
        # Update player score and state (using Session Management - Chapter 7)
        teams = update_score(teams, current_guesser, ...)
        next_guesser = determine_next_guesser(current_guesser, ...)
        update_session(elements=["teams", "current_guesser"], values=[teams, next_guesser])

        # Redirect back to phase2 for the next guesser (or transition logic above will catch it)
        return redirect(url_for('phase2'))

    # --- Display Guessing Screen (GET) ---
    # If GET request, show the guessing form with the correct image and player
    return render_template('phase2.html', img=img, current_guesser=current_guesser)
```
*   The function first restores the current game state (including the `img` path and `current_guesser` set in `phase1`).
*   **Important:** It checks if the flow needs to transition *before* handling GET/POST. For example, if all players have guessed for the current image, it might redirect to `/phase1` for the next prompter or `/roundover`.
*   If it's a POST request (a guess was submitted):
    *   It gets the `user_guess`.
    *   It calculates the score using [Semantic Scoring](05_semantic_scoring.md).
    *   It updates the game state (scores, and who guesses next) via [Session Management](07_session_management.md).
    *   It redirects back to `/phase2`. The *next* time `/phase2` is loaded (as GET), the `restore_session` and the initial transition check will use the updated `current_guesser` or trigger the move to the next phase.
*   If it's a GET request (and no transition was triggered), it simply displays the guessing screen (`phase2.html`) using the current `img` and `current_guesser` data, leveraging [User Interface Templates (HTML)](01_user_interface_templates__html_.md).

This cycle of:
1.  Showing a screen (GET)
2.  User submits data (POST)
3.  Processing data, updating state
4.  Redirecting to the next relevant screen (which triggers a GET)

...is the fundamental pattern of game flow control in `Lost-in-translation`.

## Under the Hood: Request, Process, Redirect

Let's visualize the flow when a player submits a prompt in Phase 1:

1.  **Browser -> Server (POST /phase1):** The user clicks "Submit" on the Phase 1 form. The browser sends a POST request to the `/phase1` URL, including the prompt text.
2.  **Flask App (`phase1()`):** Flask routes the request to the `phase1()` Python function.
3.  **Processing:** The `if request.method == 'POST':` block executes.
    *   The prompt is extracted (`request.form.get('prompt')`).
    *   The `generate_image()` function is called.
    *   The game state (image path, next guesser) is updated via `update_session()`.
4.  **Redirect Instruction:** The function returns `redirect(url_for('phase2'))`. Flask sends a special HTTP response (status code 302) back to the browser, essentially saying "Go to '/phase2' instead".
5.  **Browser -> Server (GET /phase2):** The browser receives the redirect instruction and automatically sends a *new* GET request to the `/phase2` URL.
6.  **Flask App (`phase2()`):** Flask routes this new request to the `phase2()` function.
7.  **Processing:** The `phase2()` function executes. Since it's a GET request, it restores the necessary state (image path, current guesser) via `restore_session()`, checks if a transition is needed (likely not, on the first guess), and renders the `phase2.html` template.
8.  **Server -> Browser (HTML):** Flask sends the rendered HTML for the guessing screen back to the browser.
9.  **Display:** The browser displays the Phase 2 guessing screen to the user.

Here's a diagram illustrating this sequence:

```mermaid
sequenceDiagram
    participant Browser
    participant FlaskApp as Flask (LostInTranslation.py)
    participant GameState as Session Storage
    participant AIGen as AI Image Generation

    Browser->>FlaskApp: POST /phase1 (with prompt data)
    FlaskApp->>FlaskApp: Execute phase1() [POST block]
    FlaskApp->>AIGen: generate_image(prompt)
    AIGen-->>FlaskApp: Return image_path
    FlaskApp->>GameState: update_session(img_path, current_guesser, ...)
    GameState-->>FlaskApp: State Updated
    FlaskApp-->>Browser: HTTP 302 Redirect to /phase2
    Browser->>FlaskApp: GET /phase2
    FlaskApp->>FlaskApp: Execute phase2() [GET block]
    FlaskApp->>GameState: restore_session(img_path, current_guesser, ...)
    GameState-->>FlaskApp: Return state data
    Note over FlaskApp: Prepare data for template
    FlaskApp-->>Browser: Send HTML for phase2.html (with image)
    Browser->>Browser: Display Phase 2 screen
```

The core implementation lies within the Python functions decorated with `@app.route` in `LostInTranslation.py`. These functions use `request.method`, `request.form`, `redirect(url_for(...))`, `render_template()`, and state management functions (`update_session`, `restore_session`) to orchestrate the game's progression.

## Conclusion

Game Flow Control is the unseen director that guides players through the `Lost-in-translation` experience. By leveraging Flask's routing (`@app.route`), handling different request methods (GET/POST), redirecting users between phases (`redirect(url_for(...))`), and making decisions based on the current game state (managed via [Session Management](07_session_management.md)), we create a structured and logical progression for the game. This ensures players move seamlessly from entering prompts to guessing images, viewing results, and advancing through rounds until the game concludes.

Now that we understand how the game flows from one step to the next, let's dive into one of the most exciting technical components: generating the artwork itself.

**Next:** [Chapter 4: AI Image Generation](04_ai_image_generation.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)