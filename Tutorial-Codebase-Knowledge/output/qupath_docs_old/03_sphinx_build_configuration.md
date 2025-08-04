# Chapter 3: Sphinx Build Configuration

```markdown
# Chapter 3: Sphinx Build Configuration (`conf.py`)

## 3.1 Overview

The `conf.py` file serves as the central configuration hub for the Sphinx documentation build process within the `qupath-docs` project. It is a standard Python script executed by Sphinx at the beginning of any build operation (`sphinx-build`). This file dictates essential project parameters, enables and configures extensions, selects the visual theme, defines custom static asset locations, and injects project-specific settings like substitutions.

Understanding `conf.py` is crucial for managing the documentation build. It specifies:
*   **Project Metadata:** Name, author, version, copyright information.
*   **Core Functionality:** Enabled Sphinx extensions that add features like Markdown parsing (`myst-parser`), theming (`sphinx_rtd_theme`), or design elements (`sphinx_design`).
*   **Output Formatting:** HTML theme selection, theme-specific options, custom CSS/JS inclusion, and paths for static assets like images and stylesheets.
*   **Content Processing:** Configuration for extensions, such as enabling specific MyST features or defining global substitutions used across documentation pages.
*   **Build Behavior:** Settings that control how Sphinx processes source files, handles links, and generates the final output.

Think of `conf.py` as the blueprint and control panel for Sphinx. Modifying this file directly impacts how the QuPath documentation is structured, rendered, and behaves.

## 3.2 Location and Structure

The `conf.py` file is typically located in the root of the Sphinx source directory (often named `docs/` or `source/`). Sphinx automatically detects and executes this file when the `sphinx-build` command is run within that directory structure.

While the order of settings within `conf.py` is generally flexible (as it's a Python script), it's conventionally organized into logical sections:

1.  **Path Setup:** (Optional) Modifying `sys.path` if custom Python extensions or modules need to be discoverable.
2.  **Project Information:** Basic metadata about the documentation project.
3.  **General Configuration:** Core Sphinx settings, including extensions, source file parsing, ignored patterns, and the main entry point.
4.  **Options for HTML Output:** Settings specific to the HTML builder, such as theme, static files, CSS, JavaScript, logo, and favicon.
5.  **Extension-Specific Configuration:** Blocks dedicated to configuring the behavior of enabled extensions (e.g., `myst_parser`, `autosectionlabel`).

## 3.3 Core Configuration Sections in `qupath-docs`

Let's examine the key configuration variables used in the `qupath-docs` `conf.py` file.

### 3.3.1 Project Information

These variables define fundamental metadata displayed in the documentation output.

```python
# File: conf.py
# -- Project information -----------------------------------------------------

project = 'QuPath'
copyright = '2019-2025, QuPath docs authors'
author = 'QuPath authors'

# Variables for current QuPath version
release = '0.6.0-rc4' # The full version, including alpha/beta/rc tags.
version = '0.6'       # The short X.Y version.
java_version = '21'
```

*   `project`: The official name of the project (e.g., 'QuPath'). Appears prominently in the documentation header and title.
*   `copyright`: Copyright notice, typically displayed in the footer.
*   `author`: The list of authors, also often shown in the footer or metadata.
*   `release`: The full, detailed version string for the project being documented (e.g., '0.6.0-rc4'). Used where precise versioning is needed.
*   `version`: A shorter, major.minor version string (e.g., '0.6'). Often used for simpler version references or directory naming.
*   `java_version`: A custom variable defined to hold the required Java version. This is not a standard Sphinx variable but is used later in substitutions (see Section 3.3.4 and Chapter 5).

### 3.3.2 General Configuration

This section controls core Sphinx behavior and enabled features.

```python
# File: conf.py
# -- General configuration ---------------------------------------------------

extensions = [
    'myst_parser',          # Parse .md files using MyST-Parser (Chapter 1)
    'sphinx_rtd_theme',     # Provide the ReadTheDocs theme (Chapter 2)
    'sphinx_design',        # Enable UI components like grids, cards, tabs
    'sphinx.ext.autosectionlabel' # Allow referencing sections using labels
]

templates_path = ['_templates'] # Paths for custom page templates (if any)

exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store'] # Ignore these files/dirs

master_doc = 'index' # The root document (homepage) file name (without extension)
# Note: 'root_doc' is preferred over 'master_doc' in newer Sphinx versions.

highlight_language = 'groovy' # Default language for code syntax highlighting
```

*   `extensions`: A list of strings naming the Sphinx extensions to load. This is fundamental for adding functionality beyond Sphinx's core capabilities.
    *   `myst_parser`: Enables parsing Markdown files (`.md`) and using MyST syntax (detailed in [Chapter 1](01_myst_markdown_integration.md)).
    *   `sphinx_rtd_theme`: Provides the theme used for HTML output (detailed in [Chapter 2](02_documentation_theming___styling.md)).
    *   `sphinx_design`: Adds directives for creating richer UI components like grids, cards, dropdowns, and tabs.
    *   `sphinx.ext.autosectionlabel`: Automatically creates labels for every section header based on the header text. This allows linking to sections using the `:ref:` role (e.g., `:ref:`My Section Title`). **Caution:** Section titles must be unique across the project, or the build will issue warnings. Setting `autosectionlabel_prefix_document = True` (not currently set in `qupath-docs`) can help by prefixing labels with the document path.
*   `templates_path`: Specifies directories containing custom Jinja2 templates to override or extend theme templates. `qupath-docs` currently has this but may not actively use overrides.
*   `exclude_patterns`: A list of glob-style patterns. Files or directories matching these patterns are ignored during the source file discovery phase. Essential for excluding build artifacts or system files.
*   `master_doc` (or `root_doc`): Specifies the filename (without extension) of the document that serves as the main entry point or homepage (e.g., `index.md` maps to `'index'`).
*   `highlight_language`: Sets the default programming language for syntax highlighting in code blocks where no specific language is declared. For `qupath-docs`, this is set to `'groovy'`, reflecting QuPath's scripting language.

### 3.3.3 Options for HTML Output

These settings configure the appearance and assets of the generated HTML documentation. Many of these were introduced in [Chapter 2](02_documentation_theming___styling.md).

```python
# File: conf.py
# -- Options for HTML output -------------------------------------------------

html_theme = 'sphinx_rtd_theme' # Select the base theme (Chapter 2)

html_static_path = ['_static'] # Path(s) for custom static files (CSS, JS, images) (Chapter 2)

html_theme_options = { # Theme-specific configuration (Chapter 2)
    'style_nav_header_background': '#343131'
    # ... other theme options ...
}

html_css_files = [ # Custom CSS files to include (relative to static path) (Chapter 2)
    'css/custom.css',
]

html_logo = 'docs/images/qupath_128.png' # Path to logo image (relative to conf.py dir)

html_favicon = 'docs/images/QuPath.ico' # Path to favicon file (.ico)
```

*   `html_theme`: Specifies the name of the theme to use (e.g., `'sphinx_rtd_theme'`).
*   `html_static_path`: A list of directories (relative to `conf.py`) containing static files (CSS, JS, images, fonts) that should be copied to the output's `_static` directory.
*   `html_theme_options`: A dictionary of options passed directly to the theme for customization. The available options depend entirely on the chosen `html_theme`.
*   `html_css_files`: A list of CSS filenames (relative to `html_static_path`) to be included in the HTML `<head>`. Used to load custom stylesheets like `custom.css`.
*   `html_logo`: Path to an image file to be displayed as the logo in the documentation sidebar/header. The path is relative to the directory containing `conf.py`.
*   `html_favicon`: Path to a favicon file (`.ico`, `.png`, etc.) to be used for browser tabs and bookmarks.

### 3.3.4 Extension-Specific Configuration

This part of `conf.py` contains settings that control the behavior of specific enabled extensions.

```python
# File: conf.py

# -- MyST Parser Configuration (Chapter 1) -----------------------------------
myst_enable_extensions = [
    "amsmath", "colon_fence", "deflist", "dollarmath", "fieldlist",
    "html_admonition", "html_image", "replacements", "smartquotes",
    "strikethrough", "substitution", "tasklist",
]

myst_substitutions = {
    # Version Placeholders (Chapter 5)
    "java_version": java_version,
    "qp_release": release,
    "qp_version": version,

    # Icon Substitutions (Chapter 4)
    "icon_rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" class="inline-icon" />',
    "tool_rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" class="tool-icon" />',
    # ... many more icon definitions ...
}

# -- Global RST Snippets ----------------------------------------------------
rst_prolog = """
.. |br| raw:: html

  <br/>

.. |vertical_ellipsis| unicode:: 0x22EE

.. |copyright| unicode:: 0xA9
"""
```

*   `myst_enable_extensions`: (Covered in [Chapter 1](01_myst_markdown_integration.md)) A list of strings enabling specific syntax features within MyST Markdown (e.g., `colon_fence` for directives, `substitution` for `{{key}}` replacements).
*   `myst_substitutions`: (Covered in [Chapter 1](01_myst_markdown_integration.md)) A dictionary defining key-value pairs for substitution. Keys used like `{{key}}` in Markdown (`.md`) files are replaced with their corresponding values during the build. This is heavily used in `qupath-docs` for managing icons ([Chapter 4](04_icon_substitutions.md)) and version placeholders ([Chapter 5](05_version_placeholders.md)). Note how Python variables defined earlier (`java_version`, `release`, `version`) are reused here.
*   `rst_prolog`: A string containing ReStructuredText (RST) markup that is prepended to *every* source file before parsing. This is useful for defining global substitutions or roles available across all documents. In `qupath-docs`, it defines:
    *   `|br|`: A substitution for an HTML line break (`<br/>`), usable in both RST and MyST as `|br|`.
    *   `|vertical_ellipsis|`: A substitution for the vertical ellipsis character (⋮), usable as `|vertical_ellipsis|`.
    *   `|copyright|`: A substitution for the copyright symbol (©), usable as `|copyright|`.

## 3.4 Role in the Build Process

The `conf.py` file is the first critical component processed by Sphinx when initiating a build. Its settings orchestrate the entire workflow.

```mermaid
graph TD
    subgraph "Sphinx Build Initialization"
        A[sphinx-build command] --> B(Load and Execute conf.py);
    end

    subgraph "Configuration Application"
        B --> C{Parse Project Info (project, version, author)};
        B --> D{Load Extensions (extensions list)};
        B --> E{Configure Extensions (myst_*, etc.)};
        B --> F{Select & Configure Theme (html_theme, html_theme_options)};
        B --> G{Identify Static Assets (html_static_path, html_css_files, html_logo)};
        B --> H{Set Build Parameters (exclude_patterns, highlight_language, master_doc)};
    end

    subgraph "Subsequent Build Stages"
        I[Discover Source Files] --> J{Parse Files (using myst-parser based on D, E)};
        J --> K{Apply Theme & Generate HTML (using F, G)};
        K --> L[Copy Static Files (using G)];
        L --> M[Final Documentation Output];
    end

    style B fill:#f9f,stroke:#333,stroke-width:2px
```

1.  **Execution:** Sphinx executes `conf.py` as a Python script.
2.  **Configuration Loading:** All variables defined in `conf.py` are loaded into Sphinx's build environment configuration.
3.  **Extension Loading:** Extensions listed in the `extensions` variable are imported and initialized.
4.  **Settings Propagation:** Configuration values (e.g., `html_theme`, `myst_substitutions`, `exclude_patterns`) are used by Sphinx core and the loaded extensions to guide subsequent steps like source file discovery, parsing, transformation, and final output generation (e.g., HTML rendering).

Any change in `conf.py` requires rebuilding the documentation for the changes to take effect.

## 3.5 Summary

`conf.py` is the authoritative configuration file for the Sphinx build process in `qupath-docs`. It defines project metadata, enables crucial features via extensions like `myst-parser` and `sphinx_rtd_theme`, controls the HTML output's appearance through theme selection and custom assets, and provides project-wide settings like substitutions and default highlighting.

Key configurations include:
*   **Project Identification:** `project`, `version`, `release`, `author`, `copyright`.
*   **Feature Enablement:** `extensions` list.
*   **HTML Appearance:** `html_theme`, `html_static_path`, `html_css_files`, `html_theme_options`, `html_logo`, `html_favicon`.
*   **Content Customization:** `myst_enable_extensions`, `myst_substitutions`, `rst_prolog`.
*   **Build Control:** `exclude_patterns`, `master_doc`, `highlight_language`.

By understanding and managing `conf.py`, developers can effectively control the structure, content processing, and visual presentation of the entire QuPath documentation website. This file integrates concepts from previous chapters (MyST configuration, Theming) and sets the stage for features discussed in subsequent chapters (Icon Substitutions, Version Placeholders).

---

**Previous Chapter:** [Chapter 2: Documentation Theming & Styling](02_documentation_theming___styling.md)
**Next Chapter:** [Chapter 4: Icon Substitutions](04_icon_substitutions.md)
```

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)