# Chapter 6: Visit Tracking

## From Recognition to Relationship Building

In [Chapter 5: Database Storage](05_database_storage.md), we learned how our system stores facial data. Now, let's explore how it transforms that data into valuable customer insights by tracking visits - like a digital concierge remembering every guest's history!

## Why Visit Tracking Matters

Imagine you own a cafe and want to:
1. Recognize when regular customers arrive
2. Know how often they visit
3. Understand their typical moods

Our visit tracking system makes this possible by:
- Recording timestamps for each recognized face
- Counting visit frequencies
- Associating emotions with visits

```mermaid
flowchart TD
    A[Recognized Face] --> B[Log Visit Time]
    B --> C[Update Visit Count]
    C --> D[Record Emotion]
```

## How Visit Tracking Works: A Simple Example

When "Alice" enters your store:

1. **Detection**: Camera spots Alice's face
2. **Recognition**: Matches her face encoding
3. **Tracking**: Logs the visit with timestamp
4. **Emotion**: Notes her current mood (e.g., "Happy")

## The Visit Tracking Workflow

### 1. Detecting a New Visit
When a known face appears, we check if it's a new visit:

```python
def is_new_visit(customer_id):
    last_visit = get_last_visit_time(customer_id)
    if not last_visit or (datetime.now() - last_visit) > timedelta(hours=1):
        return True
    return False
```
This prevents logging multiple visits if someone briefly steps out.

### 2. Logging the Visit
We record the visit in our database:

```python
def log_visit(customer_id):
    timestamp = datetime.now().isoformat()
    conn.execute('INSERT INTO visits VALUES (?, ?, 1)', 
                (customer_id, timestamp))
    conn.commit()
```
Think of this like punching a time clock.

### 3. Updating Visit Count
We keep a running total of visits:

```python
def update_visit_count(customer_id):
    conn.execute('UPDATE visits SET visit_count = visit_count + 1 WHERE customer_id = ?',
                (customer_id,))
```

## Under the Hood: What Happens During a Visit

```mermaid
sequenceDiagram
    participant Camera
    participant Tracker
    participant Database
    
    Camera->>Tracker: Detects known face
    Tracker->>Database: Checks last visit time
    Database-->>Tracker: Returns timestamp
    Tracker->>Database: Logs new visit (if needed)
    Tracker->>Database: Updates emotion record
```

## Real-World Analogy

Our visit tracker works like a VIP host at a nightclub:
1. **Spotting Guests**: Recognizing familiar faces at the door
2. **Logging Arrivals**: Marking down entry times
3. **Remembering Preferences**: Noting moods for better service

## Key Implementation Details

The visit tracking magic happens in `simple_facerec.py`:

```python
class SimpleFacerec:
    def detect_known_faces(self, frame):
        # ... face detection logic ...
        
        if recognized_face:
            if self.is_new_visit(face_id):
                self.log_visit(face_id)
                self.save_emotion(face_id, current_emotion)
```

## What's Next?

Now that we understand visit tracking, we'll explore how the system displays facial recognition results in [Chapter 7: Image Display](07_image_display.md). You'll learn how to create a user-friendly interface that shows real-time detection!

