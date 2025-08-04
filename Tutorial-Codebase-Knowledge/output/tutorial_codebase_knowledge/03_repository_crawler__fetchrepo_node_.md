# Chapter 3: Repository Crawler (FetchRepo Node)

Welcome back! In the last chapter, [Chapter 2: Tutorial Compilation (CombineTutorial Node)](02_tutorial_compilation__combinetutorial_node_.md), we saw how the `CombineTutorial` node acts like an editor, assembling the final tutorial files at the *end* of our process.

Now, let's rewind all the way to the very beginning. Before we can analyze code, write chapters, or combine anything, we need the most fundamental ingredient: the source code itself! This chapter explores the first crucial step in our workflow: getting the code.

## The Challenge: Getting the Right Books

Imagine you want to write a guide about a specific topic, say, "Introduction to Python Programming". Your first step isn't writing; it's gathering your source material! You'd go to a library or bookstore to get the relevant Python books.

Our project faces a similar challenge. To create a tutorial *about* a codebase, we first need to *get* that codebase.

**Use Case:** Let's say we want to generate a tutorial for the `requests` library, a popular Python tool for making web requests. We need a way to automatically download its source code files from its GitHub repository. But we don't necessarily need *every* single file. We probably want the main Python files (`*.py`), but maybe we want to skip test files (`test_*.py`), documentation files (`docs/*`), or very large files that aren't core to understanding the library.

## The Solution: The `FetchRepo` Node

This is where the **`FetchRepo` Node** comes in. It's the very first worker on our assembly line, responsible for gathering the source code we need to analyze.

**Analogy:** Think of the `FetchRepo` node as a helpful **librarian**. You give the librarian a request:
*   "I need the books from the 'Python Requests Library' section (the repository URL or local directory)."
*   "Please only bring me books written in Python (`*.py`)." (Include pattern)
*   "Don't bring any books from the 'Testing Section' (`tests/*`)." (Exclude pattern)
*   "And please skip any book that's over 100 pages long (a size limit)." (Max file size)

The `FetchRepo` librarian then goes to the shelves (GitHub or your computer) and fetches exactly the files (books) that match your criteria.

## Key Concepts

1.  **Entry Point:** `FetchRepo` is the `start` node in our workflow (remember `Flow(start=fetch_repo)` from [Chapter 1](01_workflow_orchestration__flow_.md)). Everything begins here.
2.  **Code Source:** It can fetch code from two places:
    *   A public **GitHub repository** (using its URL).
    *   A **local directory** on your computer.
3.  **Filtering:** It doesn't just grab everything. It uses rules to select only the relevant files:
    *   **Include Patterns:** Which file types or names *to* fetch (e.g., `*.py`, `*.js`).
    *   **Exclude Patterns:** Which files or directories *to ignore* (e.g., `tests/*`, `node_modules/*`, `*.log`).
    *   **Max File Size:** A limit (in bytes) to avoid fetching huge files that might not be source code or could slow down analysis.
4.  **Output:** Its main job is to produce a list of files, where each item contains the file's path and its text content. This list is then passed on to the next node in the flow.

## How to Use `FetchRepo` (via `main.py`)

You don't usually interact with `FetchRepo` directly. Instead, you provide instructions to it when you run the main script (`main.py`) from your command line.

Here's how you tell the "librarian" what to fetch:

```bash
# Example 1: Fetch from a GitHub repository
python main.py --repo https://github.com/psf/requests \
               --include "*.py" \
               --exclude "tests/*" \
               --max-size 100000 \
               --output ./my_requests_tutorial

# Example 2: Fetch from a local directory
python main.py --dir /path/to/my/local/project \
               --include "*.js" "*.css" \
               --exclude "node_modules/*" "dist/*" \
               --output ./my_local_project_tutorial
```

Let's break down the arguments:

*   `--repo` or `--dir`: You **must** provide one of these to tell `FetchRepo` where to look (GitHub URL or local path).
*   `--include`: (Optional) Specifies patterns for files to *keep*. If you don't provide it, it uses a default set of common code file types.
*   `--exclude`: (Optional) Specifies patterns for files or folders to *ignore*. If you don't provide it, it uses a default set of common non-source directories (like `tests`, `.git`, `node_modules`).
*   `--max-size`: (Optional) Sets the maximum size (in bytes) for a file to be included (default is 100,000 bytes, or about 100KB).
*   `--output`: Tells the *final* node ([`CombineTutorial`](02_tutorial_compilation__combinetutorial_node_.md)) where to save the generated tutorial files.
*   `--name`: (Optional) Give your project a specific name. If omitted, `FetchRepo` tries to guess it from the URL or directory name.
*   `--token`: (Optional) Your GitHub Personal Access Token. Needed for private repositories or to avoid hitting rate limits on public ones. Can also be set via an environment variable `GITHUB_TOKEN`.

**What happens after `FetchRepo` runs?**

It takes the files it fetched (those that matched the include/exclude/size rules) and puts them into the shared data storage that all nodes can access. Specifically, it populates `shared["files"]` with a list like this:

```python
# Example content of shared["files"] after FetchRepo runs:
[
  ('requests/__init__.py', '# Requests HTTP Library ...'),
  ('requests/api.py', 'def get(url, params=None, **kwargs): ...'),
  ('requests/models.py', 'class Request(PreparedRequest): ...')
  # ... more files
]
```
This list contains tuples, where each tuple is `(file_path, file_content)`. This data is then ready for the next node in the workflow.

## Under the Hood: How `FetchRepo` Works

Let's trace the steps when `FetchRepo` runs as part of the flow:

```mermaid
sequenceDiagram
    participant User
    participant M as main.py
    participant F as Flow
    participant FR as FetchRepo Node
    participant C as Crawler (GitHub/Local)

    User->>M: Runs `python main.py --repo ... --include ...`
    M->>M: Parses arguments (URL, includes, etc.)
    M->>M: Stores arguments in `shared` dictionary
    M->>F: Creates and runs `tutorial_flow`
    F->>FR: Calls `FetchRepo.prep(shared)` (Start Node)
    FR->>FR: Reads URL, filters from `shared`
    FR-->>F: Returns prepared data
    F->>FR: Calls `FetchRepo.exec(prep_res)`
    FR->>FR: Checks if repo_url or local_dir is set
    alt GitHub Repo
        FR->>C: Calls `crawl_github_files(url, token, filters...)`
        C->>C: Uses GitHub API or Clones Repo
        C->>C: Reads files matching filters
        C-->>FR: Returns dict of {path: content}
    else Local Directory
        FR->>C: Calls `crawl_local_files(dir, filters...)`
        C->>C: Walks directory tree
        C->>C: Reads files matching filters
        C-->>FR: Returns dict of {path: content}
    end
    FR->>FR: Converts dict to list of (path, content) tuples
    FR-->>F: Returns the list of files
    F->>FR: Calls `FetchRepo.post(shared, prep_res, exec_res)`
    FR->>FR: Saves the file list into `shared["files"]`
    F->>F: Proceeds to the next node in the flow...
```

Now let's look at the `FetchRepo` code in `nodes.py`. Remember the `prep`, `exec`, `post` steps for a `Node`?

1.  **`prep` (Prepare):** Gets the instructions ready. It reads the `repo_url`, `local_dir`, `include_patterns`, `exclude_patterns`, `max_file_size`, and `github_token` from the `shared` dictionary (which `main.py` filled based on your command-line arguments). It also figures out the `project_name` if you didn't provide one.

    ```python
    # --- Simplified from nodes.py ---
    class FetchRepo(Node):
        def prep(self, shared):
            repo_url = shared.get("repo_url")
            local_dir = shared.get("local_dir")
            project_name = shared.get("project_name")

            # Basic name derivation if needed...
            if not project_name:
                # ... logic to guess name from URL or dir ...
                shared["project_name"] = project_name # Store back if derived

            # Get filtering options
            include_patterns = shared["include_patterns"]
            exclude_patterns = shared["exclude_patterns"]
            max_file_size = shared["max_file_size"]

            # Return everything needed for the next step
            return {
                "repo_url": repo_url,
                "local_dir": local_dir,
                "token": shared.get("github_token"),
                "include_patterns": include_patterns,
                "exclude_patterns": exclude_patterns,
                "max_file_size": max_file_size,
                # ... other details ...
            }
    ```
    *This code just gathers the settings needed to perform the fetch.*

2.  **`exec` (Execute):** Does the actual work of fetching. It checks if a `repo_url` was provided. If yes, it calls the `crawl_github_files` utility function (from `utils/crawl_github_files.py`). If a `local_dir` was provided instead, it calls `crawl_local_files` (from `utils/crawl_local_files.py`). These utility functions handle the details of interacting with GitHub or reading local files based on the patterns and size limits. Finally, it converts the result into the standard list format `[(path, content), ...]`.

    ```python
    # --- Simplified from nodes.py ---
    class FetchRepo(Node):
        # ... prep method ...

        def exec(self, prep_res):
            # Check if we are fetching from GitHub or local directory
            if prep_res["repo_url"]:
                print(f"Crawling repository: {prep_res['repo_url']}...")
                # Call the GitHub utility function
                result = crawl_github_files(
                    repo_url=prep_res["repo_url"],
                    token=prep_res["token"],
                    include_patterns=prep_res["include_patterns"],
                    exclude_patterns=prep_res["exclude_patterns"],
                    max_file_size=prep_res["max_file_size"]
                    # ... other args ...
                )
            else:
                print(f"Crawling directory: {prep_res['local_dir']}...")
                # Call the local directory utility function
                result = crawl_local_files(
                    directory=prep_res["local_dir"],
                    include_patterns=prep_res["include_patterns"],
                    exclude_patterns=prep_res["exclude_patterns"],
                    max_file_size=prep_res["max_file_size"]
                    # ... other args ...
                )

            # Convert the result (usually a dict) to a list of tuples
            files_list = list(result.get("files", {}).items())
            print(f"Fetched {len(files_list)} files.")
            return files_list # Return the list [(path, content), ...]
    ```
    *This code decides *which* crawler utility to call and then formats the result.*

3.  **`post` (Post-process):** Stores the result. It takes the list of files returned by `exec` and saves it into the `shared` dictionary under the key `"files"`.

    ```python
    # --- Simplified from nodes.py ---
    class FetchRepo(Node):
        # ... prep and exec methods ...

        def post(self, shared, prep_res, exec_res):
            # exec_res is the list of (path, content) tuples from exec
            shared["files"] = exec_res # Store the result in shared memory
    ```
    *This code makes the fetched file data available for the next nodes in the workflow.*

## Conclusion

The `FetchRepo` node is the essential starting point for our tutorial generation journey. Like a diligent librarian, it takes our request (repository URL or local path, along with filtering rules) and gathers the necessary source code files. It handles fetching from GitHub or reading from a local disk, applying include/exclude patterns and size limits to ensure we only get the code relevant for analysis.

By preparing the `shared["files"]` data, `FetchRepo` sets the stage for the subsequent nodes in the workflow, which will analyze this code to understand its structure and concepts.

**Next Up:** Now that we have the code, what's the next step? We need to identify the main ideas or building blocks within that code. Let's move on to [Chapter 4: Abstraction Identification (IdentifyAbstractions Node)](04_abstraction_identification__identifyabstractions_node_.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)