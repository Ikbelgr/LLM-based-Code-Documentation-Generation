import os
from typing import Dict, List, Tuple, Any

# Only include these extensions as programming languages
PROGRAMMING_EXTENSIONS = {
    'py', 'js', 'jsx', 'ts', 'tsx', 'java', 'c', 'cpp', 'h', 'hpp', 'cs', 'go', 'rb', 'php',
    'rs', 'swift', 'kt', 'dart', 'ex', 'exs', 'r', 'scala', 'pl', 'sh', 'bash', 'm', 'jl'
}

def generate_project_stats(files_data: List[Tuple[str, str]]) -> Dict[str, Any]:
    """Generate statistics about the project codebase, including per-file stats, but only for programming language files."""
    # Count total files (only code files)
    total_files = 0
    
    # Detect programming languages and count files by extension
    languages: Dict[str, int] = {}
    file_types: Dict[str, int] = {}
    total_lines = 0
    code_metrics = {
        "classes": 0,
        "functions": 0,
        "methods": 0
    }
    
    per_file_stats = []
    
    for path, content in files_data:
        # Get file extension
        ext = path.split('.')[-1].lower() if '.' in path else 'unknown'
        if ext not in PROGRAMMING_EXTENSIONS:
            continue  # Skip non-programming files
        file_types[ext] = file_types.get(ext, 0) + 1
        
        # Map extensions to languages
        lang = get_language_from_extension(ext)
        if lang:
            languages[lang] = languages.get(lang, 0) + 1
        
        # Count lines
        lines = content.count('\n') + 1
        total_lines += lines
        total_files += 1
        
        # Per-file code metrics
        file_metrics = {"classes": 0, "functions": 0, "methods": 0}
        estimate_code_metrics(content, ext, file_metrics)
        
        # Add per-file stats
        per_file_stats.append({
            "file": path,
            "type": f".{ext}",
            "lines": lines,
            "classes": file_metrics["classes"],
            "functions": file_metrics["functions"],
            "methods": file_metrics["methods"]
        })
        
        # Add to global code metrics
        code_metrics["classes"] += file_metrics["classes"]
        code_metrics["functions"] += file_metrics["functions"]
        code_metrics["methods"] += file_metrics["methods"]
    
    return {
        "total_files": total_files,
        "total_lines": total_lines,
        "languages": languages,
        "file_types": file_types,
        "code_metrics": code_metrics,
        "per_file_stats": per_file_stats
    }

def get_language_from_extension(ext: str) -> str:
    """Map file extensions to programming languages."""
    mapping = {
        'py': 'Python',
        'js': 'JavaScript',
        'jsx': 'JavaScript (React)',
        'ts': 'TypeScript',
        'tsx': 'TypeScript (React)',
        'java': 'Java',
        'c': 'C',
        'cpp': 'C++',
        'h': 'C/C++ Header',
        'hpp': 'C++ Header',
        'cs': 'C#',
        'go': 'Go',
        'rb': 'Ruby',
        'php': 'PHP',
        'html': 'HTML',
        'css': 'CSS',
        'scss': 'SCSS',
        'less': 'LESS',
        'json': 'JSON',
        'xml': 'XML',
        'yaml': 'YAML',
        'yml': 'YAML',
        'sh': 'Shell',
        'bash': 'Shell',
        'rs': 'Rust',
        'swift': 'Swift',
        'kt': 'Kotlin',
        'dart': 'Dart',
        'ex': 'Elixir',
        'exs': 'Elixir',
        'r': 'R',
        'sql': 'SQL'
    }
    return mapping.get(ext, None)

def estimate_code_metrics(content: str, ext: str, metrics: Dict[str, int]) -> None:
    """Estimate number of classes, functions, and methods in code."""
    # Simple heuristic-based counting - can be improved for accuracy
    if ext in ['py', 'js', 'jsx', 'ts', 'tsx', 'java', 'c', 'cpp', 'cs', 'go', 'rb', 'php']:
        lines = content.split('\n')
        
        # Count class definitions
        class_patterns = [
            'class ', 'interface ', 'struct ', 'enum ',  # Common in many languages
            '@Component', '@Service', '@Controller'  # Java Spring annotations
        ]
        
        # Count function/method definitions
        function_patterns = [
            'def ', 'function ', 'func ', 'sub ',  # Python, JS, Go, Perl
            'public ', 'private ', 'protected ', 'static ',  # Java, C#, etc.
            'async ', 'lambda', '=>'  # JS, Python
        ]
        
        for line in lines:
            line = line.strip()
            
            # Check for class definitions
            if any(line.startswith(pattern) for pattern in class_patterns) or \
               any(pattern in line and 'class' in line for pattern in ['public', 'private', 'protected']):
                metrics['classes'] += 1
            
            # Check for function/method definitions
            if any(line.startswith(pattern) for pattern in function_patterns) or \
               any(f"{pattern} function" in line for pattern in ['async', 'static']) or \
               any(f"{pattern} def" in line for pattern in ['async', 'static']):
                # Heuristic to distinguish between standalone functions and methods
                if line.startswith(('def ', 'function ', 'func ')) and not '  ' in line[:10]:
                    metrics['functions'] += 1
                else:
                    metrics['methods'] += 1

def create_chapter_filename(chapter_num: int, chapter_name: str) -> str:
    """Create a safe filename for a chapter."""
    safe_name = "".join(c if c.isalnum() else '_' for c in chapter_name).lower()
    return f"{chapter_num:02d}_{safe_name}.md"

def validate_chapter_content(content: str, chapter_num: int, abstraction_name: str) -> str:
    """Validate and fix chapter content if needed."""
    actual_heading = f"# Chapter {chapter_num}: {abstraction_name}"
    if not content.strip().startswith(f"# Chapter {chapter_num}"):
        lines = content.strip().split('\n')
        if lines and lines[0].strip().startswith("#"):
            lines[0] = actual_heading
            content = "\n".join(lines)
        else:
            content = f"{actual_heading}\n\n{content}"
    return content 