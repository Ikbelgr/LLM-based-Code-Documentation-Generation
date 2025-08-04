# Chapter 4: Icon Substitutions

```markdown
# Chapter 4: Icon Substitutions

## 4.1 Overview

The QuPath documentation frequently refers to specific tools and elements within the QuPath user interface (UI). To ensure these references are clear, consistent, and visually representative, the `qupath-docs` project employs an **Icon Substitution** system. This system leverages the `myst_substitutions` feature provided by `myst-parser` (introduced in [Chapter 1](01_myst_markdown_integration.md)) and configured in `conf.py` ([Chapter 3](03_sphinx_build_configuration.md)).

Essentially, Icon Substitutions define short, memorable keys (e.g., `{{icon_brush}}`, `{{tool_wand}}`) within the `conf.py` file. Each key maps directly to a pre-defined HTML `<img>` tag pointing to the corresponding icon image file. During the Sphinx build process, these keys are automatically replaced with their respective HTML image tags. This mechanism provides:

*   **Consistency:** Guarantees that the same icon image is used everywhere a specific UI element is mentioned.
*   **Maintainability:** Allows updating icon paths or styling in a single location (`conf.py` and related CSS) which propagates across the entire documentation.
*   **Authoring Efficiency:** Simplifies the process for authors, who only need to remember and type a short key instead of complex HTML markup.
*   **Styling Control:** Enables applying specific CSS classes to icons for different contexts (e.g., small inline icons vs. larger toolbar-style icons), as configured in [Chapter 2](02_documentation_theming___styling.md).

Think of it as a centrally managed library of official QuPath icon "stamps" that authors can easily apply within their Markdown text.

## 4.2 Configuration: Defining Icon Substitutions in `conf.py`

The core of the Icon Substitution system resides within the `myst_substitutions` dictionary in the `conf.py` file. This dictionary holds key-value pairs where the keys are the substitution identifiers used in Markdown, and the values are the HTML strings to be inserted.

### 4.2.1 Structure of Icon Definitions

Each icon substitution is defined as follows:

```python
# File: conf.py

myst_substitutions = {
    # ... other substitutions (like version placeholders from Chapter 5) ...

    # --- Example: Brush Tool Icon Definitions ---

    # Raw/Default (less common, no specific styling class)
    "brush": '<img src="../images/icons/BRUSH_TOOL.png" />',

    # Inline Icon Variant (small, aligns with text)
    "icon_brush": '<img src="../images/icons/BRUSH_TOOL.png" class="inline-icon" />',

    # Tool Icon Variant (larger, potentially block display for toolbars/visual aids)
    "tool_brush": '<img src="../images/icons/BRUSH_TOOL.png" class="tool-icon" />',

    # --- Example: Wand Tool Icon Definitions ---
    "wand": '<img src="../images/icons/WAND_TOOL.png" />',
    "icon_wand": '<img src="../images/icons/WAND_TOOL.png" class="inline-icon" />',
    "tool_wand": '<img src="../images/icons/WAND_TOOL.png" class="tool-icon" />',

    # --- Example: Rectangle Tool Icon Definitions ---
    "rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" />',
    "icon_rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" class="inline-icon" />',
    "tool_rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" class="tool-icon" />',

    # ... many more icon definitions following this pattern ...
}
```

**Key Components:**

*   **Substitution Key:** The identifier used in Markdown, enclosed in double curly braces (e.g., `{{icon_brush}}`).
    *   A common convention in `qupath-docs` is to use prefixes:
        *   `icon_`: For small icons intended to be used inline with text.
        *   `tool_`: For potentially larger icons representing tools, often displayed more prominently or as block elements.
        *   (No prefix): A base definition, often without specific styling classes (less frequently used directly).
*   **HTML Value:** A string containing an HTML `<img>` tag.
    *   `src`: Specifies the path to the icon image file. **Crucially, this path is relative to the final location of the built HTML file, not `conf.py`**. Careful path management is needed, often assuming a standard output structure (e.g., `../images/icons/` might be relative from a chapter file inside a subdirectory).
    *   `class`: Assigns CSS classes (e.g., `inline-icon`, `tool-icon`) to the image. These classes are defined in the custom CSS file (`_static/css/custom.css`, discussed in [Chapter 2](02_documentation_theming___styling.md)) to control size, alignment, margins, etc.

### 4.2.2 CSS Styling Classes (`inline-icon`, `tool-icon`)

The power of using different keys (like `icon_` vs `tool_`) comes from the associated CSS classes. These classes allow visual differentiation based on context.

**Example CSS Definitions (from `_static/css/custom.css`):**

```css
/* File: _static/css/custom.css (Illustrative Example) */

/* Style for small icons used inline with text */
img.inline-icon {
  vertical-align: middle; /* Align icon vertically with surrounding text */
  height: 1.2em;         /* Set height relative to font size */
  margin: 0 0.1em;       /* Small horizontal spacing */
  display: inline-block; /* Ensure it behaves like text */
}

/* Style for larger icons representing tools */
img.tool-icon {
  vertical-align: middle; /* Can also be used inline */
  height: 2em;          /* Larger height */
  margin: 0 0.2em;       /* Slightly more spacing */
  display: inline-block;
  /* Alternative: display: block; margin: 0.5em auto; /* For centered block display */
}

/* Base style for images substituted without a specific class */
/* (Less specific, may inherit default image styles) */
/* img { ... } */
```

By defining these classes, we ensure that using `{{icon_brush}}` renders a small icon suitable for embedding within a sentence, while `{{tool_brush}}` might render a slightly larger icon, perhaps used in a list of tools or a visual guide.

### 4.2.3 Dependency: `substitution` Extension

This entire system relies on the `substitution` extension being enabled within the `myst_enable_extensions` list in `conf.py`, as detailed in [Chapter 1 (Section 1.2.2)](01_myst_markdown_integration.md#122-enabling-specific-myst-features-myst_enable_extensions) and [Chapter 3 (Section 3.3.4)](03_sphinx_build_configuration.md#334-extension-specific-configuration).

```python
# File: conf.py
myst_enable_extensions = [
    # ... other extensions ...
    "substitution",   # CRITICAL: Enables {{key}} replacements
    # ... other extensions ...
]
```

Without this extension enabled, the `{{key}}` syntax will not be processed, and the substitutions will not occur.

## 4.3 Usage in Markdown

Using icon substitutions in Markdown documents (`.md` files) is straightforward. Authors simply insert the desired substitution key enclosed in double curly braces wherever the icon should appear.

**Example Markdown:**

```markdown
## Drawing Annotations

QuPath provides several tools for creating annotations:

*   **Rectangle Tool:** Use the {{tool_rectangle}} **Rectangle** tool to draw simple rectangular annotations. Select it from the toolbar.
*   **Ellipse Tool:** Similarly, the {{tool_ellipse}} **Ellipse** tool creates elliptical regions.
*   **Polygon Tool:** For complex shapes, the {{icon_polygon}} **Polygon** tool allows clicking vertices.
*   **Brush Tool:** For freehand drawing or fine-tuning boundaries, use the {{icon_brush}} **Brush** tool. It works well with the {{icon_wand}} **Wand** for quick selections.

Remember to switch back to the {{icon_move}} **Move** tool to navigate the image viewer.
```

**Rendered Output (Conceptual HTML):**

```html
<h2>Drawing Annotations</h2>

<p>QuPath provides several tools for creating annotations:</p>

<ul>
  <li><p><strong>Rectangle Tool:</strong> Use the <img src="../images/icons/RECTANGLE_TOOL.png" class="tool-icon" /> <strong>Rectangle</strong> tool to draw simple rectangular annotations. Select it from the toolbar.</p></li>
  <li><p><strong>Ellipse Tool:</strong> Similarly, the <img src="../images/icons/ELLIPSE_TOOL.png" class="tool-icon" /> <strong>Ellipse</strong> tool creates elliptical regions.</p></li>
  <li><p><strong>Polygon Tool:</strong> For complex shapes, the <img src="../images/icons/POLYGON_TOOL.png" class="inline-icon" /> <strong>Polygon</strong> tool allows clicking vertices.</p></li>
  <li><p><strong>Brush Tool:</strong> For freehand drawing or fine-tuning boundaries, use the <img src="../images/icons/BRUSH_TOOL.png" class="inline-icon" /> <strong>Brush</strong> tool. It works well with the <img src="../images/icons/WAND_TOOL.png" class="inline-icon" /> <strong>Wand</strong> for quick selections.</p></li>
</ul>

<p>Remember to switch back to the <img src="../images/icons/MOVE_TOOL.png" class="inline-icon" /> <strong>Move</strong> tool to navigate the image viewer.</p>
```

Notice how the simple `{{key}}` placeholders in Markdown are replaced by the full HTML `<img>` tags defined in `conf.py`, complete with their respective image paths and CSS classes.

## 4.4 Role in Build Process

Icon substitutions are processed early in the Sphinx build cycle by the `myst-parser` extension.

```mermaid
flowchart TD
    subgraph Authoring
        A[Author writes MyST Markdown: `Use the {{icon_brush}} tool.`]
    end

    subgraph Sphinx Build Process
        B{Sphinx starts build} --> C{Loads `conf.py`};
        C -- Reads `myst_substitutions` --> D[Stores Substitution Map];
        C -- Reads `myst_enable_extensions` --> E{Initializes `myst-parser`};
        E -- Has `substitution` enabled --> F{`myst-parser` processes `.md` file};
        A --> F;
        F -- Encounters `{{icon_brush}}` --> G{Looks up `icon_brush` in Map (D)};
        G -- Found: Value is HTML string --> H{Replaces `{{icon_brush}}` with `<img src='...' class='inline-icon' />`};
        H --> I{Sphinx processes the document (now with HTML)};
        I --> J{HTML Writer generates final page};
        K[Custom CSS (`custom.css`)] --> J;
        J -- Applies CSS rules based on `.inline-icon` class --> L[Final HTML Output with Styled Icon];
    end

    style C fill:#f9f,stroke:#333,stroke-width:2px
    style D fill:#ccf,stroke:#333,stroke-width:1px
    style H fill:#cfc,stroke:#333,stroke-width:1px
```

1.  **Configuration Load:** Sphinx executes `conf.py` and loads the `myst_substitutions` dictionary into memory. It also enables the `substitution` feature for `myst-parser`.
2.  **Parsing:** `myst-parser` reads a Markdown (`.md`) source file.
3.  **Substitution:** When `myst-parser` encounters a `{{key}}` pattern, it looks up `key` in the loaded `myst_substitutions` map.
4.  **Replacement:** If the key is found, `myst-parser` replaces the `{{key}}` text with the corresponding value (the HTML `<img>` string) directly in the document's internal representation *before* passing it to later Sphinx stages.
5.  **HTML Generation:** The standard Sphinx HTML writer processes the document, now containing the raw HTML `<img>` tags.
6.  **Styling:** When the browser renders the final HTML page, the CSS rules defined in `custom.css` (linked as per [Chapter 2](02_documentation_theming___styling.md)) are applied to the `<img>` tags based on their assigned classes (`inline-icon`, `tool-icon`), controlling their final appearance.

## 4.5 Management and Best Practices

*   **Centralized Icons:** Keep all source icon images in a well-defined location (e.g., `docs/images/icons/`).
*   **Consistent Naming:** Use a clear and consistent naming convention for substitution keys (e.g., `icon_` prefix for inline, `tool_` for toolbar/larger).
*   **Relative Paths:** Pay close attention to the relative `src` paths in the `<img>` tags within `conf.py`. These paths must be correct relative to the *final location* of the HTML files where the substitutions will be used. Using root-relative paths (e.g., `/images/icons/...` if the web server setup allows) can sometimes simplify this, but relative paths like `../images/icons/...` are common when source files are nested.
*   **CSS Definitions:** Ensure corresponding CSS rules exist in `custom.css` for any classes used in the substitutions (e.g., `.inline-icon`, `.tool-icon`).
*   **Add New Icons Systematically:** When a new icon needs to be added:
    1.  Add the image file to the designated icon directory.
    2.  Define the corresponding substitution key(s) (e.g., `icon_newtool`, `tool_newtool`) in `conf.py`, including the correct path and desired CSS class.
    3.  Use the new `{{key}}` in Markdown files.
    4.  Rebuild the documentation.

## 4.6 Summary

The Icon Substitution system in `qupath-docs` is a powerful mechanism for embedding UI icons consistently and efficiently within the documentation. By leveraging `myst_substitutions` defined in `conf.py` and associated CSS styling, it allows authors to use simple `{{key}}` placeholders, which are automatically replaced during the build process with correctly pathed and styled HTML `<img>` tags.

This system relies on:
*   The `substitution` extension enabled in `myst_enable_extensions`.
*   A comprehensive `myst_substitutions` dictionary in `conf.py` mapping keys to HTML `<img>` tags.
*   Carefully managed relative paths to icon image files within the HTML strings.
*   CSS classes (e.g., `inline-icon`, `tool-icon`) defined in `custom.css` to control visual presentation.

This approach significantly improves maintainability, enforces visual consistency across the documentation, and simplifies the authoring workflow when referencing QuPath UI elements.

---

**Previous Chapter:** [Chapter 3: Sphinx Build Configuration](03_sphinx_build_configuration.md)
**Next Chapter:** [Chapter 5: Version Placeholders](05_version_placeholders.md)
```

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)