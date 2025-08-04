# Chapter 1: User Interface & Initial Profiling

Welcome to the `financial-advisor` project! Think of this project as building your own smart assistant that can help with financial decisions. Like any good assistant, it first needs to get to know the person it's helping. This chapter focuses on that very first step: the "hello" and the initial handshake.

## Meeting the User: The Front Door

Imagine walking into a financial advisor's office for the first time. What usually happens? A friendly receptionist might greet you and hand you a form. This form asks for basic information – your age, maybe your job, your income, and how comfortable you are with taking financial risks.

Our `financial-advisor` application needs a similar "front door". We need a way for the user to introduce themselves and provide this essential starting information. This is where the **User Interface (UI)** comes in.

In our project, the UI is a simple **web page** with a **form**. This form acts just like that receptionist's questionnaire.

**Use Case:** A new user visits our financial advisor web application. They need to provide their basic details so the application can start understanding their financial situation.

## Key Ingredients

To build this "front door", we use a few key ingredients:

1.  **Flask:** This is a Python tool (a "framework") that helps us build web applications easily. Think of Flask as the friendly receptionist who knows how to handle requests (like displaying the form or receiving the filled-out form).
2.  **HTML:** This is the language used to structure web pages. It defines the elements like headings, paragraphs, and importantly, the **form** itself with its input fields (like text boxes, dropdown menus, sliders). It's the blueprint for the questionnaire.
3.  **CSS:** This makes the web page look nice! It adds colors, adjusts spacing, and styles the elements defined by HTML. It's like the interior design of the reception area.
4.  **Initial Data:** These are the specific pieces of information we ask the user for:
    *   Age
    *   Education Level
    *   Occupation
    *   Number of Kids
    *   Annual Income
    *   Net Worth (relative to income)
    *   Self-Assessed Risk Tolerance (how much risk they *think* they can handle)
    *   Marital Status

## How the User Interacts

Let's walk through what the user experiences:

1.  **Visit:** The user opens their web browser and goes to the application's address.
2.  **See the Form:** Flask presents an HTML page (`form.html`) styled with CSS (`style.css`). This page shows the questionnaire.
3.  **Fill the Form:** The user enters their details into the various fields.
4.  **Submit:** The user clicks the "Submit" button.
5.  **Processing:** The browser sends the entered data back to our Flask application.
6.  **Result (Preview):** Flask processes this data and (as we'll see later) sends it to another part of our system. For now, it displays a simple confirmation or result page (`result.html`).

## Looking at the Code

Let's peek at the code that makes this happen. Don't worry if it looks confusing at first; we'll break it down.

**1. The Form (`templates/form.html`)**

This HTML file defines the input fields the user sees.

```html
<!-- Shortened example from form.html -->
{% extends 'layout.html' %}

{% block content %}
    <div class="form-container">
        <h2>Step 1: Fill out the Financial Advisor Form</h2>
        <form action="/submit" method="POST"> <!-- Sends data to /submit when submitted -->
            <label for="age">Age:</label><br>
            <input type="number" id="age" name="age" required><br><br>

            <label for="education">Education:</label><br>
            <select id="education" name="education" required> <!-- Dropdown menu -->
                <option value="No high school degree">No high school degree</option>
                <!-- Other options -->
            </select><br><br>

            <!-- ... other form fields ... -->

            <input type="submit" value="Submit"> <!-- The submit button -->
        </form>
    </div>
{% endblock %}
```

*   `{% extends 'layout.html' %}`: This means the form uses a common page structure defined in `layout.html`.
*   `<form action="/submit" method="POST">`: This tag creates the form. `action="/submit"` tells the browser where to send the data, and `method="POST"` specifies *how* to send it.
*   `<label>`: Provides a description for an input field.
*   `<input type="...">`: Creates an input field (like a number box). `name="age"` is crucial – it's the identifier Flask uses to get the value.
*   `<select>`: Creates a dropdown menu.
*   `<input type="submit">`: Creates the submit button.

**2. The Flask App (`app.py` - Part 1: Displaying the Form)**

This Python code handles showing the form to the user.

```python
# Simplified from app.py
from flask import Flask, render_template, request
# ... other imports ...

app = Flask(__name__) # Creates the Flask application instance

# ... mappings for education/occupation ...

@app.route('/') # Defines what happens when someone visits the main page ('/')
def index():
    # Tells Flask to find 'form.html' and show it to the user
    # 'step=1' is extra info for styling the sidebar
    return render_template('form.html', step=1)

# ... code for handling submission ...

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0') # Starts the web server
```

*   `app = Flask(__name__)`: Initializes our Flask application.
*   `@app.route('/')`: This "decorator" tells Flask that the `index()` function should run when someone visits the root URL (like `http://your-app-address/`).
*   `render_template('form.html', step=1)`: This is the core part. Flask looks for a file named `form.html` inside a `templates` folder and prepares it to be sent to the user's browser. `step=1` passes a variable to the template, used for highlighting the current step in the sidebar.

**3. The Flask App (`app.py` - Part 2: Handling Submission)**

This part receives the data after the user clicks "Submit".

```python
# Simplified from app.py

# Mappings to convert text answers to numbers
education_mapping = {
    'No high school degree': 1, 'Bachelor degree': 2, # ... more ...
}
occupation_mapping = {
    'Entrepreneur': 1, 'Managerial': 2, # ... more ...
}

@app.route('/submit', methods=['POST']) # Handles POST requests to '/submit'
def submit():
    # Get data from the submitted form using the 'name' attributes
    age = request.form['age']
    education_text = request.form['education']
    # ... get other form values ...
    risk = request.form['risk']
    married = request.form['married']

    # Convert text answers (like 'Bachelor degree') into numbers
    education_encoded = education_mapping.get(education_text, 0) # Use 0 if not found
    occupation_encoded = occupation_mapping.get(request.form['occupation'], 0)

    # Prepare data to send to the next service (more on this later!)
    payload = {
        'age': float(age), # Convert to number (float)
        'education': education_encoded,
        'occupation': occupation_encoded,
        # ... other data fields ...
        'risk': int(risk), # Convert to whole number (integer)
        'married': int(married)
    }

    # --- Sending data to the next step (Chapter 2!) ---
    # fastapi_url = 'http://fastapi-service:8000/predict/'
    # response = requests.post(fastapi_url, json=payload)
    # prediction = response.json()
    # risk_aversion_estimate = prediction.get(...)
    # --- We'll cover this interaction in the next chapter ---
    risk_aversion_estimate = "Calculating..." # Placeholder for now

    # Show a result page to the user
    return render_template('result.html',
                           risk_aversion_estimate=risk_aversion_estimate,
                           step=2) # Highlight step 2 now
```

*   `@app.route('/submit', methods=['POST'])`: This decorator links the `/submit` URL (where the form sends data) and the `POST` method to the `submit()` function.
*   `request.form['age']`: Flask makes the submitted form data available in the `request.form` dictionary. We access values using the `name` attributes from the HTML form (e.g., `name="age"`).
*   **Data Encoding:** Notice the `education_mapping` and `occupation_mapping`. Computers often work better with numbers than text. We convert text descriptions ("Bachelor degree") into numerical codes (2). This makes the data easier for other parts of our system to process.
*   `payload = {...}`: We gather all the collected (and encoded) data into a Python dictionary called `payload`. This organizes the information neatly.
*   `requests.post(...)`: This line (currently commented out or simplified) is where the magic happens next. It sends the `payload` to *another* service within our application. This service will do something smarter with the data. We'll explore that in the next chapter!
*   `render_template('result.html', ...)`: Finally, Flask displays a new page (`result.html`) to the user, showing them a preliminary result (or a message saying the calculation is happening).

## Under the Hood: The Flow

Let's visualize the journey of the user's data:

```mermaid
sequenceDiagram
    participant U as User
    participant B as Browser
    participant FUI as Flask UI Service (app.py)
    participant NextService as (Covered in Ch. 2)

    U->>B: Visits website
    B->>FUI: GET / (Requests form page)
    FUI->>B: Sends form.html
    U->>B: Fills form, clicks Submit
    B->>FUI: POST /submit (Sends form data)
    FUI->>FUI: Extracts & Encodes data (age, education_encoded, etc.)
    FUI->>NextService: Sends 'payload' (user data)
    NextService->>FUI: Returns initial result (e.g., risk estimate)
    FUI->>B: Sends result.html (showing the result)
```

This diagram shows:
1.  The User interacts with their Browser.
2.  The Browser talks to our Flask User Interface (UI) Service (`app.py`).
3.  The Flask UI Service processes the form data.
4.  Crucially, Flask sends this processed data (`payload`) to the *next* component in our system (which we'll cover in Chapter 2).
5.  Flask then shows a result page back to the user via the Browser.

## Conclusion

Congratulations! You've just learned about the very first interaction point in our `financial-advisor` application: the **User Interface and Initial Profiling**.

We saw how:
*   A web form (HTML) acts like an initial questionnaire.
*   Flask (Python) serves the web page and handles the submitted data.
*   Basic user information (age, income, risk tolerance, etc.) is collected.
*   Text data is sometimes encoded into numbers for easier processing.
*   This collected data (`payload`) is prepared to be sent off for the next step.

This initial data collection is fundamental. It's the raw material the rest of our application will use to understand the user and eventually provide helpful financial guidance.

But what happens *after* the user clicks submit and the data is packaged into the `payload`? How does the application start making sense of this information? That's exactly what we'll dive into next.

**Next:** [Chapter 2: Risk Aversion Estimator](02_risk_aversion_estimator.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)