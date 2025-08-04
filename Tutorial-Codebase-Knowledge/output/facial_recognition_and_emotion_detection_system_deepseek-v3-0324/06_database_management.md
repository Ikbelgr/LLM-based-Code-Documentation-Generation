# Chapter 6: Database Management

## The Memory Behind Facial Recognition

Following our exploration of [Model Loading](05_model_loading.md), we now reach the system's long-term memory - the database that stores customer identities, visit records, and emotional insights. Imagine a concierge who not only recognizes you but remembers your past visits and moods. Our database serves this exact purpose, digitally.

## Why Database Management Matters

1. **Customer Recognition**: Stores facial encodings for instant identification
2. **Visit History**: Tracks each customer's interactions over time
3. **Emotion Analysis**: Records emotional trends for service improvement

## Key Concepts in Database Management

### 1. Database Structure
Our SQLite database organizes data into four related tables:

```mermaid
erDiagram
    KNOWN_FACES ||--o{ FACE_IMAGES : "1-to-many"
    KNOWN_FACES ||--o{ VISITS : "1-to-many"
    KNOWN_FACES ||--o{ VISIT_EMOTIONS : "1-to-many"
    
    KNOWN_FACES {
        string customer_id PK
        blob face_encoding
    }
    FACE_IMAGES {
        int id PK
        string customer_id FK
        blob image
        string timestamp
        string emotion
    }
    VISITS {
        int id PK
        string customer_id FK
        string visit_timestamp
        int visit_count
    }
    VISIT_EMOTIONS {
        int id PK
        string customer_id FK
        string timestamp
        string dominant_emotion
    }
```

### 2. Storing Face Encodings
Each customer's facial signature gets saved as a compact binary blob:

```python
# Convert numpy array to database-friendly format
encoding_blob = face_encoding.tobytes()

# Save to database
cursor.execute('''
    INSERT INTO known_faces (customer_id, face_encoding)
    VALUES (?, ?)
''', (customer_id, encoding_blob))
```

This stores the 128-dimensional face encoding for future recognition.

### 3. Recording Visits
We track each customer appearance with timestamp:

```python
# Record new visit
now = datetime.now().isoformat()
cursor.execute('''
    INSERT INTO visits (customer_id, visit_timestamp)
    VALUES (?, ?)
''', (customer_id, now))
```

The system automatically increments visit counts for returning customers.

## How Database Operations Work

```mermaid
sequenceDiagram
    participant FR as Facial Recognition
    participant DB as Database
    participant EM as Emotion Detection
    
    FR->>DB: Query face encodings
    DB->>FR: Return matching encodings
    EM->>DB: Store emotion results
    FR->>DB: Record new visit
```

1. Recognition system queries known faces
2. Database returns stored encodings
3. Emotion results save to database
4. New visits get recorded

## Implementation in Our System

The database operations are handled in `simple_facerec.py`:

```python
def save_face_image(self, customer_id, face_image, timestamp, emotion):
    # Convert image to storable format
    _, img_encoded = cv2.imencode('.jpg', face_image)
    
    # Save to database
    conn = sqlite3.connect('customer_visits.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO face_images 
        (customer_id, image, timestamp, emotion)
        VALUES (?, ?, ?, ?)
    ''', (customer_id, img_encoded.tobytes(), 
          timestamp.isoformat(), emotion))
    conn.commit()
    conn.close()
```

Key operations:
1. Converts face image to JPEG format
2. Opens database connection
3. Executes parameterized SQL query
4. Commits changes safely

## Real-World Example: Customer Recognition

Imagine a returning customer:
1. System detects face and generates encoding
2. Queries database for matches
3. Finds existing customer record
4. Updates visit count and records current emotion
5. Displays personalized greeting

```python
# During recognition
if customer_in_database(customer_id):
    update_visit_count(customer_id)
    record_emotion(customer_id, current_emotion)
    show_welcome_back(customer_id)
```

## Conclusion

You've now seen how database management serves as the memory center of our facial recognition system, storing identities, tracking visits, and recording emotional insights. We've covered database structure, face encoding storage, and visit tracking - completing our system's ability to remember and recognize customers over time.

In our next chapter, we'll explore how these components come together for [Visit Tracking](07_visit_tracking.md).

