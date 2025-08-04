# Chapter 5: Database Storage

## From Recognition to Remembrance

In [Chapter 4](04_face_encoding_management.md), we learned how faces are converted into digital fingerprints. Now, let's explore how our system remembers these identities and their emotional journeys - like a digital diary that never forgets a face!

## Why We Need Database Storage

Imagine running a cafe where you want to:
1. Recognize regular customers instantly
2. Remember their typical moods
3. Track how often they visit

Our SQLite database makes this possible by securely storing:
- Face encodings (digital fingerprints)
- Visit timestamps
- Emotional snapshots

```mermaid
flowchart TD
    A[Face Detection] --> B[Store Encoding]
    C[Emotion Analysis] --> D[Store Mood Data]
    B & D --> E[SQLite Database]
```

## Database Structure: The Digital Filing Cabinet

Our system uses four main tables:

### 1. known_faces
Stores customer IDs and their face encodings (the "photo album")

```python
CREATE TABLE known_faces (
    customer_id TEXT PRIMARY KEY,
    face_encoding BLOB  # The 128-number fingerprint
)
```

### 2. face_images
Keeps sample images with timestamps and emotions (the "mood diary")

```python
CREATE TABLE face_images (
    customer_id TEXT,
    image BLOB,          # Actual face photo
    timestamp TEXT,      # When it was taken
    emotion TEXT         # How they felt
)
```

### 3. visits
Tracks each customer's check-ins (the "guest book")

```python
CREATE TABLE visits (
    customer_id TEXT,
    visit_timestamp TEXT,
    visit_count INTEGER  # Total visits
)
```

### 4. visit_emotions
Records dominant emotions per visit (the "emotional timeline")

## How Data Flows Into the Database

When the system detects a face:

```mermaid
sequenceDiagram
    participant Camera
    participant Processor
    participant Database
    
    Camera->>Processor: New face detected
    Processor->>Database: Store encoding (if new)
    Processor->>Database: Log visit timestamp
    Processor->>Database: Save emotion data
```

## Key Operations Made Simple

### Saving a New Face
```python
def save_new_face(customer_id, encoding):
    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor()
    c.execute('INSERT INTO known_faces VALUES (?, ?)', 
              (customer_id, encoding.tobytes()))
    conn.commit()
    conn.close()
```
This stores the face encoding like saving a new contact in your phone.

### Logging a Visit
```python
def log_visit(customer_id):
    timestamp = datetime.now().isoformat()
    c.execute('INSERT INTO visits VALUES (?, ?, 1)', 
              (customer_id, timestamp))
```
Think of this like punching a time clock for each customer visit.

### Recording Emotions
```python
def save_emotion(customer_id, emotion):
    c.execute('INSERT INTO visit_emotions VALUES (?, ?, ?)',
              (customer_id, datetime.now(), emotion))
```
This creates a mood timeline similar to a therapist's session notes.

## Real-World Analogy

Our database works like an ultra-organized hotel concierge:
1. **Registration**: Takes your photo for records (face encodings)
2. **Check-ins**: Notes each visit (timestamps)
3. **Service Tracking**: Remembers your preferences (emotion history)

## Under the Hood

The `SimpleFacerec` class handles database operations through:

```python
class SimpleFacerec:
    def __init__(self):
        self.load_known_faces_from_db()  # Load existing data at startup

    def save_known_faces_to_db(self):
        # Saves all known encodings to database
        for id, encodings in zip(self.known_face_ids, self.known_face_encodings):
            # ... database save logic ...
```

## What's Next?

Now that we understand how data is stored, we'll explore how visit tracking works in [Chapter 6: Visit Tracking](06_visit_tracking.md). You'll learn how the system recognizes returning customers and analyzes their visit patterns!

