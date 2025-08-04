# Chapter 3: Objects (Annotations & Detections)

In [Chapter 2: Image Handling & Pixels](02_image_handling___pixels.md), we explored the fundamental nature of digital images – the pixels, channels, and calibrations that allow us to view and quantitatively interpret microscopy data. However, analyzing millions or billions of individual pixel values directly is often impractical and doesn't directly answer biological questions like "What percentage of tumor cells are proliferating?".

To bridge the gap between raw pixel data and meaningful biological insights, QuPath uses the concept of **Objects**. Think of objects as digital 'sticky notes' or transparent overlays you place on specific areas of your image to represent things you care about. They are the fundamental building blocks for nearly all analysis within QuPath. This chapter introduces the two main types of objects – Annotations and Detections – and explains why understanding them is crucial for your work.

## The Need for Objects: Beyond Pixels

Imagine you have a whole slide image of a tumor stained for the Ki67 proliferation marker. Your goal is to quantify the percentage of Ki67-positive tumor cells within the main tumor area.

*   How do you define the "main tumor area"?
*   How do you identify individual cells within that area?
*   How do you distinguish Ki67-positive cells from negative ones?
*   How do you count them and calculate a percentage?

Trying to answer these questions using only raw pixel values would be incredibly complex. Objects provide a structured way to represent these entities:

1.  You could draw a boundary around the tumor area – this boundary represents an **Annotation Object**.
2.  You could run an algorithm to find every cell nucleus within that boundary – each nucleus found represents a **Detection Object**.
3.  You could then classify each detection object based on its staining intensity – assigning labels like "Positive" or "Negative".
4.  Finally, you could count the number of "Positive" detections within the "Tumor" annotation and divide by the total number of detections in that annotation.

This object-based approach breaks down a complex problem into manageable steps, making the analysis intuitive and quantifiable.

## Types of Objects

QuPath primarily uses two types of objects, differing mainly in how they are typically created and their intended scale:

### {{ icon_annotations }} Annotation Objects

*   **Description:** Usually represent larger regions of interest within the image.
*   **Creation:** Often drawn manually by the user using drawing tools (e.g., Rectangle {{ icon_rectangle }}, Ellipse {{ icon_ellipse }}, Polygon {{ icon_polygon }}, Brush {{ icon_brush }}). Can also be created semi-automatically (e.g., via thresholding or pixel classification results). See {doc}`../starting/annotating` for drawing details.
*   **Typical Use:** Defining areas for analysis (like a tumor region, specific tissue layers), excluding artifacts, or making simple area/length measurements.
*   **Characteristics:** Flexible shapes, relatively few per image (tens to hundreds), editable boundaries.

:::{figure} ../starting/images/drawings.jpg
:align: center
:class: shadow-image mid-image
Examples of Annotation objects created with different drawing tools. Each defines a specific region on the image.
:::

### {{ icon_detections }} Detection Objects

*   **Description:** Typically represent smaller, more numerous items within the image.
*   **Creation:** Usually generated automatically by running detection algorithms (e.g., {menuselection}`Analyze --> Cell detection --> Cell detection`).
*   **Typical Use:** Identifying individual cells, nuclei, or other small structures for counting and measurement.
*   **Characteristics:** Often simple shapes (circles, polygons), potentially millions per image, generally not manually edited (though they can be deleted), optimized for computational efficiency.

:::{figure} images/ki67_detecting_final_markup.jpg
:align: center
:class: shadow-image full-image
A large annotation object (yellow boundary) containing hundreds of small detection objects (blue/red circles representing cells), created using the *Positive cell detection* command. *(Image from {doc}`../tutorials/cell_detection`)*
:::

:::{tip}
There are also specialized subtypes like **TMA core objects** (for Tissue Microarrays) and specific detection subtypes like **Cells** (which can have separate nucleus and cell boundary ROIs) and **Tiles** (often used for regional analysis). For most purposes, however, thinking in terms of the main Annotation/Detection distinction is sufficient. See {doc}`../concepts/objects` for more details on subtypes.
:::

## Anatomy of an Object: What's Inside?

Whether an annotation or a detection, all QuPath objects share common properties that define what they are and what we know about them:

1.  **Region of Interest (ROI):** This is the geometric shape (e.g., polygon, rectangle, ellipse, line) that defines the object's spatial extent and location on the image. It's what you visually see drawn on the slide.
2.  **Classification:** This is a label assigned to the object, categorizing it based on biological meaning or analysis results (e.g., "Tumor", "Stroma", "Positive Cell", "Negative Cell"). Classifications are essential for filtering, counting, and interpreting results. We'll explore this in depth in [Chapter 4: Classifications](04_classifications.md).
3.  **Measurements:** A list of numerical values calculated for the object, derived from its ROI and the underlying pixel data (e.g., Area, Perimeter, Mean Intensity in specific channels or stains). Measurements are the basis for quantitative analysis, covered in [Chapter 5: Measurements & Analysis](05_measurements___analysis.md).
4.  **(Optional) Name:** A unique text label you can assign for identification (more commonly used for annotations).

:::{figure} ../concepts/images/objects_hierarchy.jpg
:align: center
:class: shadow-image full-image
The properties of a selected detection object are displayed in the *Analysis Panel*. We can see its Classification ("Negative") and its list of Measurements (Area, Perimeter, Circularity, etc.).
:::

## Objects in Action: A Typical Workflow

Let's revisit the Ki67 example to see how objects fit into a practical workflow:

1.  **Open Image:** Load your Ki67-stained whole slide image into QuPath (within a [Project](01_projects.md), ideally). Ensure image type and pixel calibration are correct as per [Chapter 2: Image Handling & Pixels](02_image_handling___pixels.md). If needed, perform {doc}`../tutorials/separating_stains`.
2.  **Create Annotation:** Use the *Polygon tool* {{ icon_polygon }} to draw an **Annotation Object** outlining the primary tumor region. You might classify this annotation as "Tumor".
3.  **Create Detections:** Select the "Tumor" annotation. Run {menuselection}`Analyze --> Cell detection --> Positive cell detection`. QuPath uses the annotation's ROI as the area to search for cells. This command creates numerous **Detection Objects** (cells) *within* the annotation. It also automatically assigns a **Classification** ("Positive" or "Negative") to each detection based on its DAB stain intensity (a **Measurement**).
4.  **Review & Analyze:** Visually inspect the detections. Use the show/hide buttons ({{ icon_annotations }} `A`, {{ icon_detections }} `D`) to toggle visibility. View the **Measurements** for the parent "Tumor" annotation – QuPath automatically calculates summary statistics, like `Num Detections` and `Num Positive`. Generate measurement tables for detailed results.

This common pattern – **Annotate Region -> Detect Objects -> Classify Objects -> Analyze Measurements** – forms the basis of many QuPath workflows.

## Visualization and Interaction

QuPath provides several ways to see and interact with objects:

*   **Appearance:** Annotations typically have thicker outlines visible even when zoomed out. Detections have thinner outlines and may only appear as points or small shapes at low magnification, becoming clearer as you zoom in. You can toggle filled/hollow display for detections ({{ icon_detections_fill }} `F`).
*   **Visibility:** Use the toolbar buttons ({{ icon_annotations }} `A`, {{ icon_tma_grid }} `G`, {{ icon_detections }} `D`) or keyboard shortcuts to quickly show or hide different object types.
*   **Selection:** Use the *Move tool* {{ icon_move }} (`M`) and double-click an object to select it. Its properties (classification, measurements) will appear in the *Analysis Panel* ({guilabel}`Annotations` or {guilabel}`Objects` tab depending on version/context).
*   **Editing:** Annotation boundaries can often be edited (e.g., dragging vertices). Detections are generally not directly edited but can be deleted. Locked annotations {{ icon_lock }} cannot be accidentally moved or edited.

## Under the Hood: How Objects Are Stored

When you draw an annotation or run a detection command, QuPath creates these objects internally and stores them associated with the specific image you are working on.

*   **Storage:** If you are working within a [Project](01_projects.md), all objects (annotations and detections) for an image, along with their ROIs, classifications, and measurements, are saved within the corresponding `.qpdata` file inside the project's `data` directory when you use {menuselection}`File --> Save`.
*   **Structure:** For each open image, QuPath maintains a structure (internally called the {doc}`../concepts/object_hierarchy`) that holds all the objects belonging to that image. This structure allows QuPath to efficiently manage potentially millions of objects and understand their relationships (e.g., which detections belong to which annotation).

Here's a conceptual diagram:

```mermaid
graph TD
    subgraph "Image Viewer (What you see)"
        IMG[Microscopy Image Pixels]
        subgraph "Overlays"
          style Overlays fill:none,stroke:none
          ANO1[Annotation (e.g., Tumor Area)];
             subgraph ANO1
                DET1(Detection - Cell 1);
                DET2(Detection - Cell 2);
                DETN(...);
             end
        end
    end

    subgraph "QuPath Data Structure (Internal)"
        OH[Object Hierarchy for this image];
        OH -- Contains --> P_ANO1[Annotation Object];
        OH -- Contains --> P_DET1[Detection Object];
        OH -- Contains --> P_DET2[Detection Object];
        OH -- Contains --> P_DETN[...];

        P_ANO1 -- Defines --> ROI_A[ROI (Polygon)];
        P_ANO1 -- Has --> CLS_A[Classification ("Tumor")];
        P_ANO1 -- Has --> MEAS_A[Measurements (Area, Num Detections...)];

        P_DET1 -- Defines --> ROI_D1[ROI (Circle)];
        P_DET1 -- Has --> CLS_D1[Classification ("Positive")];
        P_DET1 -- Has --> MEAS_D1[Measurements (Nucleus Area, DAB Intensity...)];

        P_ANO1 -- ParentOf --> P_DET1;
        P_ANO1 -- ParentOf --> P_DET2;
        P_ANO1 -- ParentOf --> P_DETN;
    end

    subgraph ".qpdata File (Saved state)"
        QPData[Saved Objects & Data];
    end

    IMG -- VisualBasisFor --> ANO1;
    IMG -- VisualBasisFor --> DET1;
    IMG -- VisualBasisFor --> DET2;
    IMG -- VisualBasisFor --> DETN;

    OH -- SavedAs --> QPData;

   style ANO1 fill:#FFD700,stroke:#333,stroke-width:2px,color:#000;
   style DET1 fill:#ADD8E6,stroke:#333,stroke-width:1px,color:#000;
   style DET2 fill:#ADD8E6,stroke:#333,stroke-width:1px,color:#000;
   style DETN fill:#ADD8E6,stroke:#333,stroke-width:1px,color:#000;

   style OH fill:#eee,stroke:#333,stroke-width:2px;
   style QPData fill:#ccf,stroke:#333,stroke-width:1px;

```

This diagram illustrates that the visual overlays (Annotations, Detections) you see correspond to internal Object data structures managed by QuPath. These structures hold the ROI, Classification, and Measurements, and maintain parent-child relationships (like cells within a tumor region). This entire structure is what gets saved into the `.qpdata` file.

## Conclusion

Objects – Annotations and Detections – are the cornerstone of analysis in QuPath. They allow you to move beyond raw pixels to represent, quantify, and classify meaningful structures within your images. Annotations define larger regions, often manually, while Detections represent numerous smaller items, often found automatically. Understanding their properties (ROI, Classification, Measurements) and how to create and interact with them is fundamental to using QuPath effectively.

With objects defined, the next crucial step in many analyses is assigning meaningful labels or categories to them. This process is known as classification.

**Next Chapter:** [Classifications](04_classifications.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)