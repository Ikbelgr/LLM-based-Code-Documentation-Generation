import streamlit as st
import os
import tempfile
from pathlib import Path
from flow import create_tutorial_flow
import yaml
import markdown
import base64
from github import Github
import re

# Set page configuration
st.set_page_config(
    page_title="Codebase Tutorial Generator & Viewer",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main .block-container { padding-top: 2rem; }
    .stMarkdown h1 { color: #1E88E5; border-bottom: 1px solid #E0E0E0; padding-bottom: 0.5rem; }
    .stMarkdown h2 { color: #0D47A1; margin-top: 1.5rem; }
    .stMarkdown h3 { color: #1565C0; }
    .stMarkdown code { background-color: #F5F5F5; padding: 0.2rem 0.4rem; border-radius: 3px; }
    .stMarkdown pre { background-color: #F5F5F5; padding: 1rem; border-radius: 5px; overflow-x: auto; }
    .stMarkdown blockquote { border-left: 4px solid #1E88E5; padding-left: 1rem; color: #616161; }
    .stMarkdown img { max-width: 100%; height: auto; }
    .sidebar .sidebar-content { background-color: #F5F5F5; }
    .progress-bar { margin: 1rem 0; }
    .status-message { margin: 1rem 0; padding: 1rem; border-radius: 4px; }
    .success { background-color: #E8F5E9; color: #2E7D32; }
    .error { background-color: #FFEBEE; color: #C62828; }
</style>
""", unsafe_allow_html=True)

def extract_repo_info(url):
    """Extract owner and repo name from GitHub URL."""
    patterns = [
        r'github\.com/([^/]+)/([^/]+)(?:/tree/[^/]+)?$',
        r'github\.com/([^/]+)/([^/]+)\.git$',
        r'https?://github\.com/([^/]+)/([^/]+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.groups()
    return None, None

def generate_tutorial(repo_url, token=None, include_patterns=None, exclude_patterns=None, max_size=None):
    """Generate tutorial using the tutorial flow."""
    try:
        # Create shared dictionary for the flow
        shared = {
            "repo_url": repo_url,
            "github_token": token,
            "project_name": None,  # Will be derived from repo
            "output_dir": "output",
            "include_patterns": include_patterns or {
                "*.py", "*.js", "*.java", "*.cpp", "*.h", "*.cs",
                "*.go", "*.rs", "*.md", "*.txt"
            },
            "exclude_patterns": exclude_patterns or {
                "tests/*", ".git/*", "docs/*", "examples/*"
            },
            "max_file_size": max_size or (1 * 1024 * 1024),  # 1MB default
        }

        # Create and run the flow
        flow = create_tutorial_flow()
        flow.run(shared)

        return shared.get("final_output_dir")
    except Exception as e:
        st.error(f"Error generating tutorial: {str(e)}")
        return None

def load_tutorial(output_dir):
    """Load and parse the generated tutorial files."""
    try:
        # Read index.md
        index_path = Path(output_dir) / "index.md"
        if not index_path.exists():
            return None

        with open(index_path, "r", encoding="utf-8") as f:
            index_content = f.read()

        # Parse chapters from index.md
        chapters = []
        chapter_pattern = r'\d+\.\s+\[(.*?)\]\((.*?)\)'
        for match in re.finditer(chapter_pattern, index_content):
            title, filename = match.groups()
            chapter_path = Path(output_dir) / filename
            if chapter_path.exists():
                with open(chapter_path, "r", encoding="utf-8") as f:
                    content = f.read()
                chapters.append({"title": title, "filename": filename, "content": content})

        return {
            "index_content": index_content,
            "chapters": chapters
        }
    except Exception as e:
        st.error(f"Error loading tutorial: {str(e)}")
        return None

def main():
    st.title("📚 Codebase Tutorial Generator & Viewer")
    
    # Input form
    with st.form("repo_form"):
        col1, col2 = st.columns([3, 1])
        with col1:
            repo_url = st.text_input(
                "GitHub Repository URL",
                placeholder="https://github.com/username/repository"
            )
        with col2:
            token = st.text_input("GitHub Token (optional)", type="password")
        
        # Advanced options in expander
        with st.expander("Advanced Options"):
            col1, col2 = st.columns(2)
            with col1:
                include_patterns = st.text_input(
                    "Include Patterns",
                    value="*.py,*.js,*.java,*.cpp,*.h,*.md,*.txt"
                ).split(",")
            with col2:
                exclude_patterns = st.text_input(
                    "Exclude Patterns",
                    value="tests/*,.git/*,docs/*"
                ).split(",")
            max_size = st.slider(
                "Maximum File Size (KB)",
                min_value=100,
                max_value=10000,
                value=1000,
                step=100
            ) * 1024  # Convert to bytes
        
        submitted = st.form_submit_button("Generate Tutorial")
    
    if submitted and repo_url:
        # Extract owner and repo name
        owner, repo = extract_repo_info(repo_url)
        if not owner or not repo:
            st.error("Invalid GitHub repository URL")
            return
        
        # Show progress
        progress = st.progress(0)
        status = st.empty()
        
        # Generate tutorial
        status.text("Generating tutorial...")
        output_dir = generate_tutorial(
            repo_url,
            token=token,
            include_patterns=set(include_patterns),
            exclude_patterns=set(exclude_patterns),
            max_size=max_size
        )
        
        if output_dir:
            progress.progress(100)
            status.success("Tutorial generated successfully!")
            
            # Load and display tutorial
            tutorial_data = load_tutorial(output_dir)
            if tutorial_data:
                # Create tabs for navigation
                tab1, tab2 = st.tabs(["Overview", "Chapters"])
                
                # Overview tab
                with tab1:
                    st.markdown(tutorial_data["index_content"])
                
                # Chapters tab
                with tab2:
                    # Chapter selection in sidebar
                    if tutorial_data["chapters"]:
                        selected_chapter = st.selectbox(
                            "Select Chapter",
                            options=range(len(tutorial_data["chapters"])),
                            format_func=lambda x: f"Chapter {x+1}: {tutorial_data['chapters'][x]['title']}"
                        )
                        
                        # Display selected chapter
                        chapter = tutorial_data["chapters"][selected_chapter]
                        st.markdown(chapter["content"])
            else:
                st.error("Failed to load generated tutorial")
        else:
            progress.progress(100)
            status.error("Failed to generate tutorial")

if __name__ == "__main__":
    main() 