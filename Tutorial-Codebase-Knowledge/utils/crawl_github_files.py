import requests
import base64
import os
import tempfile
import git
import time
import fnmatch
from typing import Union, Set, List, Dict, Tuple, Any, Optional
from urllib.parse import urlparse

def should_include_file(path, include_patterns, exclude_patterns):
    """Check if a file should be included based on patterns."""
    path = path.lower()
    
    # First check exclusions
    for pattern in exclude_patterns:
        if pattern.startswith("**/"):
            if pattern[3:] in path:
                return False
        elif pattern.startswith("*"):
            if pattern[1:] in path:
                return False
        elif pattern == path:
            return False
            
    # Then check inclusions
    for pattern in include_patterns:
        if pattern.startswith("**/"):
            if pattern[3:] in path:
                return True
        elif pattern.startswith("*"):
            if pattern[1:] in path:
                return True
        elif pattern == path:
            return True
            
    return False

def get_file_content(item, max_file_size):
    """Get file content either from content field or download_url."""
    if item.get('size', 0) > max_file_size:
        return None
        
    if 'content' in item:
        try:
            return base64.b64decode(item['content']).decode('utf-8')
        except:
            return None
            
    if 'download_url' in item:
        try:
            response = requests.get(item['download_url'])
            if response.status_code == 200:
                return response.text
        except:
            return None
            
    return None

def crawl_github_files(repo_url, token=None, include_patterns=None, exclude_patterns=None, 
                      max_file_size=100000, use_relative_paths=True):
    """
    Crawl files from a GitHub repository using an iterative approach.

    Args:
        repo_url: URL of the GitHub repository
        token: GitHub personal access token
        include_patterns: List of file patterns to include
        exclude_patterns: List of file patterns to exclude
        max_file_size: Maximum file size in bytes
        use_relative_paths: Whether to use relative paths in output

    Returns:
        Dictionary containing:
        - files: Dict mapping file paths to their content
        - stats: Dict with statistics about processed files
    """
    
    # Use default patterns if none provided
    include_patterns = set(include_patterns or {"*"})
    exclude_patterns = set(exclude_patterns or set())
    
    # Parse repository information from URL
    parsed = urlparse(repo_url)
    if not parsed.path:
        raise ValueError("Invalid GitHub repository URL")
    
    # Extract owner and repo from path
    path_parts = parsed.path.strip("/").split("/")
    if len(path_parts) < 2:
        raise ValueError("Invalid GitHub repository URL format")
    owner, repo = path_parts[0], path_parts[1]
    
    # Set up GitHub API request
    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents"
    headers = {
        "Accept": "application/vnd.github.v3+json"
    }
    if token:
        headers["Authorization"] = f"token {token}"
    
    # Initialize results
    files = {}
    stats = {
        "total": 0,
        "included": 0,
        "excluded": 0,
        "skipped": 0,
        "errors": 0
    }
    
    # Use a queue for iterative processing
    queue = [(api_url, "")]
    processed_paths = set()
    
    while queue:
        current_url, current_path = queue.pop(0)
        
        if current_url in processed_paths:
            continue
        processed_paths.add(current_url)
        
        try:
            response = requests.get(current_url, headers=headers)
            
            # Handle rate limiting
            if response.status_code == 403:
                reset_time = response.headers.get('X-RateLimit-Reset', 'unknown')
                remaining = response.headers.get('X-RateLimit-Remaining', '0')
                raise ValueError(f"Rate limit exceeded. Remaining: {remaining}, Reset time: {reset_time}")
            
            # Handle authentication errors
            if response.status_code == 401:
                raise ValueError("Invalid GitHub credentials. Please check your token.")
            
            # Handle other errors
            if response.status_code != 200:
                raise ValueError(f"GitHub API error: {response.status_code} - {response.text}")
            
            items = response.json()
            if not isinstance(items, list):
                items = [items]
            
            for item in items:
                stats["total"] += 1
                
                # Handle directories
                if item["type"] == "dir":
                    queue.append((item["url"], os.path.join(current_path, item["name"])))
                    continue
                
                # Process files
                file_path = os.path.join(current_path, item["name"])
                if use_relative_paths:
                    file_path = file_path.lstrip("/")
                
                # Check if file should be included
                if not should_include_file(file_path, include_patterns, exclude_patterns):
                    stats["excluded"] += 1
                    continue
                
                # Get file content
                content = get_file_content(item, max_file_size)
                if content is None:
                    stats["skipped"] += 1
                    continue
                
                files[file_path] = content
                stats["included"] += 1
        
        except Exception as e:
            stats["errors"] += 1
            print(f"Error processing {current_url}: {str(e)}")
            continue
    
    return {
        "files": files,
        "stats": stats
    }

def fetch_contents(url: str, token: Optional[str] = None) -> Dict:
    """Fetch contents from GitHub API with proper error handling."""
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"token {token}"

    try:
        response = requests.get(url, headers=headers)
        if response.status_code != 200:
            if response.status_code == 401:
                raise ValueError("Bad credentials. Please check your GitHub token.")
            elif response.status_code == 403:
                raise ValueError("Rate limit exceeded. Please try again later or use a different token.")
            else:
                raise ValueError(f"GitHub API error: {response.status_code} - {response.text}")
        return response.json()
    except requests.exceptions.RequestException as e:
        raise ValueError(f"Failed to fetch from GitHub: {str(e)}")

# Example usage
if __name__ == "__main__":
    # Get token from environment variable (recommended for private repos)
    github_token = os.environ.get("GITHUB_TOKEN")
    if not github_token:
        print("Warning: No GitHub token found in environment variable 'GITHUB_TOKEN'.\n"
              "Private repositories will not be accessible without a token.\n"
              "To access private repos, set the environment variable or pass the token explicitly.")
    
    repo_url = "https://github.com/pydantic/pydantic/tree/6c38dc93f40a47f4d1350adca9ec0d72502e223f/pydantic"
    
    # Using the default patterns for better coverage
    include_patterns = {
        "*.py", "*.js", "*.jsx", "*.ts", "*.tsx", "*.go", "*.java", "*.pyi", "*.pyx", 
        "*.c", "*.cc", "*.cpp", "*.h", "*.md", "*.rst", "Dockerfile", 
        "Makefile", "*.yaml", "*.yml"
    }
    
    exclude_patterns = {
        "*test*", "tests/*", "docs/*", "examples/*", "v1/*", 
        "dist/*", "build/*", "experimental/*", "deprecated/*", 
        "legacy/*", ".git/*", ".github/*", ".next/*", ".vscode/*", 
        "obj/*", "bin/*", "node_modules/*", "*.log"
    }
    
    result = crawl_github_files(
        repo_url, 
        token=github_token,
        max_file_size=1 * 1024 * 1024,  # 1 MB in bytes
        use_relative_paths=True,
        include_patterns=include_patterns,
        exclude_patterns=exclude_patterns
    )
    
    files = result["files"]
    stats = result["stats"]
    
    print(f"\nDownloaded {stats['total']} files.")
    print(f"Included {stats['included']} files.")
    print(f"Excluded {stats['excluded']} files.")
    print(f"Skipped {stats['skipped']} files due to size limits or patterns.")
    
    # Display all file paths in the dictionary
    print("\nFiles in dictionary:")
    for file_path in sorted(files.keys()):
        print(f"  {file_path}")
    
    # Example: accessing content of a specific file
    if files:
        sample_file = next(iter(files))
        print(f"\nSample file: {sample_file}")
        print(f"Content preview: {files[sample_file][:200]}...") 