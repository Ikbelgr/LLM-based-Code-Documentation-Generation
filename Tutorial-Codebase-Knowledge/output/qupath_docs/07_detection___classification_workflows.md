# Chapter 7: Detection & Classification Workflows

In [Chapter 6: Workflows & Scripting](06_workflows___scripting.md), we discovered how QuPath can record our analysis steps and turn them into automated scripts, essential for processing multiple images consistently and efficiently. Now, let's look at some common *patterns* of analysis that frequently appear in these workflows, particularly those combining object detection and classification.

Think of these patterns as standard operating procedures (SOPs) tailored for specific biological questions using digital pathology images. Instead of reinventing the wheel for every analysis, we can often adapt these common workflows. For instance, a very frequent task is to find all the cells in a region and then figure out what type they are or how strongly they are stained. Another common task is to first identify different tissue types across the whole slide image based on their appearance at the pixel level, perhaps to measure the area of each tissue type or to define specific regions where we want to perform more detailed cell analysis later.

This chapter will introduce two fundamental workflow patterns built upon the concepts from previous chapters:
1.  **Cell Detection & Classification:** Finding individual cells and labelling them.
2.  **Pixel Classification & Region Identification:** Labelling image areas based on pixel characteristics, often to define regions for measurement or further analysis.

Understanding these patterns will help you structure your own analyses in QuPath more effectively.

## Workflow Pattern 1: Cell Detection & Classification

This is arguably the most common workflow in QuPath, especially for tasks like quantifying biomarker expression (e.g., Ki67, PD-L1) or characterizing cell populations (e.g., tumor vs. immune cells).

**Use Case:** Quantify the percentage of Ki67-positive tumor cells within a manually annotated tumor region in an H&E and DAB stained slide.

**Core Idea:** Detect all cell-like objects first, then apply one or more classification steps to label them based on type and/or staining intensity.

**Steps:**

1.  **Define Region(s) of Interest:** Often, you'll start by manually drawing an **Annotation Object** ([Chapter 3: Objects (Annotations & Detections)](03_objects__annotations___detections_.md)) around the area you want to analyze (e.g., a tumor boundary). You might classify this annotation as "Tumor Region".
2.  **Detect Cells:** Run a cell detection algorithm (e.g., {menuselection}`Analyze --> Cell detection --> Cell detection` or *Positive cell detection*) targeting the annotation(s) created in step 1. This creates numerous small **Detection Objects**, each representing a cell nucleus and potentially its surrounding cytoplasm.
3.  **(Optional) Classify Cell Type:** If needed, distinguish between different types of cells (e.g., tumor vs. stromal/immune). This often involves training an *Object Classifier* based on features like size, shape, and texture ({menuselection}`Classify --> Object classification --> Train object classifier`), as detailed in the {doc}`../tutorials/cell_classification` tutorial. This assigns a base **Classification** (e.g., "Tumor", "Stroma") to each cell ([Chapter 4: Classifications](04_classifications.md)).
4.  **Classify Cell Intensity:** Apply a classification based on staining intensity within the cells (e.g., Ki67 DAB signal). This can be done using simple thresholding on a relevant **Measurement** ([Chapter 5: Measurements & Analysis](05_measurements___analysis.md)), like `Nucleus: DAB OD mean`. Commands like *Positive cell detection* or {menuselection}`Classify --> Object classification --> Set cell intensity classifications` achieve this, often creating derived classifications like "Tumor: Positive" or "Tumor: Negative".
5.  **Analyze Results:** Select the parent annotation(s) from step 1. QuPath automatically calculates summary measurements based on the classifications of the contained cells (e.g., `Num Tumor: Positive`, `Tumor: Positive %`). These results can be viewed in the {guilabel}`Annotations` tab or exported via measurement tables.

**Example Script Snippet (Conceptual):**

This script automates steps 2 and 4 for our Ki67 use case, assuming an annotation is already selected and an object classifier has potentially already classified cells as "Tumor" or "Stroma".

```groovy
// Script assumes an annotation defining the analysis region is selected

// 1. Run Cell Detection within the selected annotation(s)
// Parameters derived from interactive command history
runPlugin('qupath.lib.plugins.objects.CellDetection', groovy.json.JsonOutput.toJson([
  'detectionImage Brightfield (H-DAB)', // Use H-DAB deconvolved image
  'requestedPixelSizeMicrons': 0.5,
  // ... other detection parameters (threshold, area limits, etc.)
  'includeNuclei': true,
  'cellExpansionMicrons': 5.0,
  'makeMeasurements': true // Ensure measurements are generated
]));
print("Cell detection complete.");

// 2. Apply Intensity Classification (Positive/Negative based on DAB)
// Parameters derived from interactive command history
runPlugin('qupath.lib.plugins.classify.IntensityClassifierPlugin', groovy.json.JsonOutput.toJson([
  'measurement': "Nucleus: DAB OD mean", // Measurement to threshold
  'threshold1': 0.2, // Threshold for positivity
  'useThreshold2': false,
  'useThreshold3': false,
  'positiveClass': "Positive", // Name for positive class
  'negativeClass': "Negative" // Name for negative class
]));
print("Intensity classification complete.");

// 3. Refresh measurements for the parent annotation to see results
selectParentAnnotation(); // Helper to select the annotation containing the cells
fireHierarchyUpdate(); // Update measurements like Positive %
print("Results updated for parent annotation.");
```

**Explanation:**

*   The script uses `runPlugin` calls, which mirror the commands recorded in the {guilabel}`Workflow` tab ([Chapter 6: Workflows & Scripting](06_workflows___scripting.md)).
*   The first `runPlugin` performs cell detection using parameters determined interactively (many parameters omitted here for brevity). It generates cell objects and their measurements.
*   The second `runPlugin` applies a simple intensity threshold (`0.2`) to the `Nucleus: DAB OD mean` measurement of each detected cell, creating derived classifications (e.g., "Tumor: Positive", "Stroma: Negative").
*   The final lines ensure the summary statistics (like `Positive %`) in the parent annotation are updated.

Running this script via {menuselection}`Run --> Run for project` allows batch processing of multiple annotated images.

## Workflow Pattern 2: Pixel Classification & Region Identification

Sometimes, the goal isn't to analyze individual cells immediately, but rather to segment the entire image into different tissue types or regions based on their texture and color patterns. This is often a prerequisite for subsequent analysis.

**Use Case:** Identify all tumor regions across a whole slide image to measure the total tumor area, or to define areas where subsequent cell analysis should occur.

**Core Idea:** Train a classifier to label individual pixels based on their characteristics, then convert contiguous regions of pixels with the same label into annotation objects.

**Steps:**

1.  **Train Pixel Classifier:** Define the classes you want to identify (e.g., "Tumor", "Stroma", "Necrosis", "Background/Ignore\*"). Create small, representative annotations for each class on one or more training images. Use {menuselection}`Classify --> Pixel classification --> Train pixel classifier` to train a classifier (e.g., Random Trees) using features derived from the pixel colors and textures, as detailed in the {doc}`../tutorials/pixel_classification` tutorial. Save the classifier.
2.  **Apply Pixel Classifier:** Load the trained classifier ({menuselection}`Classify --> Pixel classification --> Load pixel classifier`) and apply it to the target image(s). This generates a classification map where each pixel (at a chosen resolution) has a label.
3.  **Create Annotations from Pixels:** Use the {guilabel}`Create objects` button within the pixel classifier dialog (or a corresponding script command) to convert the pixel classification map into **Annotation Objects**. Specify which pixel class(es) should become annotations (e.g., create annotations only for the "Tumor" class). This process often involves options to fill small holes or remove small fragments, similar to the {doc}`../tutorials/thresholding` command.
4.  **Analyze or Use Regions:**
    *   **Area Measurement:** The generated annotations (e.g., "Tumor" annotations) now have area measurements. You can use measurement tables ({menuselection}`Measure --> Show annotation measurements`) to sum the total area for each class across the image or project.
    *   **Input for Further Analysis:** These generated annotations can serve as the input regions for a subsequent Cell Detection & Classification workflow (Pattern 1). For example, you could run cell detection only within the automatically generated "Tumor" annotations.

**Example Script Snippet (Conceptual):**

This script automates steps 2 and 3, assuming a pixel classifier has already been trained and saved within the project.

```groovy
// Script assumes a pixel classifier named "Tumor_Stroma_Pixel_Classifier.json" exists in the project

// 1. Load the pre-trained pixel classifier
def classifierPath = buildFilePath(PROJECT_BASE_DIR, "classifiers", "Tumor_Stroma_Pixel_Classifier.json")
def classifier = loadPixelClassifier(classifierPath)
setImagePixelClassifier(classifier) // Apply it to the current image
print("Loaded and applied pixel classifier: " + classifier.getName())

// 2. Create annotation objects based on the 'Tumor' pixel class
// Parameters derived from interactive command history ('Create objects')
pixelClassifierToObjects(classifier, PathPixelClassifierTools.CreateObjectOptions.ANNOTATIONS) {
    // Define which pixel class(es) become objects
    resolveHierarchy = false // Treat all pixels equally, don't require parent annotation
    // Set which pixel classes to turn into annotations
    // Assumes 'Tumor' is the class we want to create objects for
    // Other classes like 'Stroma', 'Ignore*' will not become objects
    backgroundClass = PathClassFactory.getPathClass("Ignore*") // Optional: Specify background class
    objectsToCreate = Collections.singletonList(PathClassFactory.getPathClass("Tumor"))

    // Optional cleanup parameters
    minAreaMicrons = 1000.0 // Minimum area for a 'Tumor' annotation
    maxHoleAreaMicrons = 500.0 // Fill small holes within annotations
    // ... other cleanup options
}
print("Created annotations for 'Tumor' pixel class.")
```

**Explanation:**

*   The script first constructs the path to a saved pixel classifier within the project structure ([Chapter 1: Projects](01_projects.md)).
*   `loadPixelClassifier` reads the classifier file, and `setImagePixelClassifier` applies it to the current image, generating the internal pixel classification map.
*   `pixelClassifierToObjects` is the function that converts the pixel map into annotations. We configure it (inside the `{...}` block) to:
    *   Create annotations (`CreateObjectOptions.ANNOTATIONS`).
    *   Only create annotations for pixels classified as "Tumor".
    *   Apply optional cleanup steps like removing very small regions (`minAreaMicrons`) and filling small holes (`maxHoleAreaMicrons`).

Running this script via {menuselection}`Run --> Run for project` can automatically segment tumor regions across multiple slides based on the pre-trained pixel classifier.

## Under the Hood: Combining Core Components

These workflows are essentially orchestrated sequences that leverage QuPath's core building blocks:

*   **Image Handling ([Chapter 2: Image Handling & Pixels](02_image_handling___pixels.md)):** Provides access to pixel data, potentially after color deconvolution.
*   **Objects ([Chapter 3: Objects (Annotations & Detections)](03_objects__annotations___detections_.md)):** Represent the regions (annotations) and detected items (detections).
*   **Classifications ([Chapter 4: Classifications](04_classifications.md)):** Store the labels assigned either manually, by thresholding, or by machine learning classifiers.
*   **Measurements ([Chapter 5: Measurements & Analysis](05_measurements___analysis.md)):** Provide the quantitative data derived from objects and pixels, often used as input for classification rules (e.g., intensity thresholds).
*   **Workflows & Scripting ([Chapter 6: Workflows & Scripting](06_workflows___scripting.md)):** Provide the mechanism to automate the sequence of operations.

When you run a script performing, for example, the Cell Detection & Classification workflow, the following happens conceptually:

```mermaid
sequenceDiagram
    participant User
    participant ScriptRunner as Script Runner
    participant ObjectDetector as Cell Detector
    participant ObjectClassifier as Cell Classifier
    participant Measurer as Measurement Engine
    participant ImageData as Image Data (Objects & Hierarchy)

    User->>ScriptRunner: Run Script ('Run' or 'Run for project')
    ScriptRunner->>ObjectDetector: Execute Cell Detection command (with params)
    ObjectDetector->>ImageData: Create cell Detection Objects
    ObjectDetector->>Measurer: Calculate initial measurements (e.g., DAB OD mean)
    Measurer->>ImageData: Store measurements with detections
    ObjectDetector-->>ScriptRunner: Detection complete

    ScriptRunner->>ObjectClassifier: Execute Intensity Classification command (with params)
    ObjectClassifier->>ImageData: Read cell measurements
    ObjectClassifier->>ImageData: Assign 'Positive'/'Negative' Classifications to cells
    ObjectClassifier-->>ScriptRunner: Classification complete

    ScriptRunner->>Measurer: Request update of summary stats (e.g., Positive % for parent)
    Measurer->>ImageData: Query cell classifications within parent annotation
    Measurer->>ImageData: Update parent annotation's summary measurements
    Measurer-->>ScriptRunner: Update complete

    ScriptRunner->>User: Script Finished
```

This diagram shows the script orchestrating calls to different QuPath components (Detector, Classifier, Measurer) which interact with the central `ImageData` (holding the objects, classifications, and measurements) to achieve the desired analysis.

## Conclusion

Detection and Classification workflows represent common, powerful patterns for analyzing digital pathology images in QuPath. The **Cell Detection & Classification** pattern is ideal for quantifying characteristics of individual cells within defined regions. The **Pixel Classification & Region Identification** pattern excels at segmenting tissue types across larger areas, often as a first step for area measurement or defining regions for subsequent cellular analysis.

By understanding these fundamental workflows and how they combine QuPath's core concepts, you can build robust and reproducible analysis pipelines for a wide range of biological questions. Often, a complete analysis might even chain these patterns together – first using pixel classification to find tumor regions, and then running cell detection and classification within those regions.

These workflows often rely on traditional image processing features or standard machine learning models (like Random Trees). However, the field is increasingly incorporating more advanced techniques.

**Next Chapter:** [Deep Learning Integration](08_deep_learning_integration.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)