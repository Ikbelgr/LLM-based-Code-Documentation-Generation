# Chapter 2: Risk Aversion Estimator

Welcome back! In [Chapter 1: User Interface & Initial Profiling](01_user_interface___initial_profiling.md), we learned how our `financial-advisor` application greets the user and collects some basic information through a web form. This information includes things like age, income, and how much financial risk the user *thinks* they are comfortable with (their "self-assessed risk tolerance").

But how much risk is someone *really* comfortable with? Sometimes what we say isn't perfectly aligned with what our other details might suggest. To get a more objective picture, we need a smarter tool. That's where the **Risk Aversion Estimator** comes in!

## What's the Big Idea? Getting a Second Opinion on Risk

Imagine you filled out that form in Chapter 1 and said you're a "medium" risk taker. But maybe other details, like your age, income, or number of dependents, suggest you might actually be more cautious (or perhaps more daring!).

The **Risk Aversion Estimator** is like a specialized assessment tool. It takes the profile data collected by the User Interface and uses a pre-built "brain" – a **Machine Learning model** – to calculate a risk aversion score. This score gives us a more standardized and potentially more accurate measure of the user's comfort level with financial risk, complementing their own self-assessment.

**Use Case:** The application needs a more objective way to understand a user's tolerance for financial risk, using the data they provided in the initial form.

## Key Ingredients

1.  **Microservice:** Think of our `financial-advisor` application as a team of specialists. The Risk Aversion Estimator is one such specialist, running as its own small, independent program called a microservice. It has one specific job: estimate risk aversion.
2.  **FastAPI:** This is the tool (like Flask in Chapter 1) that allows this microservice to receive requests (containing the user data) and send back responses (the estimated score). It acts as the receptionist for the estimator service.
3.  **Machine Learning (ML) Model:** This is the "brain" of the estimator. It's a program that has been previously trained on lots of historical data (from a file like `data/risktolerance.csv`) to learn patterns between people's profiles and their actual risk tolerance. We load a *pre-trained* model, meaning the learning part is already done. Think of it like using a pre-baked cake mix – you just need to add the final ingredients (the user data) to get the result.
4.  **Scaler:** People provide data in different ranges (age might be 20-70, income might be 30,000-300,000). A scaler is like a converter that puts all these different numbers onto a common scale (e.g., between 0 and 1). This helps the ML model process the information fairly, preventing one factor (like income) from unfairly dominating others just because its numbers are bigger. We load a pre-saved scaler (`scaler.pkl`) that knows how to do this conversion based on the training data.
5.  **MLflow:** This is a tool used behind the scenes (mostly during the *training* phase, which we won't detail here) to keep track of different versions of the ML model and select the best one. Our estimator service uses MLflow to load the best available pre-trained model. Think of MLflow as a librarian for our ML models.

## How It Works: From User Data to Risk Score

Remember the `payload` dictionary created at the end of Chapter 1's `submit()` function? That's the input for our Risk Aversion Estimator.

1.  **Receive Data:** The Flask UI Service (from Chapter 1) sends the user's `payload` (containing age, education code, income, etc.) to the Risk Aversion Estimator microservice's specific web address (an "endpoint," like `/predict/`).
2.  **Validate Data:** The estimator checks if it received all the expected pieces of information (age, education, etc.) and that there aren't any unexpected extras.
3.  **Scale Data:** It uses the pre-loaded `scaler` to transform the raw numbers in the payload onto that common scale the ML model understands.
4.  **Predict:** It feeds the scaled data into the pre-loaded `model`. The model performs its calculation based on the patterns it learned during training.
5.  **Return Score:** The model outputs a number representing the estimated risk aversion. The estimator service packages this score into a simple response (like `{"risk_aversion_estimate": [2.5]}`) and sends it back to the Flask UI service that called it.

## Example: Calling the Estimator

Let's revisit the `submit()` function in the Flask UI service (`app.py` from Chapter 1). The part that was previously commented out or simplified is where the call to our Risk Aversion Estimator happens.

```python
# Simplified from Chapter 1's app.py - showing the interaction

import requests # Library to make web requests
# ... other imports and code from Chapter 1 ...

@app.route('/submit', methods=['POST'])
def submit():
    # ... code to get data from form and create 'payload' ...
    payload = {
        'age': 45.0,
        'education': 2,  # e.g., 'Bachelor degree' encoded
        'occupation': 3, # e.g., 'Professional' encoded
        'kids': 2.0,
        'income': 85000.0,
        'net_worth': 150000.0,
        'risk': 3,      # User's self-assessment (e.g., medium)
        'married': 1    # e.g., 'Married' encoded
    }

    # --- Calling the Risk Aversion Estimator Service ---
    try:
        # URL where the estimator service is listening
        estimator_url = 'http://risk-estimator-service:8000/predict/' # Address of our specialist

        # Send the payload as JSON data
        response = requests.post(estimator_url, json=payload)
        response.raise_for_status() # Check if the request was successful

        # Get the prediction result from the response
        prediction_data = response.json()
        risk_aversion_estimate = prediction_data.get('risk_aversion_estimate', ["Error"])[0]

    except requests.exceptions.RequestException as e:
        print(f"Error calling estimator service: {e}")
        risk_aversion_estimate = "Calculation Failed"
    # --- End of interaction ---

    # Show the result page (result.html) with the estimated score
    return render_template('result.html',
                           risk_aversion_estimate=risk_aversion_estimate,
                           step=2)
```

*   **`payload`:** This dictionary holds the user's data, collected and encoded by the UI service. This is the **input** to the estimator.
*   **`estimator_url`:** This is the network address where the Risk Aversion Estimator microservice is running and listening for requests on its `/predict/` endpoint. (Note: The name `risk-estimator-service` depends on how the services are networked, which we'll touch upon in [Chapter 8: Infrastructure Orchestration (Kubernetes)](08_infrastructure_orchestration__kubernetes_.md)).
*   **`requests.post(estimator_url, json=payload)`:** This line uses the `requests` library to send the `payload` data to the estimator service.
*   **`response.json()`:** The estimator service sends back a response in JSON format (a standard way to structure data). We parse this response.
*   **`prediction_data.get(...)`:** We extract the calculated score from the response. This estimated score is the **output** of the estimator.
*   **`render_template(...)`:** The UI service now displays the result page, including the `risk_aversion_estimate` it received back.

## Under the Hood: Inside the Estimator Service

What happens inside the Risk Aversion Estimator microservice when it receives that `payload`?

**Step-by-Step:**

1.  **Request Arrives:** The FastAPI framework receives the incoming POST request at the `/predict/` path, containing the JSON `payload`.
2.  **Data Parsing & Validation:** FastAPI automatically converts the JSON data into a Python dictionary. The code then checks if all the required fields (`age`, `education`, etc.) are present.
3.  **Create DataFrame:** The data is put into a `pandas` DataFrame, which is like a spreadsheet table, making it easy to work with.
4.  **Apply Scaler:** The pre-loaded `scaler` (from `scaler.pkl`) transforms the DataFrame's values.
5.  **Predict with Model:** The pre-loaded `model` (loaded via MLflow from the best trained version) takes the scaled DataFrame as input and calculates the risk score.
6.  **Format Response:** The score (which might be inside a list or array) is extracted and put into a dictionary.
7.  **Send Response:** FastAPI sends this dictionary back to the caller (the Flask UI service) as a JSON response.

**Flow Diagram:**

```mermaid
sequenceDiagram
    participant FUI as Flask UI Service (Ch 1)
    participant RAE as Risk Aversion Estimator (FastAPI)
    participant S as Scaler (loaded object)
    participant M as ML Model (loaded object)

    FUI->>RAE: POST /predict/ (sends user data payload)
    RAE->>RAE: Validate input data
    RAE->>S: Transform(data)
    S->>RAE: Returns scaled_data
    RAE->>M: Predict(scaled_data)
    M->>RAE: Returns prediction_score
    RAE->>FUI: Sends JSON response {"risk_aversion_estimate": score}
```

**Diving into the Estimator Code (`services/risk_aversion_estimator/main.py`)**

Let's look at the key parts of the estimator's code:

**1. Setup and Loading:**

```python
# Simplified from main.py
from fastapi import FastAPI, HTTPException
import mlflow
import mlflow.pyfunc # Tool to load MLflow models
import pandas as pd
import joblib # Tool to load the scaler

app = FastAPI() # Initialize the FastAPI service

# --- Load Model and Scaler ONCE when the service starts ---
try:
    # Load the best model tracked by MLflow
    model_name = "BestModel"
    model_uri = f"models:/{model_name}/latest" # Ask MLflow for the latest version
    model = mlflow.pyfunc.load_model(model_uri)
    print(f"Loaded model '{model_name}' successfully.")

    # Load the pre-saved scaler
    scaler = joblib.load('scaler.pkl')
    print("Loaded scaler 'scaler.pkl' successfully.")

except Exception as e:
    print(f"FATAL: Error loading model or scaler on startup: {e}")
    raise # Stop the service if essentials can't be loaded
# --- End loading ---

# List of expected data fields
EXPECTED_COLUMNS = [
    'age', 'education', 'occupation', 'kids',
    'income', 'net_worth', 'risk', 'married'
]
```

*   **Imports:** We import necessary libraries like `FastAPI`, `mlflow`, `pandas`, and `joblib`.
*   **`app = FastAPI()`:** Creates the web service application.
*   **Loading Model & Scaler:** Crucially, the `model` and `scaler` are loaded *once* when the service starts up. This is efficient because they don't need to be reloaded for every prediction request. `mlflow.pyfunc.load_model` fetches the specified model from the MLflow registry, and `joblib.load` loads the scaler object from the `scaler.pkl` file.

**2. The Prediction Endpoint:**

```python
# Simplified from main.py

@app.post("/predict/") # Decorator: links this function to POST requests at /predict/
def predict(data: dict): # Function expects incoming data as a Python dictionary
    # --- 1. Prepare and Validate Input ---
    try:
        # Convert the input dictionary into a pandas DataFrame
        df = pd.DataFrame([data])

        # Check if all expected columns are present
        if not all(col in df.columns for col in EXPECTED_COLUMNS):
             raise ValueError("Missing expected columns")
        if len(df.columns) != len(EXPECTED_COLUMNS):
             raise ValueError("Incorrect number of columns")

        # Ensure columns are in the exact order the model expects
        df = df[EXPECTED_COLUMNS]
    except Exception as e:
        # If data is bad, return an error message
        raise HTTPException(status_code=400, detail=f"Invalid input data: {e}")

    # --- 2. Scale Data ---
    try:
        # Use the pre-loaded scaler to transform the data
        scaled_data = scaler.transform(df)
        # Put scaled data back into a DataFrame (optional, but good practice)
        scaled_df = pd.DataFrame(scaled_data, columns=EXPECTED_COLUMNS)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error scaling data: {e}")

    # --- 3. Make Prediction ---
    try:
        # Use the pre-loaded model to predict on the scaled data
        prediction = model.predict(scaled_df)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error during prediction: {e}")

    # --- 4. Return Result ---
    # Return the prediction in a dictionary (FastAPI converts this to JSON)
    # .tolist() converts numpy array (model output) to a standard Python list
    return {"risk_aversion_estimate": prediction.tolist()}
```

*   **`@app.post("/predict/")`:** Tells FastAPI that the `predict` function should handle POST requests made to the `/predict/` URL path.
*   **`def predict(data: dict):`:** Defines the function that takes the incoming JSON payload (automatically converted to a Python dictionary `data` by FastAPI).
*   **Data Preparation:** The code converts the dictionary to a DataFrame, checks for the correct columns, and ensures they are in the right order. This prevents errors if the input is malformed. `HTTPException` is used to send back informative error messages if validation fails.
*   **Scaling:** `scaler.transform(df)` applies the pre-learned scaling rules to the input data.
*   **Prediction:** `model.predict(scaled_df)` feeds the prepared data to the loaded ML model, which returns the prediction.
*   **Return Value:** The function returns a simple dictionary containing the prediction result. FastAPI automatically converts this dictionary into a JSON response for the caller.

**What about Training? (`src/process.py`, `src/train.py`)**

You might notice other files like `process.py` and `train.py` in the service's directory. These are **not** run when the estimator service is handling prediction requests.

*   **`src/process.py`:** This script is run *offline* (before the main service starts). Its job is to load the raw data (like `data/risktolerance.csv`), clean it up, rename columns, separate features (inputs) from the target (what we want to predict), split the data for training and testing, and most importantly, **create and save the `scaler.pkl` file**.
*   **`src/train.py`:** This script is also run *offline*. It uses the processed data from `process.py`, tries training several different types of ML models (like RandomForest, XGBoost), uses tools like `optuna` to find the best settings for each model, compares them based on performance metrics (like Mean Squared Error), and then uses **MLflow** to save the best-performing model (labeling it "BestModel") and its details in the MLflow registry.

The `main.py` script we just looked at simply *loads* the results of this offline work (the `scaler.pkl` and the "BestModel" from MLflow) to make predictions on new, incoming user data.

## Conclusion

We've now seen the second major piece of our `financial-advisor`: the **Risk Aversion Estimator**. This specialized microservice acts like an objective assessment tool.

You learned:
*   It's a separate microservice built with FastAPI.
*   It uses a pre-trained Machine Learning model and a pre-calculated scaler.
*   It takes the user profile data (the `payload` from Chapter 1) as input.
*   It validates, scales, and feeds the data to the model.
*   It returns a calculated, objective risk aversion score.
*   Tools like MLflow help manage and serve the best ML model.
*   The actual *training* of the model happens separately, offline.

This estimated score provides a valuable, data-driven perspective on the user's risk tolerance, adding depth to the initial self-assessment collected by the UI.

Now that we have both the user's self-declared information and a model-based risk estimate, how do we combine this with potentially *other* information to build a truly comprehensive understanding of the customer? That's where our next component, the LLM-powered agent, comes into play.

**Next:** [Chapter 3: Customer Profiling Agent (LLM Core)](03_customer_profiling_agent__llm_core_.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)