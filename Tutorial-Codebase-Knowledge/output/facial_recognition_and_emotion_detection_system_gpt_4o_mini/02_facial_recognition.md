# Chapter 2: Facial Recognition

Building on the foundation we established in the previous chapter, where we set up our database, we now turn our attention to a critical component of our project: Facial Recognition. This technology allows our system to identify and verify individuals in images or video frames, enhancing the customer experience in various applications, such as retail environments.

## Use Case: Customer Identification

Imagine a retail store that wants to recognize its customers as they walk in. By implementing facial recognition, the store can greet returning customers by name, suggest products based on past purchases, and analyze customer emotions during their shopping experience. This personalized interaction can significantly enhance customer satisfaction and loyalty.

## Key Concepts of Facial Recognition

To effectively understand facial recognition, we will break it down into the following key concepts:

### 1. Face Detection

Face detection is the first step in recognizing a face. It involves identifying the location of faces within an image. This can be thought of as scanning a picture to find where the faces are.

### 2. Face Encoding

Once a face is detected, it is transformed into a numerical representation known as a face encoding. This encoding is unique to each face and is what we use to compare against known faces stored in our database.

### 3. Face Comparison

The final step is comparing the detected face encoding with the encodings of known faces in our database. If a match is found, we can confirm the identity of the person.

## Implementing Facial Recognition

Now that we understand the concepts, let’s see how to implement facial recognition using the `face_recognition` library in Python.

### Step 1: Load Known Faces

First, we need to load the known faces from our database. This is done using the following code:

```python
import sqlite3
import face_recognition
import numpy as np

class SimpleFacerec:
    def __init__(self):
        self.known_face_encodings = []
        self.known_face_ids = []

    def load_known_faces_from_db(self):
        conn = sqlite3.connect('customer_visits.db')
        c = conn.cursor()
        c.execute('SELECT customer_id, face_encoding FROM known_faces')
        rows = c.fetchall()
        for row in rows:
            person_id = row[0]
            encoding = np.frombuffer(row[1], dtype=np.float64)
            self.known_face_ids.append(person_id)
            self.known_face_encodings.append(encoding)
        conn.close()
```

In this code, we connect to our SQLite database to fetch customer IDs and their corresponding face encodings. Each encoding is converted back from a binary format into a NumPy array for further processing.

### Step 2: Detect and Recognize Faces

Next, we will detect faces in a given frame and match them against the known face encodings:

```python
def detect_known_faces(self, frame):
    rgb_frame = frame[:, :, ::-1]  # Convert BGR to RGB
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    face_ids = []

    for face_encoding in face_encodings:
        matches = face_recognition.compare_faces(self.known_face_encodings, face_encoding)
        name = "Unknown"

        if True in matches:
            first_match_index = matches.index(True)
            name = self.known_face_ids[first_match_index]

        face_ids.append(name)

    return face_locations, face_ids
```

This function takes a video frame, detects faces, and compares the encodings of detected faces with the known faces. It returns the locations of the faces and their corresponding IDs.

### Internal Workflow

When a new image is processed for facial recognition, the following steps occur:

1. **Capture Frame**: The system captures a frame from the video feed.
2. **Convert Color**: The captured frame is converted from BGR to RGB format.
3. **Detect Faces**: The system detects faces in the frame.
4. **Encode Faces**: Each detected face is encoded into a numerical representation.
5. **Compare with Database**: The encodings are compared against the known faces stored in the database.
6. **Identify Faces**: If matches are found, the corresponding IDs are returned.

```mermaid
sequenceDiagram
    participant U as User
    participant V as Video Frame
    participant F as Face Detection
    participant D as Database
    participant C as Comparison

    U->>V: Capture frame
    V->>F: Detect faces
    F->>C: Encode faces
    C->>D: Compare with known faces
    D-->>C: Return matching IDs
    C-->>U: Display identified faces
```

### Step 3: Putting It All Together

Now, let’s see how we can use our `SimpleFacerec` class to recognize faces from a video feed.

```python
import cv2

video_capture = cv2.VideoCapture(0)
sfr = SimpleFacerec()
sfr.load_known_faces_from_db()

while True:
    ret, frame = video_capture.read()
    face_locations, face_ids = sfr.detect_known_faces(frame)

    for (top, right, bottom, left), name in zip(face_locations, face_ids):
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
        cv2.putText(frame, name, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

    cv2.imshow("Video", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

video_capture.release()
cv2.destroyAllWindows()
```

In this code snippet, we set up a video capture from the webcam, load known faces from the database, and continuously read frames. For each frame, we detect and recognize faces, drawing rectangles around them and displaying their names.

## Conclusion

In this chapter, we explored the concept of facial recognition, breaking it down into key components: face detection, encoding, and comparison. We implemented a simple facial recognition system using the `face_recognition` library, allowing us to recognize customers in real-time video feeds. 

With this foundation in place, we will next delve into emotion detection, which will enhance our understanding of customer interactions. Join me in the next chapter: [Emotion Detection](03_emotion_detection.md).

