# Chapter 4: Database Setup and Management
In the previous chapter, we explored the [Emotion Detection Model](03_emotion_detection_model.md) and understood how it analyzes facial expressions to determine the emotional state of an individual. Now, let's dive deeper into the Database Setup and Management, a crucial component of the `Facial__RRecognition____Emotion__Detection-System` project.

## Understanding Database Setup and Management
The Database Setup and Management is responsible for creating and managing the SQLite database used to store customer visit data and facial information. This component is essential for storing and retrieving data used by the Facial Recognition System and Emotion Detection Model.

Let's consider a simple use case: a retail store wants to track customer visits and analyze their emotions. The Database Setup and Management component ensures that the customer visit data and facial information are stored securely and can be retrieved efficiently.

## Key Concepts
To understand the Database Setup and Management, we need to break it down into key concepts:

1. **Database Schema**: The database schema defines the structure of the database, including the tables and relationships between them.
2. **Data Storage**: The database stores customer visit data, including facial information, timestamps, and emotions.
3. **Data Retrieval**: The database provides a mechanism for retrieving stored data, such as customer visit history and emotional state.

## Database Schema
The database schema is defined in the `database_setup.py` file. The relevant tables for customer visit tracking are `known_faces`, `face_images`, `visits`, and `visit_emotions`.

```python
c.execute('''
    CREATE TABLE IF NOT EXISTS known_faces (
        customer_id TEXT PRIMARY KEY,
        face_encoding BLOB
    )
''')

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

c.execute('''
    CREATE TABLE IF NOT EXISTS visits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        visit_timestamp TEXT,
        visit_count INTEGER DEFAULT 1,
        FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
    )
''')

c.execute('''
    CREATE TABLE IF NOT EXISTS visit_emotions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        timestamp TEXT,
        dominant_emotion TEXT,
        FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
    )
''')
```

These tables store customer facial information, visit data, and emotional state. The `known_faces` table stores the facial encodings of known customers, while the `face_images` table stores the face images with timestamps and emotions. The `visits` table tracks customer visits, and the `visit_emotions` table stores the dominant emotions for each visit.

## Data Storage and Retrieval
The `SimpleFacerec` class in `simple_facerec.py` provides methods for storing and retrieving data from the database.

```python
def save_face_image(self, customer_id, face_image, timestamp, emotion_label):
    _, img_encoded = cv2.imencode('.jpg', face_image)
    img_blob = img_encoded.tobytes()

    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor()
    c.execute(
        'INSERT INTO face_images (customer_id, image, timestamp, emotion) VALUES (?, ?, ?, ?)',
        (customer_id, img_blob, timestamp.isoformat(), emotion_label)
    )
    conn.commit()
    conn.close()
```

This code saves a face image with a timestamp and emotion label to the `face_images` table.

## Internal Implementation
Here's a high-level overview of the internal implementation:

```mermaid
sequenceDiagram
    participant SFR as SimpleFacerec
    participant DB as Database

    SFR->>DB: save_face_image(customer_id, face_image, timestamp, emotion)
    DB->>DB: store face image in face_images table
    SFR->>DB: update_dominant_emotion(customer_id, emotion)
    DB->>DB: store dominant emotion in visit_emotions table
```

In this sequence diagram, the `SimpleFacerec` component saves a face image and updates the dominant emotion in the database.

## Example Use Case
To use the Database Setup and Management component, we can create an instance of the `SimpleFacerec` class and call the `detect_known_faces` method.

```python
sfr = SimpleFacerec()
sfr.load_known_faces_from_db()
face_locations, face_ids, emotions = sfr.detect_known_faces(frame)
```

This code detects faces in the `frame`, identifies the individuals, and detects their emotions. The detected data is then stored in the database.

## Viewing Database Contents
To view the contents of the database, we can use the `view_db_contents.py` script.

```python
def view_database():
    # Connect to the database
    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor()

    # Query to get the customer_id, emotion, timestamp, and image from face_images
    c.execute("SELECT customer_id, emotion, timestamp, image FROM face_images")
    face_image_rows = c.fetchall()

    # Process face_images data
    for row in face_image_rows:
        customer_id = row[0]
        emotion = row[1]
        timestamp = row[2]
        image_blob = row[3]

        # Decode and display a sample image
        img_array = np.frombuffer(image_blob, np.uint8)
        image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        cv2.imshow(f"Customer {customer_id}", image)
        cv2.waitKey(1000)  # Display the image for 1 second
        cv2.destroyAllWindows()
```

This code retrieves the customer visit data and facial information from the database and displays the images.

## Conclusion
In this chapter, we explored the Database Setup and Management component and understood how it creates and manages the SQLite database used to store customer visit data and facial information. We broke down the component into key concepts, explained how it works, and walked through the internal implementation. In the next chapter, we will conclude the tutorial and provide guidance on how to integrate the `Facial__RRecognition____Emotion__Detection-System` project into a real-world application.

