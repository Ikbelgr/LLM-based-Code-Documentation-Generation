# Chapter 5: Measurements & Analysis

In the previous chapter, [Classifications](04_classifications.md), we learned how to assign meaningful labels to the **Objects** ([Annotations & Detections](03_objects__annotations___detections_.md)) we create in QuPath. We saw how a cell could be classified as "Tumor" and then further sub-classified as "Positive" based on its staining. But how does QuPath *know* if a cell is "Positive"? And how can we turn these labels and objects into quantitative results, like calculating the percentage of Ki67-positive tumor cells?

This is where **Measurements & Analysis** come in. Once we have defined objects and assigned classifications, the next logical step is to extract numerical data – measurements – from them. Think back to our analogy of digital sticky notes (Objects) on an image. Measurements are like using a virtual ruler to measure the size of each note, a color meter to quantify its color intensity, or simply counting how many notes of a certain type are present.

These measurements are the raw ingredients for quantitative analysis. They allow us to move beyond visual interpretation and subjective assessment to objective, data-driven conclusions. QuPath automatically calculates many useful measurements and provides tools to view, analyze, and export this data, forming the bridge between identifying structures and generating meaningful biological insights.

## What are Measurements in QuPath?

A measurement in QuPath is simply a piece of numerical data associated with an **Object** (either an annotation or a detection). This data is derived either from the object's shape (its ROI - Region of Interest) or from the underlying pixel values within that ROI, potentially considering its classification or relationship to other objects.

QuPath can calculate a wide variety of measurements, including:

*   **Shape Statistics:**
    *   `Area`: The area enclosed by the object's ROI, usually in calibrated units like µm².
    *   `Perimeter`: The length of the object's boundary (µm).
    *   `Circularity`: A measure of how close the shape is to a perfect circle (1 = perfect circle).
    *   `Length` / `Width`: Dimensions, particularly relevant for rectangular or linear ROIs.
*   **Intensity Measurements:**
    *   Mean/Median/Min/Max/Std Dev Intensity: Statistical measures of the pixel values within the object's ROI. These can be calculated for raw image channels (Red, Green, Blue) or for deconvolved stain channels (e.g., Hematoxylin, Eosin, DAB). Common examples include `Nucleus: Hematoxylin OD mean` or `Cytoplasm: DAB OD mean`.
*   **Counts & Relationships:**
    *   `Num Detections`: For an annotation object, the number of detection objects contained within it.
    *   `Num Positive`: The number of child detections classified as "Positive" (or derived from "Positive").
    *   `Positive %`: The percentage of child detections classified as positive.
    *   `H-Score`: A combined score reflecting both the intensity and proportion of positive cells (requires `Negative`, `1+`, `2+`, `3+` classifications).

These measurements are stored directly with each object, making them readily available for analysis.

## How Measurements are Generated

Measurements appear in QuPath through several mechanisms:

1.  **Automatic Shape Calculation:** Basic geometric properties like `Area` and `Perimeter` are often calculated automatically whenever an object's ROI is created or modified. Because the shape can change (e.g., if you manually edit an annotation), these are typically *dynamic* measurements – recalculated on the fly when needed.
2.  **Command-Driven Calculation:** Many QuPath commands generate specific measurements when they create objects. For example:
    *   {menuselection}`Analyze --> Cell detection --> Cell detection` adds measurements like `Nucleus: Area`, `Cell: Area`, and mean/median intensity values for various stains in the nucleus and cytoplasm compartments. These are usually *static* measurements, calculated once when the command is run.
    *   {menuselection}`Analyze --> Calculate features --> Add intensity features` can add a wider range of intensity statistics (min, max, standard deviation, etc.) to existing objects.
3.  **Summary Statistics:** Parent objects (like annotations containing cells) can have measurements that summarize their child objects. Examples include `Num Detections`, `Num Positive`, `Positive %`, and `H-Score`. These are often *dynamic* because the number or classification of child objects might change, requiring the summary to be updated.

:::{admonition} Static vs. Dynamic Measurements
As described in {doc}`../concepts/measurements`, it's useful to distinguish between:
*   **Static Measurements:** Stored as fixed values in the object's measurement list. They only change if explicitly recalculated (e.g., by re-running a command). Intensity measurements from cell detection are often static.
*   **Dynamic Measurements:** Calculated automatically when requested. Shape statistics (Area, Perimeter) and common summary statistics (Num Detections, Positive %) are often dynamic, ensuring they reflect the current state of the object and its children.
*Be aware that custom script-generated measurements might be static unless specifically designed to be dynamic.*
:::

## Viewing Measurements

QuPath provides several ways to inspect the measurements associated with your objects:

### 1. The Analysis Panel (Single Object View)

When you select a single object (annotation or detection) using the *Move tool* {{ icon_move }}, its measurements are displayed in the table at the bottom of the {guilabel}`Annotations` tab (or {guilabel}`Objects` tab in older versions) within the *Analysis Panel*. This is useful for inspecting the properties of individual items.

:::{figure} ../concepts/images/objects_hierarchy.jpg
:align: center
:class: shadow-image mid-image
The measurement list for a selected detection object ("Negative" cell) is shown in the lower part of the Analysis Panel.
:::

### 2. Measurement Tables (Multiple Object View)

To view and compare measurements across *multiple* objects, you need to generate a **Measurement Table**.

1.  Click the **Show measurement table** button {{ icon_table }} in the main toolbar.
2.  A dialog box appears, asking which type of objects you want to include (e.g., Annotations, Detections, Cells). Choose the relevant type.
3.  A new table window pops up, listing each object of the selected type as a row and its measurements as columns.

:::{figure} images/steps_table.jpg
:align: center
:class: shadow-image full-image
A Measurement Table showing data for multiple detected cells (detections). Each row is a cell, columns are measurements.
:::

These tables are highly interactive:
*   **Sorting:** Click on a column header to sort the table by that measurement.
*   **Selection:** Clicking a row in the table selects the corresponding object in the image viewer, and vice-versa.
*   **Histograms:** Select a column and click {guilabel}`Show Histogram` to visualize the distribution of that measurement.
*   **Exporting:** Use the {guilabel}`Save` button to export the table data (see below).

### 3. Measurement Maps (Visualization)

While not a primary table view, QuPath also allows measurements to be visualized directly on the image. For example, detections can be colored based on a specific measurement value (e.g., nucleus area or DAB intensity), creating a heatmap effect. This can be achieved via {menuselection}`Measure --> Show measurement map` or through scripting ([Workflows & Scripting](06_workflows___scripting.md)).

## Using Measurements for Analysis

Measurements are the engine driving quantitative analysis. Combined with objects and classifications, they let us answer specific biological questions:

*   **Filtering:** You might want to exclude cells that are too small or too large from your analysis. You can use measurement tables to identify thresholds and then potentially script the removal or reclassification of objects based on criteria like `Nucleus: Area < 10 µm²`.
*   **Thresholding for Classification:** The "Positive" / "Negative" classification in our Ki67 example is often based on a measurement threshold. The *Positive cell detection* command uses a threshold on a specific stain intensity measurement (e.g., `Nucleus: DAB OD mean > 0.2`) to assign the classification automatically.
*   **Generating Quantitative Results:** The ultimate goal is often a summary statistic. By selecting a "Tumor Area" annotation that contains classified cell detections ("Tumor: Positive", "Tumor: Negative", "Stroma: Positive", etc.), QuPath automatically calculates summary measurements like:
    *   `Num Tumor: Positive` (count)
    *   `Tumor: Positive %` (percentage relative to all Tumor cells)
    These appear in the measurement list for the parent annotation object and can be easily exported.

## Exporting Measurements

While viewing measurements within QuPath is useful for exploration, you'll often need to export the data for further statistical analysis, plotting, or reporting in external software like R, Python, Excel, or SPSS.

QuPath offers three main ways to export measurements, detailed in {doc}`../tutorials/exporting_measurements`:

1.  **Measurement Table:** Use the {guilabel}`Save` button within an open measurement table window. This is simple for exporting data from the *currently open image*. The output is typically a tab-delimited text file (`.txt`).
2.  **Measurement Exporter:** Access via {menuselection}`Measure --> Export measurements`. This dedicated tool is ideal for exporting measurements from *multiple images* within a [Project](01_projects.md). You can select which images, object types, and specific measurement columns to include, ensuring consistent output across your dataset.
3.  **Scripting:** For maximum flexibility and automation, you can write simple scripts ([Workflows & Scripting](06_workflows___scripting.md)) to precisely control which objects and measurements are exported and in what format.

Here's a minimal script example showing how to export the Area and Class for all "Tumor" cells from the current image to a file:

```groovy
// Get detections from the currently open image data
def imageData = getCurrentImageData()
def detections = imageData.getDetectionObjects()

// Filter for cells classified as "Tumor" (or derived from it)
def tumorClass = getPathClass("Tumor")
def tumorCells = detections.findAll{ it.getPathClass() == tumorClass }

// Define where to save the file
// Tip: Use getProject()?.getProjectFolder() to save within the project
def pathOutput = buildFilePath(PROJECT_BASE_DIR, "tumor_cell_measurements.txt")
def fileOutput = new File(pathOutput)

// Write header and data to the file
fileOutput.withWriter { writer ->
    // Write header line
    writer.writeLine("Image\tObjectClass\tArea")
    // Write data for each tumor cell
    tumorCells.each{ cell ->
        def name = imageData.getServer().getShortServerName()
        def cls = cell.getPathClass() // Get the specific classification
        def area = cell.getROI().getArea() // Get Area measurement
        writer.writeLine("${name}\t${cls}\t${area}")
    }
}
print "Measurements exported to ${fileOutput}"
```

This script retrieves detection objects, filters them for the "Tumor" class, extracts the image name, specific classification, and area measurement for each, and writes them to a tab-separated text file.

## Under the Hood: Storing and Calculating Measurements

Internally, measurements are closely tied to QuPath's object representation:

*   **Storage:** Each `PathObject` (the internal representation of an annotation or detection) can hold a `MeasurementList`. Static measurements generated by commands are typically stored here. This entire object structure, including measurements, is saved within the `.qpdata` file for each image in your [Project](01_projects.md).
*   **Calculation:**
    *   Static measurements are simply retrieved from the `MeasurementList`.
    *   Dynamic shape measurements (`Area`, `Perimeter`) are calculated directly from the object's `ROI` geometry properties whenever needed.
    *   Dynamic summary measurements (`Num Detections`, `Positive %`) involve querying the {doc}`../concepts/object_hierarchy`. For example, to get `Num Positive` for an annotation, QuPath finds all descendant detection objects within that annotation and counts how many have a classification derived from "Positive".

Here's a conceptual diagram showing an Annotation object and how a summary measurement might be derived:

```mermaid
graph TD
    subgraph ImageObjects ["Image Object Hierarchy"]
        Anno[Annotation Object (e.g., "Tumor Area")]
        Anno -- Contains --> Cell1[Detection: "Tumor: Positive"]
        Anno -- Contains --> Cell2[Detection: "Tumor: Negative"]
        Anno -- Contains --> Cell3[Detection: "Stroma: Negative"]
        Anno -- Contains --> Cell4[Detection: "Tumor: Positive"]
    end

    subgraph AnnoMeasurements ["Annotation Measurements"]
        MeasArea[Shape: Area (Dynamic)]
        MeasNumDet[Summary: Num Detections = 4 (Dynamic)]
        MeasNumPos[Summary: Num Positive = 2 (Dynamic)]
        MeasPosPerc[Summary: Positive % = 50.0 (Dynamic)]
    end

    Anno -- Has --> MeasArea;
    Anno -- Has --> MeasNumDet;
    Anno -- Has --> MeasNumPos;
    Anno -- Has --> MeasPosPerc;

    %% Calculation Logic (Conceptual)
    CalcNumPos{Count children where Classification == "Positive" OR derived from "Positive"}

    Cell1 -- InputTo --> CalcNumPos;
    Cell2 -- InputTo --> CalcNumPos;
    Cell3 -- InputTo --> CalcNumPos;
    Cell4 -- InputTo --> CalcNumPos;
    CalcNumPos -- Output --> MeasNumPos;


   style Anno fill:#FFD700,stroke:#333,stroke-width:2px,color:#000;
   style Cell1 fill:#ADD8E6,stroke:#333,stroke-width:1px,color:#000;
   style Cell2 fill:#ADD8E6,stroke:#333,stroke-width:1px,color:#000;
   style Cell3 fill:#ADD8E6,stroke:#333,stroke-width:1px,color:#000;
   style Cell4 fill:#ADD8E6,stroke:#333,stroke-width:1px,color:#000;
   style AnnoMeasurements fill:#ccf,stroke:#333,stroke-width:1px;
   style CalcNumPos fill:#cfc,stroke:#333,stroke-width:1px;


```

This shows the annotation holding its own measurements, some of which (like `Num Positive`) are calculated by examining the properties (like classifications) of its child detection objects.

## Conclusion

Measurements are the quantitative heart of QuPath analysis. They transform the **Objects** and **Classifications** we define into numerical data points representing size, shape, intensity, and counts. Understanding how measurements are generated (automatically, by commands, or as summaries), how to view them (in the panel or tables), and how to export them is crucial for performing robust quantitative image analysis.

By combining object detection, classification, and measurement extraction, QuPath provides a powerful framework for answering complex biological questions from image data. However, applying these steps manually to many images can be tedious. The next chapter explores how to automate these processes.

**Next Chapter:** [Workflows & Scripting](06_workflows___scripting.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)