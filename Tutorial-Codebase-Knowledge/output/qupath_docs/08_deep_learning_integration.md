# Chapter 8: Deep Learning Integration

In [Chapter 7: Detection & Classification Workflows](07_detection___classification_workflows.md), we explored common patterns for analyzing images using QuPath's built-in tools and standard machine learning classifiers. These workflows are powerful, but some analysis challenges, like precisely segmenting complex cellular structures or identifying subtle tissue patterns across large regions, push the boundaries of traditional methods. What if you need even more sophisticated analysis capabilities?

This is where **Deep Learning Integration** comes into play. Imagine adding highly specialized, AI-powered assistants to your QuPath toolkit. These assistants, often packaged as **Extensions**, leverage advanced deep learning models – models trained on vast amounts of data to perform specific tasks like segmentation or classification with remarkable accuracy. This chapter introduces how QuPath incorporates these powerful tools, allowing you to run state-of-the-art AI models directly within your familiar analysis environment.

## The Need for Deeper Insights: Why Deep Learning?

Consider these challenging scenarios:

*   **Complex Segmentation:** Accurately outlining individual nuclei and cells in extremely dense or overlapping regions, or segmenting intricate glandular structures where boundaries are ambiguous.
*   **Subtle Classification:** Identifying tumor regions based on subtle textural patterns that are hard to define with simple rules, or classifying different immune cell subtypes based on fine morphological details.

While QuPath's standard tools ({doc}`../tutorials/cell_detection`, {doc}`../tutorials/pixel_classification`) are versatile, deep learning models often provide superior performance for these complex tasks because they can learn intricate patterns from data without explicit programming.

## Deep Learning via Extensions

QuPath's core functionality doesn't include deep learning algorithms directly. Instead, this power is added through **Extensions**. Extensions are add-on modules that enhance QuPath's capabilities. Several community-developed extensions bring deep learning into QuPath:

*   **[InstanSeg](instanseg.md):** Provides state-of-the-art nucleus and cell segmentation using models specifically trained for this purpose. Often yields highly accurate results even in challenging images.
*   **[StarDist](stardist.md):** Another excellent deep learning method for nucleus detection, particularly good at separating touching or overlapping nuclei.
*   **[WSInfer](wsinfer.md):** Focuses on *patch-based classification*. It runs models that classify small image tiles (patches), useful for tasks like identifying tumor regions, predicting biomarkers status directly from H&E, or scoring tissue patterns.
*   **[Deep Java Library (DJL) Extension](djl.md):** The foundational engine that *enables* many other extensions (like InstanSeg and WSInfer) to run deep learning models (primarily PyTorch and TensorFlow) within QuPath. It also allows direct scripting with DJL.
*   **[Bioimage Model Zoo Extension](bioimage.md):** Facilitates importing compatible models from the Bioimage.io model repository, often converting them into QuPath pixel classifiers.

Think of DJL as the engine, and extensions like InstanSeg, StarDist, and WSInfer as specialized tools that use this engine (or sometimes their own built-in methods) to perform specific tasks.

## Using Pre-trained Deep Learning Models

The most common way to use deep learning in QuPath is by applying **pre-trained models**. These are models that experts have already trained (often on large, diverse datasets) and made available for others to use.

### Example 1: Advanced Segmentation with InstanSeg

Let's say standard cell detection isn't working well on a particularly complex fluorescence image. InstanSeg might provide a better solution.

1.  **Install Extensions:** Ensure you have installed both the [Deep Java Library (DJL) Extension](djl.md) and the [InstanSeg Extension](instanseg.md).
2.  **Manage Engines (First time):** Open {menuselection}`Extensions --> Deep Java Library --> Manage DJL Engines`. Ensure the PyTorch engine is downloaded (click the download button if needed). This provides the necessary framework for InstanSeg.
3.  **Open InstanSeg UI:** Go to {menuselection}`Extensions --> InstanSeg --> InstanSeg`.
4.  **Select & Download Model:** Choose a suitable pre-trained model from the dropdown (e.g., a fluorescence nuclei model). If it's not local, click the download button.
5.  **Select Region:** Draw or select an [Annotation Object](03_objects__annotations___detections_.md) on your image where you want to perform segmentation.
6.  **Run:** Click the `Run` button in the InstanSeg dialog.

InstanSeg will process the selected region using the deep learning model and create detection objects representing the segmented nuclei or cells, similar to QuPath's standard detection commands but often with higher accuracy for supported image types.

:::{figure} images/instanseg_fl_results.jpg
:class: shadow-image mid-image
Example output of InstanSeg segmentation on a fluorescence image, creating detailed cell detections.
:::

InstanSeg (and StarDist) can also be run via scripts, which is essential for batch processing ([Chapter 6: Workflows & Scripting](06_workflows___scripting_.md)). A simplified InstanSeg script might look like this:

```groovy
// Simplified InstanSeg script example
// Assumes extensions are installed and PyTorch engine is available

// Define path where models are stored/downloaded
def modelDir = "/path/to/your/instanseg/models" 
// Define the specific model name (downloaded or local)
def modelName = "fluorescence_nuclei_and_cells-0.1.0" 

// Build and run the InstanSeg command
// Assumes an annotation is selected in QuPath
qupath.ext.instanseg.core.InstanSeg.builder(modelDir)
    .modelName(modelName) // Specify the model to use
    .device("cpu") // Or "gpu"/"mps" if available/configured
    .makeMeasurements(true) // Add measurements to detections
    .build()
    .detectObjects() // Run on selected annotations

print "InstanSeg detection complete!"
```

**Explanation:** This script configures InstanSeg using a builder pattern, specifying the model location, name, processing device (CPU/GPU), and whether to add measurements. It then runs the detection on the currently selected annotations.

### Example 2: Patch Classification with WSInfer

Imagine you want to automatically identify all regions containing tumor in a large H&E slide. WSInfer is designed for this.

1.  **Install Extensions:** Ensure you have installed the [Deep Java Library (DJL) Extension](djl.md) and the [WSInfer Extension](wsinfer.md).
2.  **Manage Engines (First time):** As before, ensure the PyTorch engine is downloaded via the DJL Manager.
3.  **Open WSInfer UI:** Go to {menuselection}`Extensions --> WSInfer --> WSInfer`.
4.  **Select & Download Model:** Choose a relevant model (e.g., a tumor detection model for your cancer type) and download it.
5.  **Select Region:** Draw or select an [Annotation Object](03_objects__annotations___detections_.md) covering the area to analyze.
6.  **Run:** Click `Run`.

WSInfer will process the region by dividing it into patches (tiles). It runs the deep learning model on each patch and assigns classifications and probability scores to corresponding [Tile Objects](03_objects__annotations___detections_.md) within QuPath. You can then visualize these results as a heatmap using the tools in the WSInfer pane.

:::{figure} images/wsinfer.png
:class: shadow-image small-image
The WSInfer UI allows model selection, running inference, and visualizing tile-based classification results.
:::

WSInfer workflows can also be scripted for batch processing, often generated directly from the UI's command history ([Chapter 6: Workflows & Scripting](06_workflows___scripting_.md)). A simple WSInfer script:

```groovy
// Simplified WSInfer script example
// Assumes extensions are installed and PyTorch engine is available

// Select the annotation(s) to process
selectAnnotations() 

// Specify the WSInfer model name (from the zoo)
def modelName = "kaczmarj/breast-tumor-resnet34.tcga-brca" 

// Run inference using the specified model
// Tiles will be created automatically within the selected annotations
qupath.ext.wsinfer.WSInfer.runInference(modelName) 

print "WSInfer classification complete!"
```

**Explanation:** This script selects the target annotations and then calls the WSInfer `runInference` command with the name of the desired pre-trained model. WSInfer handles tile creation and classification internally.

## Model Management and Sources

Where do these deep learning models come from?

*   **Extension-Managed:** Extensions like InstanSeg and WSInfer often provide curated lists of compatible models that can be downloaded directly through their user interfaces. They manage the storage of these models for you.
*   **Manual Download (e.g., StarDist):** For extensions like StarDist, you often need to download model files (e.g., `.pb` files) manually from sources like GitHub repositories and then specify the file path in your script.
*   **[Bioimage Model Zoo](bioimage.md):** This is a community effort to create a standardized repository for bioimage analysis models. The [QuPath Bioimage Model Zoo extension](bioimage.md) helps import compatible models (often requiring the [DJL Extension](djl.md) as well) and use them, typically as QuPath pixel classifiers.

## GPU Acceleration: Speeding Things Up

Deep learning inference can be computationally intensive. While models *can* run on your computer's main processor (CPU), using a compatible Graphics Processing Unit (GPU) – especially NVIDIA GPUs – can dramatically speed up the process, sometimes by 10x or more.

*   **Requirements:** Using a GPU typically requires specific hardware (an NVIDIA GPU) and software (compatible NVIDIA drivers and CUDA toolkit installed). Macs with Apple Silicon can use their built-in GPUs (Metal Performance Shaders - MPS) for acceleration with some frameworks like PyTorch, often without extra setup.
*   **Configuration:** The [DJL Extension](djl.md) attempts to detect and use compatible GPUs if the necessary drivers and libraries (like CUDA) are present *before* the deep learning engine (e.g., PyTorch with GPU support) is downloaded via the DJL Manager ({menuselection}`Extensions --> Deep Java Library --> Manage DJL Engines`).
*   **Setup Complexity:** Correctly setting up CUDA and drivers can be challenging due to strict version compatibility requirements between the GPU, driver, CUDA version, and the deep learning framework (PyTorch/TensorFlow). The [GPU support](gpu.md) documentation provides detailed guidance, often recommending the use of Conda environments to manage different CUDA versions.
*   **Extension Options:** Extensions like InstanSeg and WSInfer usually provide a dropdown in their UI or a parameter in their script builders (`.device("gpu")`) to specify whether to *attempt* using the GPU.

:::{tip}
If you have a compatible GPU, investing time in setting it up correctly (following the [GPU support](gpu.md) guide) can significantly reduce processing times for deep learning tasks. If not, CPU inference is still possible, just slower.
:::

## Under the Hood: How It Works

Let's trace the steps when you run a deep learning command via an extension:

1.  **User Action:** You click `Run` in an extension UI (like InstanSeg) or execute a script calling an extension's function.
2.  **QuPath Extension:** The specific extension (e.g., InstanSeg) takes over.
    *   It identifies the target region(s) (selected annotations).
    *   It prepares the input data for the model. This usually involves reading image tiles/patches from the [Image Server](02_image_handling___pixels.md) at the resolution the model expects.
    *   It may perform pre-processing steps (like normalization) defined by the model or extension.
3.  **DJL Interaction:** The extension passes the prepared image data (often as multi-dimensional arrays/tensors) to the Deep Java Library (DJL). It also tells DJL which model file to use and which engine (PyTorch/TensorFlow) is needed.
4.  **DJL Engine:** DJL loads the specified model using the appropriate engine (e.g., PyTorch). It handles the communication with the underlying deep learning framework.
5.  **Inference:** The engine performs the core computation ("inference") on the input data using the model's network architecture and learned weights. If a GPU is configured and available, this computation happens on the GPU; otherwise, it uses the CPU.
6.  **Results:** The engine returns the model's output (e.g., probability maps for segmentation, class scores for classification) back to DJL.
7.  **Extension Processing:** DJL passes the results back to the QuPath extension. The extension interprets these raw outputs.
    *   For segmentation (InstanSeg/StarDist), it converts probability maps and coordinate predictions into polygons defining object boundaries.
    *   For classification (WSInfer), it extracts class probabilities or labels.
8.  **QuPath Object Creation:** The extension creates the appropriate QuPath [Objects](03_objects__annotations___detections_.md) (e.g., Detection objects for cells, Tile objects with classifications) and adds them to the image hierarchy, storing results as [Classifications](04_classifications.md) and [Measurements](05_measurements___analysis.md).

Here's a simplified sequence diagram illustrating this flow:

```mermaid
sequenceDiagram
    participant User
    participant QuPathExt as QuPath Extension (e.g., InstanSeg)
    participant DJL as Deep Java Library
    participant Engine as DL Engine (PyTorch/TF on CPU/GPU)
    participant QObjs as QuPath Objects/Data

    User->>QuPathExt: Trigger Run (UI or Script)
    QuPathExt->>QObjs: Request Image Data (Tiles/Patches)
    QuPathExt->>DJL: Send Image Data & Model Info
    DJL->>Engine: Load Model & Prepare Input
    Engine->>Engine: Perform Inference
    Engine-->>DJL: Return Raw Results (Probabilities/Scores)
    DJL-->>QuPathExt: Forward Raw Results
    QuPathExt->>QuPathExt: Post-process Results (e.g., Thresholding, Polygon Creation)
    QuPathExt->>QObjs: Create/Update Detections, Tiles, Classifications, Measurements
    QuPathExt-->>User: Indicate Completion
```

This highlights how extensions act as intermediaries, using DJL to orchestrate the interaction between QuPath's image data and the external deep learning frameworks, finally translating the AI model's output back into meaningful QuPath objects.

## Conclusion

Deep Learning integration significantly expands QuPath's analytical power, enabling sophisticated segmentation and classification tasks that might be intractable with traditional methods. By leveraging **Extensions** like InstanSeg, StarDist, and WSInfer, often powered by the **Deep Java Library (DJL)** engine, users can apply **pre-trained models** directly within QuPath. While CPU inference is possible, **GPU acceleration** offers substantial speed benefits but may require careful setup. Understanding how these extensions work and how to manage models allows you to incorporate cutting-edge AI into your digital pathology workflows.

This chapter concludes our exploration of QuPath's core concepts and analysis capabilities. The final chapter shifts focus to the infrastructure behind this documentation itself.

**Next Chapter:** [Documentation Build System (Sphinx/RTD/MyST)](09_documentation_build_system__sphinx_rtd_myst_.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)