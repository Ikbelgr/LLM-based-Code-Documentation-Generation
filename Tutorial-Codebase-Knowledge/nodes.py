import os
import yaml
from pocketflow import Node, BatchNode
from utils.crawl_github_files import crawl_github_files
from utils.call_llm import call_llm 
from utils.crawl_local_files import crawl_local_files
from utils.chapter_utils import (
    generate_project_stats,
    create_chapter_filename,
    validate_chapter_content
)

# Helper to get content for specific file indices
def get_content_for_indices(files_data, indices):
    content_map = {}
    for i in indices:
        if 0 <= i < len(files_data):
            path, content = files_data[i]
            content_map[f"{i} # {path}"] = content # Use index + path as key for context
    return content_map

class FetchRepo(Node):
    def prep(self, shared):
        repo_url = shared.get("repo_url")
        local_dir = shared.get("local_dir")
        project_name = shared.get("project_name")
        
        if not project_name:
            # Basic name derivation from URL or directory
            if repo_url:
                project_name = repo_url.split('/')[-1].replace('.git', '')
            else:
                project_name = os.path.basename(os.path.abspath(local_dir))
            shared["project_name"] = project_name

        # Get file patterns directly from shared
        include_patterns = shared["include_patterns"]
        exclude_patterns = shared["exclude_patterns"]
        max_file_size = shared["max_file_size"]

        return {
            "repo_url": repo_url,
            "local_dir": local_dir,
            "token": shared.get("github_token"),
            "include_patterns": include_patterns,
            "exclude_patterns": exclude_patterns,
            "max_file_size": max_file_size,
            "use_relative_paths": True
        }

    def exec(self, prep_res):
        if prep_res["repo_url"]:
            print(f"Crawling repository: {prep_res['repo_url']}...")
            result = crawl_github_files(
                repo_url=prep_res["repo_url"],
                token=prep_res["token"],
                include_patterns=prep_res["include_patterns"],
                exclude_patterns=prep_res["exclude_patterns"],
                max_file_size=prep_res["max_file_size"],
                use_relative_paths=prep_res["use_relative_paths"]
            )
        else:
            print(f"Crawling directory: {prep_res['local_dir']}...")
            result = crawl_local_files(
                directory=prep_res["local_dir"],
                include_patterns=prep_res["include_patterns"],
                exclude_patterns=prep_res["exclude_patterns"],
                max_file_size=prep_res["max_file_size"],
                use_relative_paths=prep_res["use_relative_paths"]
            )
            
        # Convert dict to list of tuples: [(path, content), ...]
        files_list = list(result.get("files", {}).items())
        print(f"Fetched {len(files_list)} files.")
        return files_list

    def post(self, shared, prep_res, exec_res):
        shared["files"] = exec_res # List of (path, content) tuples

class IdentifyAbstractions(Node):
    def prep(self, shared):
        files_data = shared["files"]
        file_count = len(files_data)
        project_name = shared["project_name"]

        # Create context with file paths and first few lines of each file
        context = f"Project: {project_name}\n\nFiles in codebase:\n"
        for i, (path, content) in enumerate(files_data):  # Unpack tuple directly
            # Only include first 100 lines of each file to reduce size
            if len(content.split('\n')) > 100:
                content = '\n'.join(content.split('\n')[:100]) + "\n... (truncated)"
            context += f"\n--- File Index {i}: {path} ---\n{content}\n"

        return context, file_count

    def exec(self, prep_res):
        context, file_count = prep_res
        print("Identifying abstractions using LLM...")
        
        # Split context into smaller chunks if needed
        max_chunk_size = 10000  # Adjust this based on API limits
        chunks = []
        current_chunk = ""
        
        for line in context.split('\n'):
            if len(current_chunk) + len(line) + 1 > max_chunk_size:
                chunks.append(current_chunk)
                current_chunk = line
            else:
                current_chunk += '\n' + line if current_chunk else line
        
        if current_chunk:
            chunks.append(current_chunk)

        # Process each chunk and combine results
        all_abstractions = []
        for i, chunk in enumerate(chunks):
            print(f"Processing chunk {i+1}/{len(chunks)}...")
            prompt = f"""
Based on the following code snippets from the project, identify the key abstractions (concepts, patterns, or components) that are most important for understanding the codebase.

Context (Code Snippets):
{chunk}

Please provide a list of abstractions in YAML format. For each abstraction:
1. `name`: A concise name for the abstraction
2. `description`: A beginner-friendly explanation (100 words or less) of what this abstraction is and how it works
3. `file_indices`: List of file indices (numbers) that contain code related to this abstraction

Format the output as YAML:

```yaml
- name: Query Processing
  description: |
    Explains what the abstraction does.
    It's like a central dispatcher routing requests.
  file_indices:
    - 0 # path/to/file1.py
    - 3 # path/to/related.py
- name: Query Optimization
  description: |
    Another core concept, similar to a blueprint for objects.
  file_indices:
    - 5 # path/to/another.js
# ... up to 10 abstractions
```"""
            response = call_llm(prompt)

            # --- Validation ---
            response = response.strip()
            if '```yaml' in response:
                try:
                    yaml_str = response.split('```yaml', 1)[1].split('```', 1)[0].strip()
                except IndexError:
                    raise ValueError("YAML code block not found or incomplete in LLM response.")
            else:
                # Fallback: try to use the whole response
                yaml_str = response
                # Optionally, add more validation here

            # Clean YAML string of Markdown code block markers before parsing
            cleaned_yaml_lines = []
            for line in yaml_str.splitlines():
                if not line.strip().startswith('```'):
                    cleaned_yaml_lines.append(line)
            yaml_str_cleaned = '\n'.join(cleaned_yaml_lines)
            chunk_abstractions = yaml.safe_load(yaml_str_cleaned)
            if not isinstance(chunk_abstractions, list):
                raise ValueError("LLM Output is not a list")

            # Validate and process each abstraction
            for item in chunk_abstractions:
                if not isinstance(item, dict) or not all(k in item for k in ["name", "description", "file_indices"]):
                    continue
                if not isinstance(item["description"], str):
                    continue
                if not isinstance(item["file_indices"], list):
                    continue

                # Validate indices
                validated_indices = []
                for idx_entry in item["file_indices"]:
                    try:
                        if isinstance(idx_entry, int):
                            idx = idx_entry
                        elif isinstance(idx_entry, str) and '#' in idx_entry:
                            idx = int(idx_entry.split('#')[0].strip())
                        else:
                            idx = int(str(idx_entry).strip())

                        if 0 <= idx < file_count:
                            validated_indices.append(idx)
                    except (ValueError, TypeError):
                        continue

                if validated_indices:  # Only add if we have valid indices
                    all_abstractions.append({
                        "name": item["name"],
                        "description": item["description"],
                        "files": sorted(list(set(validated_indices)))
                    })

        # Merge similar abstractions
        merged_abstractions = []
        for abstr in all_abstractions:
            # Check if we have a similar abstraction already
            found_similar = False
            for existing in merged_abstractions:
                if (abstr["name"].lower() == existing["name"].lower() or
                    any(word in existing["name"].lower() for word in abstr["name"].lower().split())):
                    # Merge the file lists
                    existing["files"] = sorted(list(set(existing["files"] + abstr["files"])))
                    found_similar = True
                    break
            
            if not found_similar:
                merged_abstractions.append(abstr)

        print(f"Identified {len(merged_abstractions)} unique abstractions.")
        return merged_abstractions

    def post(self, shared, prep_res, exec_res):
        shared["abstractions"] = exec_res # List of {"name": str, "description": str, "files": [int]}

class AnalyzeRelationships(Node):
    def prep(self, shared):
        abstractions = shared["abstractions"] # Now contains 'files' list of indices
        files_data = shared["files"]
        project_name = shared["project_name"]  # Get project name

        # Create context with abstraction names, indices, descriptions, and relevant file snippets
        context = "Identified Abstractions:\n"
        all_relevant_indices = set()
        abstraction_info_for_prompt = []
        for i, abstr in enumerate(abstractions):
            # Use 'files' which contains indices directly
            file_indices_str = ", ".join(map(str, abstr['files']))
            info_line = f"- Index {i}: {abstr['name']} (Relevant file indices: [{file_indices_str}])\n  Description: {abstr['description']}"
            context += info_line + "\n"
            abstraction_info_for_prompt.append(f"{i} # {abstr['name']}")
            all_relevant_indices.update(abstr['files'])

        context += "\nRelevant File Snippets (Referenced by Index and Path):\n"
        # Get content for relevant files using helper
        relevant_files_content_map = get_content_for_indices(
            files_data,
            sorted(list(all_relevant_indices))
        )
        # Format file content for context
        file_context_str = "\n\n".join(
            f"--- File: {idx_path} ---\n{content}"
            for idx_path, content in relevant_files_content_map.items()
        )
        context += file_context_str

        return context, "\n".join(abstraction_info_for_prompt), project_name  # Return project name

    def exec(self, prep_res):
        context, abstraction_listing, project_name = prep_res  # Unpack project name
        print("Analyzing relationships using LLM...")
        prompt = f"""
Based on the following abstractions and relevant code snippets from the project `{project_name}`:

List of Abstraction Indices and Names:
{abstraction_listing}

Context (Abstractions, Descriptions, Code):
{context}

Please provide ONLY a YAML response with:
1. A high-level `summary` of the project's main purpose and functionality in a few beginner-friendly sentences. Use markdown formatting with **bold** and *italic* text to highlight important concepts.
2. A list (`relationships`) describing the key interactions between these abstractions. For each relationship, specify:
    - `from_abstraction`: Index of the source abstraction (e.g., `0 # AbstractionName1`)
    - `to_abstraction`: Index of the target abstraction (e.g., `1 # AbstractionName2`)
    - `label`: A brief label for the interaction **in just a few words** (e.g., "Manages", "Inherits", "Uses").
    Ideally the relationship should be backed by one abstraction calling or passing parameters to another.
    Simplify the relationship and exclude those non-important ones.

IMPORTANT: Make sure EVERY abstraction is involved in at least ONE relationship (either as source or target). Each abstraction index must appear at least once across all relationships.

CRITICAL: Respond with ONLY the YAML content below. Do not include any explanatory text, markdown code blocks, or other formatting. Start your response directly with the YAML:

summary: |
  A brief, simple explanation of the project.
  Can span multiple lines with **bold** and *italic* for emphasis.
relationships:
  - from_abstraction: 0 # AbstractionName1
    to_abstraction: 1 # AbstractionName2
    label: "Manages"
  - from_abstraction: 2 # AbstractionName3
    to_abstraction: 0 # AbstractionName1
    label: "Provides config"
"""
        response = call_llm(prompt)

        # --- More Robust YAML Extraction and Validation ---
        response = response.strip()
        
        # Remove any markdown code block markers if present
        if response.startswith('```yaml') or response.startswith('```yml'):
            lines = response.split('\n')
            # Find the first line that doesn't start with ```
            start_idx = 0
            for i, line in enumerate(lines):
                if not line.strip().startswith('```'):
                    start_idx = i
                    break
            # Find the last line that doesn't start with ```
            end_idx = len(lines)
            for i in range(len(lines) - 1, -1, -1):
                if not lines[i].strip().startswith('```'):
                    end_idx = i + 1
                    break
            response = '\n'.join(lines[start_idx:end_idx])
        
        # Remove any remaining markdown artifacts
        lines = response.split('\n')
        cleaned_lines = []
        in_yaml = False
        
        for line in lines:
            stripped = line.strip()
            # Skip empty lines at the beginning
            if not in_yaml and not stripped:
                continue
            # Skip markdown headers or other non-YAML content
            if stripped.startswith('#') and not in_yaml:
                continue
            # Skip lines that look like explanatory text
            if not in_yaml and not any(yaml_indicator in stripped for yaml_indicator in [':', '-', 'summary:', 'relationships:']):
                continue
            
            # Once we find YAML-like content, we're in YAML mode
            if any(yaml_indicator in stripped for yaml_indicator in ['summary:', 'relationships:']):
                in_yaml = True
            
            if in_yaml:
                cleaned_lines.append(line)
        
        yaml_str_cleaned = '\n'.join(cleaned_lines).strip()
        
        # Debug: print the cleaned YAML string
        print("Cleaned YAML string:")
        print(yaml_str_cleaned)
        print("=" * 50)

        # Additional fallback: if YAML parsing still fails, try to construct a minimal valid response
        try:
            relationships_data = yaml.safe_load(yaml_str_cleaned)
        except yaml.YAMLError as e:
            print(f"YAML parsing error: {e}")
            print(f"Attempting to construct fallback response...")
            
            # Create a fallback response with minimal relationships
            num_abstractions = len(abstraction_listing.split('\n'))
            fallback_relationships = []
            
            # Create simple sequential relationships
            for i in range(num_abstractions - 1):
                fallback_relationships.append({
                    "from_abstraction": f"{i} # Abstraction{i}",
                    "to_abstraction": f"{i+1} # Abstraction{i+1}",
                    "label": "Uses"
                })
            
            # Ensure the last abstraction is connected back to the first
            if num_abstractions > 1:
                fallback_relationships.append({
                    "from_abstraction": f"{num_abstractions-1} # Abstraction{num_abstractions-1}",
                    "to_abstraction": f"0 # Abstraction0",
                    "label": "Connects to"
                })
            
            relationships_data = {
                "summary": f"This is a {project_name} project with interconnected components that work together to provide functionality.",
                "relationships": fallback_relationships
            }
            print("Using fallback relationships structure")

        if not isinstance(relationships_data, dict):
            raise ValueError(f"LLM output is not a dict, got: {type(relationships_data)}")
        
        if not all(k in relationships_data for k in ["summary", "relationships"]):
            raise ValueError(f"LLM output missing required keys ('summary', 'relationships'). Got keys: {list(relationships_data.keys())}")
        
        if not isinstance(relationships_data["summary"], str):
             raise ValueError(f"summary is not a string, got: {type(relationships_data['summary'])}")
        
        if not isinstance(relationships_data["relationships"], list):
             raise ValueError(f"relationships is not a list, got: {type(relationships_data['relationships'])}")

        # Validate relationships structure
        validated_relationships = []
        num_abstractions = len(abstraction_listing.split('\n'))
        for rel in relationships_data["relationships"]:
             # Check for required keys
             if not isinstance(rel, dict):
                 print(f"Skipping non-dict relationship: {rel}")
                 continue
             
             if not all(k in rel for k in ["from_abstraction", "to_abstraction", "label"]):
                 print(f"Skipping relationship missing keys: {rel}")
                 continue
             
             # Validate 'label' is a string
             if not isinstance(rel["label"], str):
                 print(f"Skipping relationship with non-string label: {rel}")
                 continue

             # Validate indices
             try:
                 from_str = str(rel["from_abstraction"]).strip()
                 to_str = str(rel["to_abstraction"]).strip()
                 
                 # Extract index from string like "0 # AbstractionName"
                 if '#' in from_str:
                     from_idx = int(from_str.split('#')[0].strip())
                 else:
                     from_idx = int(from_str)
                 
                 if '#' in to_str:
                     to_idx = int(to_str.split('#')[0].strip())
                 else:
                     to_idx = int(to_str)
                 
                 if not (0 <= from_idx < num_abstractions and 0 <= to_idx < num_abstractions):
                     print(f"Skipping relationship with invalid indices: from={from_idx}, to={to_idx}. Max index is {num_abstractions-1}.")
                     continue
                 
                 validated_relationships.append({
                     "from": from_idx,
                     "to": to_idx,
                     "label": rel["label"] 
                 })
             except (ValueError, TypeError) as e:
                 print(f"Skipping relationship due to index parsing error: {rel}, error: {e}")
                 continue

        if not validated_relationships:
            # Create minimal fallback relationships if none are valid
            print("No valid relationships found, creating minimal fallback...")
            for i in range(min(num_abstractions - 1, 3)):  # Limit to 3 relationships max
                validated_relationships.append({
                    "from": i,
                    "to": (i + 1) % num_abstractions,
                    "label": "Relates to"
                })

        print("Generated project summary and relationship details.")
        return {
            "summary": relationships_data["summary"],
            "details": validated_relationships # Store validated, index-based relationships
        }

    def post(self, shared, prep_res, exec_res):
        # Structure is now {"summary": str, "details": [{"from": int, "to": int, "label": str}]}
        shared["relationships"] = exec_res

class OrderChapters(Node):
    def prep(self, shared):
        abstractions = shared["abstractions"]
        relationships = shared["relationships"]
        project_name = shared["project_name"]  # Get project name

        # Prepare context for the LLM
        abstraction_info_for_prompt = []
        for i, a in enumerate(abstractions):
            abstraction_info_for_prompt.append(f"- {i} # {a['name']}")
        abstraction_listing = "\n".join(abstraction_info_for_prompt)

        context = f"Project Summary:\n{relationships['summary']}\n\n"
        context += "Relationships (Indices refer to abstractions above):\n"
        for rel in relationships['details']:
             from_name = abstractions[rel['from']]['name']
             to_name = abstractions[rel['to']]['name']
             # Use 'label' instead of 'desc'
             context += f"- From {rel['from']} ({from_name}) to {rel['to']} ({to_name}): {rel['label']}\n"

        return abstraction_listing, context, len(abstractions), project_name
    
    def exec(self, prep_res):
        abstraction_listing, context, num_abstractions, project_name = prep_res
        print("Determining chapter order using LLM...")
        prompt = f"""
    Given the following project abstractions and their relationships for the project ```` {project_name} ````:

    Abstractions (Index # Name):
    {abstraction_listing}

    Context about relationships and project summary:
    {context}

    If you are going to make a tutorial for ```` {project_name} ````, what is the best order to explain these abstractions, from first to last?
    Ideally, first explain those that are the most important or foundational, perhaps user-facing concepts or entry points. Then move to more detailed, lower-level implementation details or supporting concepts.

    Output ONLY the ordered list of abstraction indices as a YAML list. Include the name in a comment for clarity. Use the format `idx # AbstractionName`.

    IMPORTANT: Respond with ONLY the YAML list below. Do not include any explanatory text before or after:

    - 2 # FoundationalConcept
    - 0 # CoreClassA
    - 1 # CoreClassB (uses CoreClassA)
    """
        response = call_llm(prompt)

        # --- Enhanced YAML Extraction and Validation ---
        response = response.strip()
        
        # Remove markdown code blocks if present
        if '```yaml' in response:
            try:
                yaml_str = response.split('```yaml', 1)[1].split('```', 1)[0].strip()
            except IndexError:
                yaml_str = response
        elif '```' in response:
            # Handle generic code blocks
            try:
                yaml_str = response.split('```', 1)[1].split('```', 1)[0].strip()
            except IndexError:
                yaml_str = response
        else:
            yaml_str = response

        # Clean the YAML string by extracting only YAML list items
        yaml_lines = []
        lines = yaml_str.split('\n')
        
        for line in lines:
            stripped_line = line.strip()
            # Only include lines that start with '-' (YAML list items) or are empty
            if stripped_line.startswith('-') or not stripped_line:
                yaml_lines.append(line)
            else:
                # Stop at the first non-YAML line (explanatory text)
                print(f"Stopping YAML parsing at line: '{stripped_line}'")
                break
        
        yaml_str_cleaned = '\n'.join(yaml_lines).strip()
        
        # Debug output
        print("Cleaned YAML string:")
        print(yaml_str_cleaned)
        print("=" * 50)
        
        try:
            ordered_indices_raw = yaml.safe_load(yaml_str_cleaned)
        except yaml.YAMLError as e:
            print(f"YAML parsing failed: {e}")
            # Fallback: create a simple sequential order
            print("Creating fallback sequential order...")
            ordered_indices_raw = list(range(num_abstractions))

        if not isinstance(ordered_indices_raw, list):
            print(f"LLM output is not a list, got: {type(ordered_indices_raw)}")
            # Fallback: create a simple sequential order
            ordered_indices_raw = list(range(num_abstractions))

        ordered_indices = []
        seen_indices = set()
        
        for entry in ordered_indices_raw:
            try:
                if isinstance(entry, int):
                    idx = entry
                elif isinstance(entry, str) and '#' in entry:
                    idx = int(entry.split('#')[0].strip())
                else:
                    idx = int(str(entry).strip())

                if not (0 <= idx < num_abstractions):
                    print(f"Invalid index {idx} in ordered list. Max index is {num_abstractions-1}.")
                    continue
                    
                if idx in seen_indices:
                    print(f"Duplicate index {idx} found in ordered list.")
                    continue
                    
                ordered_indices.append(idx)
                seen_indices.add(idx)

            except (ValueError, TypeError) as e:
                print(f"Could not parse index from ordered list entry: {entry}, error: {e}")
                continue

        # Add any missing indices to ensure all abstractions are included
        missing_indices = set(range(num_abstractions)) - seen_indices
        if missing_indices:
            print(f"Adding missing indices: {sorted(missing_indices)}")
            ordered_indices.extend(sorted(missing_indices))

        # Final validation
        if len(ordered_indices) != num_abstractions:
            print(f"Warning: Ordered list length ({len(ordered_indices)}) does not match number of abstractions ({num_abstractions}).")
            # Create a complete fallback order
            ordered_indices = list(range(num_abstractions))

        print(f"Determined chapter order (indices): {ordered_indices}")
        return ordered_indices

    def post(self, shared, prep_res, exec_res):
        # exec_res is already the list of ordered indices
        shared["chapter_order"] = exec_res # List of indices

class WriteChapters(BatchNode):
    def prep(self, shared):
        chapter_order = shared["chapter_order"] # List of indices
        abstractions = shared["abstractions"]   # List of dicts, now using 'files' with indices
        files_data = shared["files"]
        # Get already written chapters to provide context
        # We store them temporarily during the batch run, not in shared memory yet
        # The 'previous_chapters_summary' will be built progressively in the exec context
        self.chapters_written_so_far = [] # Use instance variable for temporary storage across exec calls

        # Generate project statistics for the first chapter
        project_stats = generate_project_stats(files_data)

        # Create a complete list of all chapters
        all_chapters = []
        chapter_filenames = {} # Store chapter filename mapping for linking
        for i, abstraction_index in enumerate(chapter_order):
            if 0 <= abstraction_index < len(abstractions):
                chapter_num = i + 1
                chapter_name = abstractions[abstraction_index]["name"]
                # Create safe filename using utility function
                filename = create_chapter_filename(chapter_num, chapter_name)
                # Format with link
                all_chapters.append(f"{chapter_num}. [{chapter_name}]({filename})")
                # Store mapping of chapter index to filename for linking
                chapter_filenames[abstraction_index] = {"num": chapter_num, "name": chapter_name, "filename": filename}
        
        # Create a formatted string with all chapters
        full_chapter_listing = "\n".join(all_chapters)

        items_to_process = []
        for i, abstraction_index in enumerate(chapter_order):
            if 0 <= abstraction_index < len(abstractions):
                abstraction_details = abstractions[abstraction_index]
                # Use 'files' (list of indices) directly
                related_file_indices = abstraction_details.get("files", [])
                # Get content using helper, passing indices
                related_files_content_map = get_content_for_indices(files_data, related_file_indices)
                
                # Get previous chapter info for transitions
                prev_chapter = None
                if i > 0:
                    prev_idx = chapter_order[i-1]
                    prev_chapter = chapter_filenames[prev_idx]
                
                # Get next chapter info for transitions
                next_chapter = None
                if i < len(chapter_order) - 1:
                    next_idx = chapter_order[i+1]
                    next_chapter = chapter_filenames[next_idx]

                items_to_process.append({
                    "chapter_num": i + 1,
                    "abstraction_index": abstraction_index,
                    "abstraction_details": abstraction_details,
                    "related_files_content_map": related_files_content_map,
                    "project_name": shared["project_name"],  # Add project name
                    "full_chapter_listing": full_chapter_listing,  # Add the full chapter listing
                    "chapter_filenames": chapter_filenames,  # Add chapter filenames mapping
                    "prev_chapter": prev_chapter,  # Add previous chapter info
                    "next_chapter": next_chapter,  # Add next chapter info
                    "project_stats": project_stats,  # Add project statistics
                    "is_first_chapter": (i == 0),  # Flag for first chapter
                    # previous_chapters_summary will be added dynamically in exec
                })
            else:
                print(f"Warning: Invalid abstraction index {abstraction_index} in chapter_order. Skipping.")

        print(f"Preparing to write {len(items_to_process)} chapters...")
        return items_to_process # Iterable for BatchNode

    def exec(self, item):
        # This runs for each item prepared above
        abstraction_name = item["abstraction_details"]["name"]
        chapter_num = item["chapter_num"]
        project_name = item.get("project_name")  # Get from item
        print(f"Writing chapter {chapter_num} for: {abstraction_name} using LLM...")

        # Prepare file context string from the map
        file_context_str = "\n\n".join(
            f"--- File: {idx_path.split('# ')[1] if '# ' in idx_path else idx_path} ---\n{content}"
            for idx_path, content in item["related_files_content_map"].items()
        )

        # Get summary of chapters written *before* this one
        # Use the temporary instance variable
        previous_chapters_summary = "\n---\n".join(self.chapters_written_so_far)

        # Fix for f-string backslash error: build the overview section separately
        overview_section = ""
        if item["is_first_chapter"]:
            stats = item["project_stats"]
            print("First chapter detected. Project stats:", stats)
            languages_str = ", ".join([f"{lang} ({count} files)" for lang, count in stats["languages"].items()])
            file_types_str = ", ".join([f".{ext} ({count})" for ext, count in stats["file_types"].items()])
            # Per-file stats table
            per_file_table = "| File | Type | Lines | Classes | Functions | Methods |\n|------|------|-------|---------|-----------|---------|\n"
            for f in stats["per_file_stats"]:
                per_file_table += f"| {f['file']} | {f['type']} | {f['lines']} | {f['classes']} | {f['functions']} | {f['methods']} |\n"
            overview_section = f"""
## Project Overview

This tutorial covers `{project_name}`, a project consisting of {stats["total_files"]} files with approximately {stats["total_lines"]} lines of code.

### Languages and Technologies
The project uses the following programming languages: {languages_str}.

### Codebase Statistics
| Metric | Value |
|--------|-------|
| Total Files | {stats["total_files"]} |
| Total Lines | {stats["total_lines"]} |
| Languages | {languages_str} |
| File Types | {file_types_str} |
| Classes | {stats["code_metrics"]["classes"]} |
| Functions | {stats["code_metrics"]["functions"]} |
| Methods | {stats["code_metrics"]["methods"]} |

### Per-file Statistics
{per_file_table}
This overview provides context for understanding the scope and organization of the `{project_name}` project. As we proceed through the tutorial, we'll explore each key abstraction to build a comprehensive understanding of how the project works.
"""
        else:
            print("Not the first chapter. Skipping project overview.")

        prompt = f"""
Write a very professional yet beginner-friendly tutorial chapter (in Markdown format) for the project `{project_name}` about the concept: "{abstraction_name}". This is Chapter {chapter_num}.

Concept Details:
- Description:
{item["abstraction_details"]["description"]}

Complete Tutorial Structure:
{item["full_chapter_listing"]}

Context from previous chapters (summary):
{previous_chapters_summary if previous_chapters_summary else "This is the first chapter."}

Relevant Code Snippets:
{file_context_str if file_context_str else "No specific code snippets provided for this abstraction."}

Instructions for the chapter:
- Start with a clear heading (e.g., `# Chapter {chapter_num}: {abstraction_name}`).

{overview_section}

- If this is not the first chapter, begin with a brief transition from the previous chapter, referencing it with a proper Markdown link.

- Begin with a high-level motivation explaining what problem this abstraction solves. Start with a central use case as a concrete example. The whole chapter should guide the reader to understand how to solve this use case. Make it very minimal and friendly to beginners but remain very professional and concise.

- If the abstraction is complex, break it down into key concepts. Explain each concept one-by-one in a very beginner-friendly way yet remain professional and concise.

- Explain how to use this abstraction to solve the use case. Give example inputs and outputs for code snippets (if the output isn't values, describe at a high level what will happen). 

- Each code block should be BELOW 20 lines! If longer code blocks are needed, break them down into smaller pieces and walk through them one-by-one. Aggresively simplify the code to make it minimal. Use comments to skip non-important implementation details. Each code block should have a beginner friendly explanation right after it.

- Describe the internal implementation to help understand what's under the hood. First provide a non-code or code-light walkthrough on what happens step-by-step when the abstraction is called. It's recommended to use a simple sequenceDiagram with a dummy example - keep it minimal with at most 5 participants to ensure clarity. If participant name has space, use: 
`participant QP as Query Processing`

- Then dive deeper into code for the internal implementation with references to files. Provide example code blocks, but make them similarly simple and beginner-friendly.

- IMPORTANT: When you need to refer to other core abstractions covered in other chapters, ALWAYS use proper Markdown links like this: [Chapter Title](filename.md). Use the Complete Tutorial Structure above to find the correct filename. Example: "we will talk about [Query Processing](03_query_processing.md) in Chapter 3".

- Use mermaid diagrams to illustrate complex concepts (```mermaid``` format).

- Heavily use analogies and examples throughout to help beginners understand.

- End the chapter with a brief conclusion that summarizes what was learned and provides a transition to the next chapter. If there is a next chapter, use a proper Markdown link: [Next Chapter Title](next_chapter_filename).

- Ensure the tone is welcoming and easy for a newcomer to understand but remain professional and concise.

- Output *only* the Markdown content for this chapter.

Now, directly provide a super beginner-friendly Markdown output (DON'T need ```markdown``` tags):
"""
        chapter_content = call_llm(prompt)
        
        # Validate and fix content if needed using utility function
        chapter_content = validate_chapter_content(chapter_content, chapter_num, abstraction_name)

        # Add the generated content to our temporary list for the next iteration's context
        self.chapters_written_so_far.append(chapter_content)

        return chapter_content # Return the Markdown string

    def post(self, shared, prep_res, exec_res_list):
        # exec_res_list contains the generated Markdown for each chapter, in order
        shared["chapters"] = exec_res_list
        # Clean up the temporary instance variable
        del self.chapters_written_so_far
        print(f"Finished writing {len(exec_res_list)} chapters.")

class CombineTutorial(Node):
    def prep(self, shared):
        project_name = shared["project_name"]
        output_base_dir = shared.get("output_dir", "output") # Default output dir
        
        # Sanitize project name to create a valid directory name
        safe_name = "".join(c if c.isalnum() else '_' for c in project_name).lower()
        output_path = os.path.join(output_base_dir, safe_name)
        
        repo_url = shared["repo_url"]  # Get the repository URL

        # Use 'label' from relationships_data['details']
        relationships_data = shared["relationships"] # {"summary": str, "details": [{"from": int, "to": int, "label": str}]}
        chapter_order = shared["chapter_order"] # indices
        abstractions = shared["abstractions"]   # list of dicts
        chapters_content = shared["chapters"]   # list of strings

        # --- Generate Mermaid Diagram ---
        mermaid_lines = ["flowchart TD"]
        # Add nodes for each abstraction
        for i, abstr in enumerate(abstractions):
            # Sanitize name for Mermaid ID and label
            node_id = f"A{i}"
            sanitized_name = abstr['name'].replace('"', '')
            node_label = sanitized_name # Using sanitized name only, no index
            mermaid_lines.append(f'    {node_id}["{node_label}"]')
        # Add edges for relationships using 'label'
        for rel in relationships_data['details']:
            from_node_id = f"A{rel['from']}"
            to_node_id = f"A{rel['to']}"
            # Sanitize 'label' for edge label
            edge_label = rel['label'].replace('"', '').replace('\n', ' ') # Basic sanitization
            # Limit edge label length for readability (optional, but good for diagrams)
            max_label_len = 30 # Make it shorter for labels
            if len(edge_label) > max_label_len:
                edge_label = edge_label[:max_label_len-3] + "..."
            mermaid_lines.append(f'    {from_node_id} -- "{edge_label}" --> {to_node_id}')

        mermaid_diagram = "\n".join(mermaid_lines)
        # --- End Mermaid ---

        # --- Project Overview Table (MANDATORY in index.md) ---
        # Use the same stats as in WriteChapters
        files_data = shared["files"]
        # Generate stats using the utility function
        project_stats = generate_project_stats(files_data)
        
        # Format the stats for display
        languages_str = ", ".join([f"{lang} ({count} files)" for lang, count in project_stats["languages"].items()])
        file_types_str = ", ".join([f".{ext} ({count})" for ext, count in project_stats["file_types"].items()])
        
        # Per-file stats table
        per_file_table = "| File | Type | Lines | Classes | Functions | Methods |\n|------|------|-------|---------|-----------|---------|\n"
        for f in project_stats["per_file_stats"]:
            per_file_table += f"| {f['file']} | {f['type']} | {f['lines']} | {f['classes']} | {f['functions']} | {f['methods']} |\n"
        project_overview_section = f"""
## Project Overview

This tutorial covers `{project_name}`, a project consisting of {project_stats["total_files"]} files with approximately {project_stats["total_lines"]} lines of code.

### Languages and Technologies
The project uses the following programming languages: {languages_str}.

### Codebase Statistics
| Metric | Value |
|--------|-------|
| Total Files | {project_stats["total_files"]} |
| Total Lines | {project_stats["total_lines"]} |
| Languages | {languages_str} |
| File Types | {file_types_str} |
| Classes | {project_stats["code_metrics"]["classes"]} |
| Functions | {project_stats["code_metrics"]["functions"]} |
| Methods | {project_stats["code_metrics"]["methods"]} |

### Per-file Statistics
{per_file_table}
This overview provides context for understanding the scope and organization of the `{project_name}` project. As we proceed through the tutorial, we'll explore each key abstraction to build a comprehensive understanding of how the project works.
"""

        # Prepare index.md content
        index_content = f"# Tutorial: {project_name}\n\n"
        # MANDATORY: Always include project overview at the top
        index_content += project_overview_section + "\n\n"
        index_content += f"{relationships_data['summary']}\n\n"
        index_content += f"**Source Repository:** [{repo_url}]({repo_url})\n\n"

        # Add Mermaid diagram for relationships
        index_content += "```mermaid\n"
        index_content += mermaid_diagram + "\n"
        index_content += "```\n\n"

        index_content += "## Chapters\n\n"

        chapter_files = []
        # Generate chapter links based on the determined order
        for i, abstraction_index in enumerate(chapter_order):
            # Ensure index is valid and we have content for it
            if 0 <= abstraction_index < len(abstractions) and i < len(chapters_content):
                abstraction_name = abstractions[abstraction_index]["name"]
                # Use the utility function to create the filename
                filename = create_chapter_filename(i+1, abstraction_name)
                index_content += f"{i+1}. [{abstraction_name}]({filename})\n"
                
                # Remove attribution from chapter content
                chapter_content = chapters_content[i]
                if not chapter_content.endswith("\n\n"):
                    chapter_content += "\n\n"
                # Do NOT add attribution anymore
                # chapter_content += "---\n\nGenerated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)"
                
                # Store filename and corresponding content
                chapter_files.append({"filename": filename, "content": chapter_content})
            else:
                 print(f"Warning: Mismatch between chapter order, abstractions, or content at index {i} (abstraction index {abstraction_index}). Skipping file generation for this entry.")

        # Do NOT add attribution to index content anymore
        # index_content += "\n\n---\n\nGenerated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)"

        return {
            "output_path": output_path,
            "index_content": index_content,
            "chapter_files": chapter_files # List of {"filename": str, "content": str}
        }

    def exec(self, prep_res):
        output_path = prep_res["output_path"]
        index_content = prep_res["index_content"]
        chapter_files = prep_res["chapter_files"]

        print(f"Combining tutorial into directory: {output_path}")
        # Rely on Node's built-in retry/fallback
        os.makedirs(output_path, exist_ok=True)

        # Write index.md
        index_filepath = os.path.join(output_path, "index.md")
        with open(index_filepath, "w", encoding="utf-8") as f:
            f.write(index_content)
        print(f"  - Wrote {index_filepath}")

        # Write chapter files
        for chapter_info in chapter_files:
            chapter_filepath = os.path.join(output_path, chapter_info["filename"])
            with open(chapter_filepath, "w", encoding="utf-8") as f:
                f.write(chapter_info["content"])
            print(f"  - Wrote {chapter_filepath}")

        return output_path # Return the final path


    def post(self, shared, prep_res, exec_res):
        shared["final_output_dir"] = exec_res # Store the output path
        print(f"\nTutorial generation complete! Files are in: {exec_res}")