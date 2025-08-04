# Chapter 2: Image Handling & Pixels

In [Chapter 1: Projects](01_projects.md), we learned how QuPath Projects help organize your study, bringing together image files and associated data. Now, let's dive deeper into the core component of any analysis: the digital image itself.

Imagine you're about to paint. Before you start mixing colors or applying brushstrokes, you need to understand your materials: the type of paint (oil, watercolor), the colors available (red, blue, yellow), and the surface you're painting on (canvas, paper). Similarly, before performing complex analysis in QuPath, it's crucial to grasp the fundamentals of how digital images are represented and handled. This chapter covers these core concepts: pixels as the basic units, image channels, separating stains with color deconvolution, and pixel calibration. Understanding these is like knowing your paints and canvas – essential for accurate display, measurement, and ultimately, meaningful results.

## Pixels: The Digital Canvas

Digital images, whether from a microscope or a camera, are fundamentally composed of **pixels** (picture elements).

### Visualizing Pixels

When you zoom far into a digital image, you typically see it break down into small squares, each displaying a single color.

:::{figure} ../../images/pixels_zoom.png
:align: center
:class: mid-image shadow-image

Zooming in reveals individual pixels, often shown as squares. *(Left: Low magnification, Right: High magnification)*
:::

However, this "square" is just a common way to *visualize* a pixel. For the computer, and for analysis, a pixel is simply a **numerical value** stored at a specific location within a grid or matrix that makes up the image. The visual color is assigned later for our interpretation.

:::{figure} ../../images/magnified_pixels.png
:align: center
:class: mid-image shadow-image

An image viewed normally (left) and with its underlying grid of pixel values highlighted (right). Analysis works on the values.
:::

### Pixel Values vs. Display Color: Lookup Tables (LUTs)

How does a pixel's numerical value turn into a color on your screen? Through a **Lookup Table (LUT)**. A LUT acts like a dictionary, mapping each possible pixel value (or range of values) to a specific display color.

For a simple grayscale image, the LUT might map 0 to black, 255 to white, and all values in between to corresponding shades of gray.

:::{figure} ../../images/luts_orig.png
:align: center
:class: mid-image shadow-image

An image (left, center) and its grayscale LUT (right). Each pixel's value (0-255) finds its corresponding gray shade in the LUT.
:::

Crucially, changing the LUT changes the *appearance* (brightness, contrast, color scheme) without altering the underlying pixel *values*. This is vital for scientific imaging, where the raw data must be preserved.

:::{figure} ../../images/luts_brighter.png
:align: center
:class: mid-image shadow-image

Changing the LUT makes the image appear brighter, but the pixel values remain unchanged.
:::

You can even use LUTs that assign colors instead of just grays, sometimes called "pseudo-coloring".

:::{figure} ../../images/luts_fire.png
:align: center
:class: mid-image shadow-image

Using a 'Fire' LUT to visualize the same pixel values with color.
:::

:::{warning}
**Analysis vs. Photo Editing**
Standard photo editing software often changes pixel values directly when you adjust brightness or contrast. This is fine for aesthetics but compromises the data for scientific measurement. QuPath, like most scientific image analysis software, modifies the display (via LUTs) while preserving the original pixel values whenever possible.
:::

::::{admonition} A Pixel is Not *Really* a Little Square
While visualizing pixels as squares is common and useful (it reminds us the image has finite detail), it's not the only way. Some software uses *interpolation* (like bilinear interpolation) to smooth the transitions between pixels when zoomed in. QuPath offers this in {menuselection}`Edit --> Preferences...`, but the default 'square' (nearest-neighbor) view is generally recommended as it more accurately reflects the raw data structure.

:::{figure} ../../images/interpolation.png
:align: center
:class: mid-image shadow-image
Nearest-neighbor ('square') interpolation (left) vs. Bilinear interpolation (right).
:::
::::

## From Pixels to Microns: Calibration

Pixels themselves are just numbers in a grid. To relate them to the real world – the size of cells, tissues, or structures – we need **pixel calibration**. This tells us the physical size (usually in micrometers, µm) represented by the width and height of a single pixel.

### How Big is a Pixel?

Imagine taking a photo of a ruler. By counting how many pixels span a known distance (e.g., 1 cm), you can calculate the size of one pixel. If 1618 pixels cover 10 cm (100,000 µm), then one pixel's width is approximately 100,000 µm / 1618 ≈ 61.8 µm.

:::{figure} ../../images/ruler.jpg
:align: center
:class: shadow-image full-image
A line spanning 1618 pixels corresponds to 10 cm on the ruler, allowing pixel size calculation.
:::

In microscopy, this calibration comes from the combination of the objective lens magnification, camera sensor properties, and any additional optics. Usually, pixel width and height are the same, but not always.

### Where Does QuPath Find Pixel Size?

Ideally, the microscope or scanner saves the pixel size information directly into the image file metadata when the image is acquired. QuPath, using libraries like OpenSlide and Bio-Formats (see [Supported image formats](../intro/formats.md)), attempts to read this information when opening an image. If successful, the pixel size (e.g., "Pixel size: 0.25 x 0.25 µm") is displayed in the {guilabel}`Image` tab in the top-left panel and used for all measurements.

:::{warning}
**Trust, but Verify!**
Pixel size metadata can be missing, incorrect, or lost if the image is converted to a format that doesn't support it (like standard JPEG or PNG). Always perform a quick sanity check: Does the scale bar look reasonable? Do initial measurements make biological sense? If the pixel size is wrong, your measurements will be wrong. You can manually set or correct the pixel size via the {guilabel}`Image` tab if necessary.
:::

### Pixel Size, Resolution, and Magnification

Pixel size is directly related to **resolution** – the level of detail captured in the image. Smaller pixels generally mean higher resolution (more detail).

:::{figure} ../../images/pixel_sizes.png
:align: center
:class: full-image shadow-image
Images with different pixel sizes capture different levels of detail.
:::

Microscope objectives are often described by **magnification** (e.g., 20x, 40x). Higher magnification typically leads to smaller pixel sizes. However, the *exact* pixel size for a given magnification varies between different microscopes and scanners.

:::{figure} ../../images/pixel_sizes_mag.png
:align: center
:class: full-image shadow-image
Two whole slide images scanned at the same nominal magnification (20x) but with different scanners, resulting in different pixel sizes (Aperio: ~0.5 µm/pixel, Trestle: ~0.7 µm/pixel).
:::

Therefore, **pixel size (µm/pixel)** is a more precise and reliable measure of resolution than magnification alone, especially when comparing images from different sources. QuPath primarily uses pixel size for calculations and measurements.

::::{admonition} The Limits of Light
You can't achieve infinite detail just by making pixels smaller. Light microscopy is fundamentally limited by the **diffraction limit**. This means that objects smaller than a certain size (roughly a few hundred nanometers for visible light) will appear blurry and spread out, and structures closer than this limit may merge together. Making pixels much smaller than this limit doesn't add real detail.

:::{figure} ../../images/resolution_separation.png
:align: center
:class: full-image shadow-image
Illustration of the diffraction limit: As two point sources get closer (top), their blurry images (bottom plots) start to overlap and become indistinguishable.
:::
::::

## Image Channels: Handling Color and Markers

Many biological images contain information from multiple sources of color or fluorescence. QuPath handles this using **channels**.

### RGB Images (e.g., Brightfield H&E)

Most standard color photographs and common brightfield histology images (like Hematoxylin & Eosin, H&E) are **RGB images**. This means each pixel effectively has *three* numerical values, representing the intensity of Red, Green, and Blue light required to reconstruct the observed color.

:::{figure} ../../images/rgb.png
:align: center
:class: full-image shadow-image
A brightfield H&E image (right) is composed of Red, Green, and Blue channels (left).
:::

You can think of an RGB image as three separate grayscale images (one for Red, one for Green, one for Blue) layered together. Each channel typically uses 8-bit values, ranging from 0 (no intensity) to 255 (maximum intensity). QuPath displays the R, G, B values under the cursor in the bottom right corner.

:::{figure} ../../images/rgb_cursor.jpg
:align: center
:class: shadow-image mid-image
Moving the cursor shows the R, G, B values (here: 167, 74, 121 for a pinkish pixel).
:::

You can adjust the brightness and contrast (the LUTs) for each channel independently using {menuselection}`View --> Brightness/Contrast` {{ icon_contrast }}.

### Multichannel Images (e.g., Fluorescence, Multiplex)

Fluorescence microscopy and other techniques like multiplex immunohistochemistry often generate images with multiple channels, where each channel corresponds to a specific fluorescent marker, antibody stain, or other probe. These images can have many channels (4, 10, 40, or even more).

QuPath natively supports these multichannel images. The {menuselection}`View --> Brightness/Contrast` dialog allows you to:
*   See the name of each channel (if available in the metadata).
*   Toggle channels on/off for display.
*   Change the display color (LUT) for each channel.
*   Adjust brightness/contrast per channel.

:::{figure} ../../images/multichannel_contrast.jpg
:align: center
:class: shadow-image full-image
The Brightness/Contrast dialog for a 7-channel multiplex image, allowing individual channel control.
:::

To view channels separately, use {menuselection}`View --> Mini viewers --> Show channel viewer`. This displays small windows for each channel side-by-side.

:::{figure} ../../images/multichannel_viewer.jpg
:align: center
:class: shadow-image full-image
The Channel Viewer showing individual channels from the multiplex image.
:::

When performing analysis like cell detection (covered in later chapters), QuPath allows you to specify which channel contains which type of signal (e.g., DAPI for nuclei) and will measure intensities across *all* channels for detected objects.

:::{figure} ../../images/multichannel_detection.jpg
:align: center
:class: shadow-image full-image
Cell detection results measuring intensities in all channels, using DAPI (blue) as the primary detection channel.
:::

## Color Deconvolution: Digitally Separating Stains

In brightfield RGB images (like H&E or DAB), the R, G, and B channels represent the detected light, *not* the specific amount of each biological stain. Hematoxylin (blue/purple) and Eosin (pink) both contribute to the R, G, and B values. For quantitative analysis, we often want to estimate the contribution of each stain separately.

**Color Deconvolution** is a common technique used for this digital separation. Based on the method by [Ruifrok and Johnston], it mathematically transforms the R, G, B values into separate "stain channels" (e.g., a Hematoxylin channel, an Eosin channel).

To perform this transformation, the algorithm needs:
1.  **Stain Vectors:** Three numbers (an R, G, B triplet) that characterize the "pure" color of each stain present (e.g., the specific shade of blue for Hematoxylin in *this* image).
2.  **Background Color:** The R, G, B values for areas with no stain (ideally white: 255, 255, 255).

QuPath has built-in default stain vectors for common stains like H&E and H-DAB. You can apply color deconvolution and view the resulting stain channels using {menuselection}`View --> Brightness/Contrast` when the image type is set to Brightfield.

```{eval-rst}
.. list-table::
  :header-rows: 0
  :align: center

  * - .. figure:: ../../images/stains_sep_orig.jpg
        :class: small-image shadow-image
    - .. figure:: ../../images/stains_sep_h.jpg
        :class: small-image shadow-image

  * - Original RGB
    - Hematoxylin Channel

  * - .. figure:: ../../images/stains_sep_e.jpg
        :class: small-image shadow-image
    - .. figure:: ../../images/stains_sep_r.jpg
        :class: small-image shadow-image

  * - Eosin Channel
    - Residual Channel
```

### Estimating Stain Vectors

The accuracy of color deconvolution heavily depends on having accurate stain vectors that match the specific staining of *your* image. Default vectors might not be optimal. QuPath provides a tool to help: {menuselection}`Analyze --> Preprocessing --> Estimate stain vectors`.

This tool analyzes the colors within a selected region of your image and suggests optimized stain vectors. You typically draw a small annotation containing representative areas of each stain and the background, run the command, potentially adjust parameters, and then apply the new vectors. See [Separating Stains](../tutorials/separating_stains.md) for a detailed walkthrough.

:::{tip}
Once you have good stain vectors for one image in a batch stained similarly, you can often apply the same vectors to all images in the project using a simple script (see [Workflows & Scripting](06_workflows___scripting.md)).
:::

:::{caution}
**Interpreting Deconvolved Values**
While color deconvolution is very useful for visualization and separating stained areas for detection or thresholding, the resulting "stain intensity" values should be interpreted with caution. They are estimates, not precise quantitative measurements of stain concentration, especially for DAB. Factors like staining variability and the underlying math mean the results are semi-quantitative at best. For more details and caveats, refer to Gabriel Landini's excellent [notes on color deconvolution](https://blog.bham.ac.uk/intellimic/g-landini-software/colour-deconvolution-2/).
:::

## Under the Hood: A Conceptual Look

Let's briefly summarize the flow of information:

1.  **Image Reading:** When you open an image, QuPath uses a library (like OpenSlide or Bio-Formats) to access the file. It reads metadata (pixel size, channel names if available) and prepares to read pixel data on demand.
2.  **Display:** To show a region on screen:
    *   QuPath requests the necessary pixel values (e.g., RGB triplets) from the image file via the reading library.
    *   If Color Deconvolution is active, it applies the mathematical transformation using the stored stain vectors to get "stain values".
    *   It applies the current LUTs (brightness/contrast/color settings) to these values (either original pixel values or deconvolved stain values) to determine the final display color for each pixel.
    *   The colored pixels are rendered on your screen.
3.  **Measurement:** When you measure intensity, QuPath reads the raw pixel values (or the deconvolved stain values, depending on the measurement context) for the region of interest.

Here's a conceptual diagram of Color Deconvolution:

```mermaid
graph LR
    subgraph Input
        A[RGB Pixel Value (e.g., 167, 74, 121)]
    end

    subgraph Processing ["Color Deconvolution (Matrix Math)"]
        B(Stain Vector 1 - H);
        C(Stain Vector 2 - E);
        D(Background Vector);
        E{Apply Algorithm};
    end

    subgraph Output
        F[Hematoxylin Value];
        G[Eosin Value];
        H[Residual Value];
    end

    A --> E;
    B --> E;
    C --> E;
    D --> E;
    E --> F;
    E --> G;
    E --> H;

    style Input fill:#f9f,stroke:#333,stroke-width:2px
    style Output fill:#ccf,stroke:#333,stroke-width:2px
```

This diagram shows that the original RGB pixel value, combined with the predefined stain and background vectors, goes through a mathematical process (essentially matrix multiplication and logarithms) to estimate the contribution of each stain.

## Conclusion

Understanding pixels, how they relate to physical size (calibration), how color and multiple markers are represented (channels), and how stains can be digitally separated (color deconvolution) forms the bedrock of image analysis in QuPath. These concepts dictate how images are displayed, how measurements are made, and ultimately, how accurate and reliable your results will be. Grasping these fundamentals empowers you to use QuPath's tools more effectively and interpret your findings correctly.

With this foundation in place, we can now move on to how QuPath represents regions of interest and detected objects within these images.

**Next Chapter:** [Objects (Annotations & Detections)](03_objects__annotations___detections_.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)