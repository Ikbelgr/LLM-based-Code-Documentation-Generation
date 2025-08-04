# Chapter 5: Semantic Scoring

In [Chapter 4: AI Image Generation](04_ai_image_generation.md), we saw how the game visually translates a player's text prompt into an AI-generated image. Now, when another player sees that image and makes a guess about the original prompt, how do we determine how "good" that guess is? This chapter introduces **Semantic Scoring**, the mechanism `Lost-in-translation` uses to evaluate guesses based on their meaning.

## Motivation: Judging Meaning, Not Just Words

Imagine the original prompt was "A joyous dog leaping through a field of sunflowers". The AI generates an image, and another player guesses "Happy puppy jumping in yellow flowers".

If we just checked for exact words, the guess would score poorly. None of the main words ("joyous", "dog", "leaping", "field", "sunflowers") match exactly. However, the *meaning* or *semantic content* of the guess is remarkably close to the original prompt. A simple keyword check isn't fair or fun.

We need a way to compare the *ideas* behind the original prompt and the guess. **Semantic Scoring** provides this "understanding" judge. It focuses on whether the guess captures the essence of the original prompt, even if different words are used.

## Key Concepts

### 1. The Limitations of Exact Matching

Traditional text comparison often looks for identical words or sequences. This is too strict for our game. Synonyms ("joyous" vs. "happy"), different phrasing ("leaping through" vs. "jumping in"), and variations in detail ("dog" vs. "puppy", "field of sunflowers" vs. "yellow flowers") should ideally be recognized as similar in meaning.

### 2. Semantic Meaning and Embeddings

The core idea is to capture the *meaning* of a sentence rather than just its surface words. We use a technique involving **Sentence Transformers**, which are specialized AI models trained to read sentences and convert them into numerical representations called **embeddings** (or vectors).

Think of an embedding as a list of numbers that acts like a coordinate pinpointing the sentence's meaning in a multi-dimensional "meaning space". Sentences with similar meanings will be mapped to points that are close together in this space.

*   "A joyous dog leaping through a field of sunflowers" -> `[0.12, -0.56, 0.89, ...]`
*   "Happy puppy jumping in yellow flowers" -> `[0.15, -0.50, 0.85, ...]` (Similar numbers, close point)
*   "A cat sleeping on a bookshelf" -> `[-0.78, 0.23, -0.11, ...]` (Different numbers, distant point)

### 3. Sentence Transformers (`sentence-transformers` library)

We use a pre-trained model from the `sentence-transformers` library (specifically, `'all-MiniLM-L6-v2'` in our code). This model has already learned how to create meaningful embeddings for a wide variety of English sentences. We don't need to train it ourselves; we just load it and use it to encode our prompts and guesses.

### 4. Measuring Similarity: Cosine Similarity

Once we have the numerical embeddings (coordinates) for both the original prompt and the guess, how do we measure their closeness? We use a mathematical calculation called **Cosine Similarity**.

Imagine drawing lines from the origin (0,0,...) to each sentence's point in the meaning space. Cosine similarity measures the cosine of the angle between these two lines.

*   If the meanings are very similar, the lines point in almost the same direction. The angle is small, and the cosine similarity is close to 1.
*   If the meanings are unrelated, the lines point in very different directions. The angle is large (closer to 90 degrees), and the cosine similarity is close to 0.
*   If the meanings are opposite (less common with this type of embedding), the angle approaches 180 degrees, and the similarity approaches -1.

Cosine similarity gives us a score between -1 and 1 (though typically between 0 and 1 for sentence embeddings) indicating how semantically similar the two sentences are.

### 5. Calculating the Game Score

The raw cosine similarity score (usually 0 to 1) is then converted into a more player-friendly game score. In `Lost-in-translation`, we simply multiply the similarity score by 10 and round it to the nearest whole number, resulting in a score between 0 and 10.

## How Semantic Scoring is Used in `Lost-in-translation`

Scoring happens during Phase 2, right after a player submits their guess. The `phase2` route function in `LostInTranslation.py` calls the `calculate_score` function (defined in `GameLogic.py`) to perform this calculation.

**1. Calling `calculate_score` (`LostInTranslation.py`)**

Inside the `phase2` route, when handling a `POST` request (a submitted guess):

```python
# --- File: LostInTranslation.py (inside phase2 function, POST block) ---

if request.method == 'POST':
    user_guess = request.form.get('guess') # Get the guess from the form
    
    # Retrieve the original prompt (stored earlier in the session)
    prompt, ... = restore_session(elements=['prompt', ...]) 
    
    # --- Calculate the semantic score ---
    score = calculate_score(prompt, user_guess) 
    
    # Update the player's score in the game state
    teams = update_score(teams, current_guesser, current_round, score, user_guess)
    
    # ... (update current_guesser, save state) ...
    
    update_session(elements = ["current_guesser","teams"],
                   values = [current_guesser, teams])
    return redirect(url_for('phase2')) # Redirect for next step
```

*   The `user_guess` is retrieved from the submitted form.
*   The original `prompt` associated with the current image is retrieved from the session state (see [Session Management](07_session_management.md)).
*   `calculate_score(prompt, user_guess)` is called, passing both strings.
*   The returned `score` (0-10) is then used to update the game state for the guessing player.

**2. The `calculate_score` Function (`GameLogic.py`)**

This function encapsulates the core semantic scoring logic.

```python
# --- File: GameLogic.py ---

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Load the pre-trained Sentence Transformer model (done once when the app starts)
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

def calculate_score(prompt, guess): 
    """Calculates semantic similarity score between prompt and guess."""
    sentences = [prompt, guess]
    
    # 1. Convert sentences to numerical embeddings
    embeddings = model.encode(sentences) 
    
    # 2. Extract the embeddings for prompt and guess
    embedding1 = embeddings[0] 
    embedding2 = embeddings[1]
    
    # 3. Calculate cosine similarity between the two embeddings
    # Note: cosine_similarity expects 2D arrays, hence [embedding1], [embedding2]
    similarity_score = cosine_similarity([embedding1], [embedding2])[0][0] 
    
    # 4. Convert similarity (0-1) to game score (0-10) and round
    final_score = np.round(similarity_score * 10, 0) 
    return final_score
```

*   **Input:** Takes the original `prompt` string and the `guess` string.
*   **Encoding:** Uses the pre-loaded `model.encode()` to get the numerical embeddings for both sentences.
*   **Similarity:** Uses `sklearn.metrics.pairwise.cosine_similarity` to compute the similarity between the embeddings.
*   **Scaling:** Multiplies the result by 10 and rounds using `numpy.round()` to get the final 0-10 score.
*   **Output:** Returns the calculated integer score.

**Example:**

*   `calculate_score("A cat astronaut riding a unicorn on the moon", "Feline space explorer on a horned horse visiting Luna")` might return `9`.
*   `calculate_score("Sunset over the ocean", "Beach scene at dusk")` might return `8`.
*   `calculate_score("Robot playing chess", "A dog barking at a tree")` might return `1`.

## Under the Hood: From Text to Score

Let's trace the steps when `calculate_score("Happy dog", "Joyful canine")` is called:

1.  **Input:** The function receives the two strings: `prompt="Happy dog"` and `guess="Joyful canine"`.
2.  **Encoding Request:** The strings are put into a list: `["Happy dog", "Joyful canine"]`. This list is passed to `model.encode()`.
3.  **Sentence Transformer Processing:** The `all-MiniLM-L6-v2` model processes each sentence internally, converting them into high-dimensional numerical vectors (embeddings). Let's imagine simplified 3D embeddings:
    *   `"Happy dog"` -> `[0.8, 0.1, -0.3]`
    *   `"Joyful canine"` -> `[0.7, 0.2, -0.2]`
4.  **Embeddings Returned:** The `model.encode()` function returns a list containing these two embeddings: `[[0.8, 0.1, -0.3], [0.7, 0.2, -0.2]]`.
5.  **Similarity Calculation:** `cosine_similarity([[0.8, 0.1, -0.3]], [[0.7, 0.2, -0.2]])` is called. The function calculates the cosine of the angle between these two vectors in their high-dimensional space. Because the vectors are numerically close, the angle is small, and the result is a value close to 1 (e.g., `0.92`).
6.  **Scaling:** The similarity score (`0.92`) is multiplied by 10 (`9.2`).
7.  **Rounding:** `numpy.round(9.2, 0)` rounds the value to the nearest integer, resulting in `9.0`.
8.  **Output:** The function returns the final score `9`.

Here's a diagram illustrating the process:

```mermaid
sequenceDiagram
    participant Phase2 as Flask Route (/phase2)
    participant CalcScore as calculate_score() (GameLogic.py)
    participant SentTrans as Sentence Transformer Model
    participant CosSim as Cosine Similarity Function (sklearn)

    Phase2->>CalcScore: Call calculate_score("Happy dog", "Joyful canine")
    CalcScore->>SentTrans: model.encode(["Happy dog", "Joyful canine"])
    Note over SentTrans: Generates numerical vectors (embeddings)
    SentTrans-->>CalcScore: Return [[0.8, 0.1, -0.3], [0.7, 0.2, -0.2]] (example)
    CalcScore->>CosSim: cosine_similarity([[0.8,...]], [[0.7,...]])
    CosSim-->>CalcScore: Return similarity_value (e.g., 0.92)
    CalcScore->>CalcScore: Scale: 0.92 * 10 = 9.2
    CalcScore->>CalcScore: Round: np.round(9.2) = 9.0
    CalcScore-->>Phase2: Return final_score (9)
```

The core implementation relies on loading the `SentenceTransformer` model once and then calling its `encode` method, followed by the `cosine_similarity` function from `scikit-learn` within the `calculate_score` function in `GameLogic.py`.

## Conclusion

Semantic Scoring is a crucial component that makes `Lost-in-translation` fair and intelligent. By using Sentence Transformers to convert text into meaningful numerical embeddings and then calculating the cosine similarity between the original prompt and the guess, we can assign scores that reflect genuine understanding rather than just keyword matching. This allows players to be creative with their descriptions and guesses, knowing that the underlying meaning is what truly counts.

We now have a way to generate images and score guesses. But how do we keep track of who scored what, which prompts belonged to whom, and manage player data throughout the game? The next chapter focuses on the structure used to store this information.

**Next:** [Chapter 6: Player/Team Data Model](06_player_team_data_model.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)