# Chapter 3: Image Display
In the previous chapter, [Facial Recognition](02_facial_recognition.md), we learned how to identify and verify individuals based on their facial features. Now, let's talk about how to display an image using OpenCV, showing customer information.

Imagine you are building a system that can detect faces and emotions from a video stream and display the customer's information. The first step in this process is to capture and process the video frames, which we covered in [Video Processing](01_video_processing.md). The next step is to identify the faces in the video frames and verify their identities, which we covered in [Facial Recognition](02_facial_recognition.md). Now, we need to display the customer's information, which is where Image Display comes in.

## Motivation
Image Display is a crucial component of the `Facial__recognition____Emotion__Detection-System` project. It allows us to showcase the customer's information, such as their name, visit history, and emotions, in a user-friendly manner. By displaying this information, businesses can improve customer experience and satisfaction.

## Key Concepts
To understand Image Display, we need to break it down into key concepts:

* **Image Loading**: This is the process of loading an image from a file or a video frame.
* **Image Display**: This is the process of displaying the loaded image on the screen.

## Using Image Display
To use Image Display, we can follow these steps:
```python
import cv2

# Load the image
image = cv2.imread("customer_image.jpg")

# Display the image
cv2.imshow("Customer Information", image)
cv2.waitKey(0)
cv2.destroyAllWindows()
```
In this example, we load an image from a file and display it on the screen using OpenCV. The `cv2.imshow` function is used to display the image, and the `cv2.waitKey` function is used to wait for a key press.

## Internal Implementation
To understand what's under the hood, let's take a look at the internal implementation of Image Display. Here's a simple sequence diagram:
```mermaid
sequenceDiagram
    participant Image Loader as Image Loader
    participant Image Display as Image Display
    participant OpenCV as OpenCV

    Image Loader->>Image Display: Load image
    Image Display->>OpenCV: Display image
    OpenCV->>Image Display: Display image on screen
```
In this diagram, we can see that the Image Loader loads the image and passes it to the Image Display component. The Image Display component then uses OpenCV to display the image on the screen.

Let's dive deeper into the code for the internal implementation. In the `image_display.py` file, we have a function called `display_image` that handles Image Display. Here's an example of how to use this function:
```python
from image_display import display_image

# Load the image
image = cv2.imread("customer_image.jpg")

# Display the image
display_image(image)
```
In this example, we load an image from a file and pass it to the `display_image` function, which displays the image on the screen.

## Conclusion
In this chapter, we learned about Image Display and how it is used to showcase customer information. We covered the key concepts of Image Loading and Image Display, and we saw an example of how to use OpenCV to display an image. We also took a look at the internal implementation of Image Display and saw an example of how to use the `display_image` function. In the next chapter, we will talk about [Function Invocation](04_function_invocation.md).

