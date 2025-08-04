# Chapter 3: Customer Database

In the previous chapter, we explored [Facial Recognition Module](02_facial_recognition_module.md), which helps our system identify who is in front of the camera by comparing faces. Now, we need a way to store and organize all the information about our customers—such as their identities, visit times, and emotions. This is where the **Customer Database** comes into play.

Imagine you run a store and want to remember every customer who visits. For each customer, you want to keep track of:
- Their unique ID or name
- Their face data (encodings)
- When they visited
- The emotions detected during their visits

The **Customer Database** acts like a digital filing cabinet, storing all this information so your system can quickly look up and update details about each customer.

---

## Why is a Customer Database Important?

Without an organized database, your system wouldn't remember who is who, making it impossible to recognize returning customers or analyze their behavior over time. A well-structured database allows:
- Fast retrieval of customer info
- Easy updates when new visits happen
- Better analysis of customer emotions and visit patterns

---

## Core Concepts of the Customer Database

### 1. Customer Records
Each customer has a unique record that includes their ID and face data (encodings). Think of this as their personal profile.

### 2. Visit History
Every time a customer visits, the system logs the visit time and any emotions detected. This forms a history of their interactions.

### 3. Emotions and Images
For each visit, the system saves images of the customer and notes their emotional state, helping us understand their feelings during each visit.

### 4. Persistent Storage
All this data is stored in a database (like an electronic filing cabinet) so it remains safe even when the system is turned off.

---

## How Does the Customer Database Solve Our Use Case?

Suppose a customer walks into your store:
- The system recognizes their face using the [Facial Recognition Module](02_facial_recognition_module.md).
- It looks up their profile in the database.
- It records the visit time and emotions during the visit.
- Over time, you can analyze how often they visit and how their emotions change.

**Example:**
- Customer ID: "Alice123"
- First visit: Recognized at 10:05 AM, happy emotion detected.
- Second visit: Recognized at 2:30 PM, neutral emotion.
- The database keeps all these records for future insights.

---

## Visualizing the Database Structure

```mermaid
classDiagram
    class Customer {
        +customer_id: String
    }
    class FaceData {
        +face_encoding: Blob
        +timestamp: DateTime
    }
    class Visit {
        +visit_time: DateTime
        +emotion: String
    }
    Customer "1" -- "*" FaceData : has
    Customer "1" -- "*" Visit : has
```

This diagram shows:
- Each customer has multiple face data entries and visit records.
- The database links all info through a unique customer ID.

---

## Using the Customer Database: Minimal Example

Here's a simple example of how our system interacts with the database:

```python
# Load customer data
load_customer_data()

# Recognize a face in a frame
recognized_customer_id = recognize_face(frame)

if recognized_customer_id:
    # Log the visit with detected emotion
    log_visit(recognized_customer_id, emotion="Happy")
else:
    # Create a new customer record
    create_new_customer(face_encoding)
```

**What happens:**
- When a face is recognized, the system looks up the customer.
- It records the visit details, including emotion.
- If the customer is new, it creates a new profile.

---

## How Is the Customer Database Implemented?

The database is typically stored using **SQLite**, a lightweight database system stored in a file. It contains tables like:
- `known_faces`: storing customer IDs and face encodings
- `face_images`: storing images taken during visits
- `visits`: logging each visit with timestamps
- `visit_emotions`: recording emotions associated with each visit

### Example code snippet to set up the database:

```python
import sqlite3

def setup_database():
    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS known_faces (
                    customer_id TEXT PRIMARY KEY,
                    face_encoding BLOB
                )''')
    # Additional tables for visits, images, emotions...
    conn.commit()
    conn.close()
```

This creates a structured place to store all customer info.

---

## Summary

In this chapter, we've learned that the **Customer Database**:
- Stores customer identities, face data, and visit history.
- Helps recognize returning customers.
- Records emotions and images during visits.
- Enables detailed analysis over time.

This organized storage is essential for making our system smarter and more personalized.

---

## Next Step

Now that we understand how to store customer information, the next chapter ([Chapter 4: Visit and Emotion Tracking](04_visit_and_emotion_tracking.md)) will show how to record each visit and analyze customer emotions during their interactions.

Happy coding!

