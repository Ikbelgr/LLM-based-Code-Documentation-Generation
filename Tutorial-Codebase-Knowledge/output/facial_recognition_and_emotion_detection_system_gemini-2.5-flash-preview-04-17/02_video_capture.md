# Chapter 2: Video Capture

Welcome back! In [Chapter 1: Facial Recognition](01_facial_recognition.md), we learned how our system uses the `SimpleFacerec` class to identify faces based on their unique features. We explored the core concepts of face detection, encoding, and comparison, and saw how the `sfr.detect_known_faces()` method takes an image frame and returns who is in it.

But where do these image frames come from? Our system isn't just processing single photos; it's designed to work with a live video stream. This is where the concept of "Video Capture" comes in.

## What is Video Capture?

Imagine you're watching a movie or looking at a live feed from a security camera. What you're seeing is a rapid sequence of still images, called *frames*, displayed one after another. If these frames are shown fast enough (typically 24-30 frames per second), your brain perceives continuous motion.

Video capture is simply the process of accessing a video source (like a webcam or a video file) and extracting these individual frames so they can be processed.

**The Problem:** How do we get a steady stream of images from a camera into our Python program, one by one, so our facial recognition system can analyze them?

**The Solution:** We use a library like OpenCV (`cv2`) which provides easy-to-use tools to connect to cameras, read frames, and even display them.

In our project, the `video_capture.py` script is responsible for this. It acts as the main loop that constantly grabs frames from the camera, sends them to the `SimpleFacerec` object for processing, and then displays the results back to the user.

## Core Concepts of Video Capture

To get a live video stream, we need to understand a few key ideas:

1.  **Accessing the Camera:** We need to tell the computer to open a connection to a specific camera device (like your built-in laptop webcam or an external USB camera).
2.  **Reading Frames:** Once connected, we need a way to repeatedly ask the camera for the *next* available image frame.
3.  **Processing Loop:** Since video is a continuous stream, we need a loop that keeps reading frames, processing them, and displaying them until we decide to stop.
4.  **Displaying Output:** We need to show the processed frames (with face boxes and labels drawn on them) in a window so the user can see what the system is doing.
5.  **Stopping the Stream:** We need a way to gracefully close the camera connection and the display window when the user is done.

## Using OpenCV for Video Capture

OpenCV (`cv2`) is the standard library for computer vision tasks, and it makes video capture straightforward. Here's how we use it in our project, building upon the `SimpleFacerec` class from [Chapter 1](01_facial_recognition.md).

Let's look at the structure of the `video_capture.py` file.

First, we import what we need:

```python
# video_capture.py (partial)
import cv2 # OpenCV library for video/image processing
from simple_facerec import SimpleFacerec # Our facial recognition class
```

We need an instance of our facial recognition system and load the faces it should recognize.

```python
# video_capture.py (partial)
# Initialize the facial recognition class
sfr = SimpleFacerec()

# Load known faces from the database
# (We will cover Database Setup in Chapter 3)
sfr.load_known_faces_from_db()
```
*(Note: `sfr.load_known_faces_from_db()` connects to a database which we'll detail in [Chapter 3: Database Setup](03_database_setup.md). For now, just know it prepares `sfr` to recognize people it knows).*

Next, we initialize the video capture object:

```python
# video_capture.py (partial)
# Initialize video capture
# 0 refers to the default camera (usually your built-in webcam)
video_capture = cv2.VideoCapture(0)
```
The line `video_capture = cv2.VideoCapture(0)` creates a `VideoCapture` object. The `0` inside the parentheses tells OpenCV to use the *default* camera connected to your computer. If you had multiple cameras, you might use `1`, `2`, etc.

Now, the main part: the processing loop.

```python
# video_capture.py (partial)
while True:
    # Read a single frame from the video capture
    ret, frame = video_capture.read()

    # Check if the frame was read successfully
    if not ret:
        print("Error: Could not read frame.")
        break # Exit the loop if frame reading failed

    # --- Processing the frame (explained below) ---
    # Detect faces and emotions using our SimpleFacerec object
    face_locations, face_ids, emotions = sfr.detect_known_faces(frame)

    # Draw face boxes and display labels on the frame
    for (top, right, bottom, left), name, emotion in zip(face_locations, face_ids, emotions):
        # Draw a rectangle around the face
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)

        # Prepare the label text (Name: Emotion)
        label = f"{name}: {emotion}"
        # Put the label text near the face box
        cv2.putText(frame, label, (left + 6, bottom + 25), cv2.FONT_HERSHEY_DUPLEX, 0.5, (0, 255, 0), 1)

    # Display the processed frame in a window
    cv2.imshow("Video", frame)

    # --- Stopping the loop (explained below) ---
    # Check for a key press
    # cv2.waitKey(1) waits for 1 millisecond for a key event
    # 0xFF == ord('q') checks if the pressed key is 'q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break # Exit the loop if 'q' is pressed
```

Let's break down the loop:

1.  `while True:`: This creates an infinite loop, meaning it will keep running until explicitly told to stop.
2.  `ret, frame = video_capture.read()`: This is the core of reading a frame.
    *   `video_capture.read()` attempts to read the next frame from the camera.
    *   It returns two values:
        *   `ret` (a boolean): `True` if the frame was read successfully, `False` otherwise.
        *   `frame` (a NumPy array): The image data for the frame if successful, otherwise `None`.
3.  `if not ret: ... break`: This checks if `read()` failed (e.g., camera disconnected) and breaks the loop if it did.
4.  `face_locations, face_ids, emotions = sfr.detect_known_faces(frame)`: This is where we use the logic from [Chapter 1](01_facial_recognition.md). We pass the captured `frame` to our `sfr` object, and it returns the locations of faces it found, the IDs it identified, and the detected emotions.
5.  The `for` loop iterates through the results: For each detected face, it gets its location (`top`, `right`, `bottom`, `left`), the identified `name` (`face_id`), and the `emotion`.
6.  `cv2.rectangle(...)`: This draws a red box around the face on the `frame`.
7.  `cv2.putText(...)`: This draws the `label` (like "Person\_1: Happy" or "Unknown: Neutral") near the face box on the `frame`. The colors and font are specified here.
8.  `cv2.imshow("Video", frame)`: This displays the `frame` (now with boxes and labels drawn on it) in a window titled "Video". This function needs to be called repeatedly inside the loop to update the display with each new processed frame.
9.  `cv2.waitKey(1) & 0xFF == ord('q')`: This handles user input to stop the program.
    *   `cv2.waitKey(1)` waits for 1 millisecond for a key press. If a key is pressed, it returns its ASCII value; otherwise, it returns -1.
    *   `ord('q')` gets the ASCII value of the 'q' key.
    *   The `& 0xFF` is a bitwise operation often used to ensure compatibility across different systems, essentially masking the result to get the lower 8 bits, which contain the key code.
    *   The comparison checks if the pressed key was 'q'.
10. `break`: If the 'q' key was pressed, this exits the `while True` loop.

Finally, after the loop finishes (either by pressing 'q' or if `read()` fails), we need to release the camera and close the display windows:

```python
# video_capture.py (partial)
# Release the video capture object
video_capture.release()

# Close all OpenCV windows
cv2.destroyAllWindows()
```
`video_capture.release()` frees up the camera hardware so other applications can use it. `cv2.destroyAllWindows()` closes the window created by `cv2.imshow()`. It's important to call these cleanup functions.

## Inside Video Capture (Conceptual)

When you call `cv2.VideoCapture(0)`, OpenCV communicates with your operating system to find and connect to the camera device identified by index `0`. This sets up an internal pipeline to receive image data from the camera sensor.

When you call `video_capture.read()`, OpenCV requests the next available frame from this pipeline. The camera hardware captures light, converts it into digital image data, and sends it to the computer. OpenCV reads this data, decodes it into a format it understands (like a NumPy array representing the image pixels), and returns it as the `frame`.

The `while True` loop ensures that as soon as one frame is read and processed, the system immediately tries to read the next one, creating the illusion of a live video stream. The speed at which this loop runs depends on your computer's processing power and the camera's frame rate.

## Conclusion

In this chapter, we explored the crucial step of capturing video frames from a camera using OpenCV. We saw how `cv2.VideoCapture` connects to the camera and how the `read()` method retrieves individual frames. We also learned how to create a processing loop to handle a continuous video stream, display the results using `cv2.imshow`, and stop the process gracefully.

This establishes the input pipeline for our system: getting the raw image data from the real world. This data is then fed into the facial recognition logic we discussed in [Chapter 1](01_facial_recognition.md).

Now that we know how to get the frames and process them for facial recognition, the next logical step is to understand where the information about "known faces" comes from and how new faces are saved. In the next chapter, we will dive into [Database Setup](03_database_setup.md) and how our project uses a simple database to manage known individuals and their face encodings.

[Database Setup](03_database_setup.md)

