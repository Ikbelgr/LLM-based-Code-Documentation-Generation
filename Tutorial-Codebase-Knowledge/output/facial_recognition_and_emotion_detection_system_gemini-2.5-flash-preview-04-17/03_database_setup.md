# Chapter 3: Database Setup

Welcome back! In [Chapter 1: Facial Recognition](01_facial_recognition.md), we explored how our system identifies faces using encodings, and in [Chapter 2: Video Capture](02_video_capture.md), we learned how to get a continuous stream of video frames from a camera. Now, we need a way for our system to remember the faces it has learned and to store information about who visits and how they feel over time. This is where a database comes in.

## What is Database Setup?

Imagine you're running a small shop and you want to keep track of your regular customers. You might use a notebook to jot down their names, maybe draw a quick sketch or attach a photo, and make notes about when they visited or how their mood seemed that day.

A database is like that notebook, but for a computer. It's an organized collection of information that can be easily stored, managed, and retrieved.

**The Problem:** Our facial recognition system needs to know which face encodings belong to which person, and it needs to record visits and emotions persistently, even after the program is closed. Where do we put this information?

**The Solution:** We use a database to store the data in a structured way. Our system uses a simple, file-based database called SQLite.

Database setup involves creating the "notebook" (the database file) and defining the "pages" or "sections" within it (the tables) where we will store different types of information, such as known faces, visit logs, and emotion records.

## Core Concepts of Database Storage

To understand how our project uses a database, let's look at the key concepts:

1.  **Database File:** Instead of a complex server, SQLite stores the entire database in a single file on your computer (like `customer_visits.db`). This makes it easy to use and move.
2.  **Tables:** Within the database file, data is organized into tables. Think of a table like a spreadsheet, with rows representing individual records (like one customer) and columns representing the different pieces of information about that record (like the customer's ID or face encoding).
3.  **Columns (Fields):** Each column in a table has a name and a data type (like text, numbers, or even binary data like images or face encodings).
4.  **SQL:** We use a language called SQL (Structured Query Language) to interact with the database – to create tables, add data, retrieve data, and update data.

Our project needs tables to store:
*   Information about known individuals, including their face encodings.
*   Images of faces captured during visits.
*   Logs of when people visit and how many times.
*   Records of detected emotions during visits.

## Setting up the Database with `database_setup.py`

The `database_setup.py` script is specifically designed to create the necessary database file and tables if they don't already exist.

To set up the database, you simply need to run this Python script once:

```bash
python database_setup.py
```

**What happens when you run it?**

If the file `customer_visits.db` does not exist in the same directory as the script, it will be created. Then, the script will connect to this database file and execute commands to create the four tables our system needs: `known_faces`, `face_images`, `visits`, and `visit_emotions`. If these tables already exist, the `CREATE TABLE IF NOT EXISTS` command ensures they won't be recreated, preventing errors.

Let's look at the key part of the `database_setup.py` script:

```python
# database_setup.py (partial)
import sqlite3

def setup_database():
    # Connect to the database file. Creates it if it doesn't exist.
    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor() # Get a cursor object to execute commands

    # Create tables... (details below)

    conn.commit() # Save the changes
    conn.close()  # Close the connection

if __name__ == "__main__":
    setup_database()
```

This code first imports the `sqlite3` library. The `setup_database()` function connects to the `customer_visits.db` file. `conn.cursor()` creates an object `c` that we use to send commands to the database. After sending all the commands to create tables, `conn.commit()` saves these changes permanently to the file, and `conn.close()` disconnects from the database. The `if __name__ == "__main__":` block ensures that `setup_database()` is called only when the script is run directly.

## Inside `database_setup.py`: Defining the Tables

The core of the setup script is the SQL commands used to create the tables. These commands are executed using `c.execute()`.

Here's a breakdown of the table creation commands:

### 1. `known_faces` Table

This table stores information about the individuals the system is trained to recognize.

```python
# database_setup.py (partial - inside setup_database function)
# Create tables for known faces, face images, and visits
c.execute('''
    CREATE TABLE IF NOT EXISTS known_faces (
        customer_id TEXT PRIMARY KEY,
        face_encoding BLOB
    )
''')
# ... other table creations ...
```

*   `CREATE TABLE IF NOT EXISTS known_faces`: Creates the table named `known_faces` only if it doesn't exist.
*   `customer_id TEXT PRIMARY KEY`: Defines a column named `customer_id` that stores text (like "ID\_1" or "John\_Doe"). `PRIMARY KEY` means each `customer_id` must be unique and is used to identify rows in this table.
*   `face_encoding BLOB`: Defines a column named `face_encoding` that stores binary data (`BLOB`). This is where we save the numerical "fingerprint" of the face generated by the facial recognition library (which is a NumPy array converted to bytes).

This table is essential for the `sfr.load_known_faces_from_db()` method we saw in [Chapter 1](01_facial_recognition.md), allowing the system to load the encodings it needs to recognize people.

### 2. `face_images` Table

This table stores sample images of detected faces, linked back to the `known_faces` table.

```python
# database_setup.py (partial - inside setup_database function)
# ... known_faces table creation ...
c.execute('''
    CREATE TABLE IF NOT EXISTS face_images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        image BLOB,
        timestamp TEXT,
        emotion TEXT,
        FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
    )
''')
# ... other table creations ...
```

*   `id INTEGER PRIMARY KEY AUTOINCREMENT`: A unique number for each row, automatically increasing (like 1, 2, 3...).
*   `customer_id TEXT`: Stores the ID of the customer this image belongs to.
*   `image BLOB`: Stores the actual image data (as bytes).
*   `timestamp TEXT`: Stores when the image was captured (as text, typically an ISO format string).
*   `emotion TEXT`: Stores the emotion detected in this specific face image.
*   `FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)`: This creates a link between this table and the `known_faces` table. It ensures that a `face_images` record can only refer to a `customer_id` that actually exists in the `known_faces` table.

The `simple_facerec.py` script uses this table to save images of detected faces, especially for new or 'Unknown' individuals, and to store the emotion detected at that specific moment.

### 3. `visits` Table

This table could be used to track visit counts, although the provided code snippets don't explicitly use this table for counting visits *within* the main loop (the `face_images` table and its timestamp are used for 'appearance' logic). It's defined in the setup, likely for future features or alternative visit tracking logic.

```python
# database_setup.py (partial - inside setup_database function)
# ... face_images table creation ...
c.execute('''
    CREATE TABLE IF NOT EXISTS visits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        visit_timestamp TEXT,
        visit_count INTEGER DEFAULT 1,
        FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
    )
''')
# ... visit_emotions table creation ...
```

*   `id INTEGER PRIMARY KEY AUTOINCREMENT`: Unique ID for the visit record.
*   `customer_id TEXT`: The ID of the customer visiting.
*   `visit_timestamp TEXT`: When the visit occurred.
*   `visit_count INTEGER DEFAULT 1`: An optional count, defaulting to 1.
*   `FOREIGN KEY`: Links back to the `known_faces` table.

### 4. `visit_emotions` Table

This table stores the dominant emotion detected for a customer during a specific visit or appearance window.

```python
# database_setup.py (partial - inside setup_database function)
# ... visits table creation ...
c.execute('''
    CREATE TABLE IF NOT EXISTS visit_emotions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        timestamp TEXT,
        dominant_emotion TEXT,
        FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
    )
''')
# ... conn.commit() and conn.close() ...
```

*   `id INTEGER PRIMARY KEY AUTOINCREMENT`: Unique ID for the emotion record.
*   `customer_id TEXT`: The ID of the customer.
*   `timestamp TEXT`: When the emotion was recorded (linked to an appearance).
*   `dominant_emotion TEXT`: The most frequent emotion detected for that customer during a short time window.
*   `FOREIGN KEY`: Links back to the `known_faces` table.

The `simple_facerec.py` script uses this table (specifically in the `update_dominant_emotion` method) to record the prevailing emotion for a recognized person during an appearance detected within the video stream.

This setup provides the structure needed to store all the data our system collects: the identities of known people, their face data, sample images, and records of their visits and associated emotions.

## How the Database Interacts with the System

As we saw in [Chapter 1](01_facial_recognition.md), the `SimpleFacerec` class uses the database:
*   `load_known_faces_from_db()` reads face encodings from the `known_faces` table into memory when the system starts.
*   When an "Unknown" face is detected, the system assigns it a new ID (like "ID\_1") and saves its encoding into the `known_faces` table and a sample image into the `face_images` table using methods like `save_known_faces_to_db()` and `save_face_image()`.
*   The system also saves the detected emotion and timestamp into the `face_images` table and calculates/saves the dominant emotion into the `visit_emotions` table.

The database acts as the system's long-term memory, allowing it to learn new faces and accumulate historical data about visits and emotions over time.

## Conclusion

In this chapter, we established the foundation for data storage by setting up the SQLite database. We learned about the role of the `database_setup.py` script, the concept of tables, and the specific structure (columns and their types) of the `known_faces`, `face_images`, `visits`, and `visit_emotions` tables. This database provides the persistent storage needed for our system to remember individuals and log their interactions.

With the ability to recognize faces (Chapter 1), capture video (Chapter 2), and store information persistently (Chapter 3), our system has the core components for identification and tracking. The next crucial piece is understanding and analyzing the emotional states of the detected individuals. In the next chapter, we will explore [Emotion Model Loading](04_emotion_model_loading.md) and how our system adds the ability to detect emotions to the recognized faces.

[Emotion Model Loading](04_emotion_model_loading.md)

