import streamlit as st
import os
import tempfile
import shutil
from pathlib import Path
from github import Github, GithubException
import base64
import subprocess
from typing import Optional, Dict, List, Any
import time
import yaml
import re
import glob
import streamlit.components.v1 as components
from utils.crawl_github_files import crawl_github_files
from utils.call_llm import call_llm
# Use the streamlit-mermaid component for diagrams (pip install streamlit-mermaid)
from streamlit_mermaid import st_mermaid

# Set page configuration
st.set_page_config(
    page_title="Codebase Documentation AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Enhanced CSS with purple branding and modern design
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Root variables for consistent theming */
    :root {
        --primary-purple: #6366F1;
        --dark-purple: #4F46E5;
        --light-purple: #A5B4FC;
        --purple-bg: #F3F4F6;
        --accent-purple: #8B5CF6;
        --text-dark: #1F2937;
        --text-light: #6B7280;
        --background-light: #FAFAFB;
        --border-color: #E5E7EB;
        --success-green: #10B981;
        --warning-orange: #F59E0B;
        --error-red: #EF4444;
    }
    
    /* Global styling */
    .main {
        font-family: 'Inter', sans-serif;
        background: linear-gradient(135deg, #FAFAFB 0%, #F9FAFB 100%);
    }
    
    .main .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    /* Header styling */
    .main-header {
        font-size: 3rem;
        font-weight: 700;
        background: linear-gradient(135deg, var(--primary-purple) 0%, var(--accent-purple) 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        margin-bottom: 0.5rem;
        letter-spacing: -0.02em;
    }
    
    .main-subtitle {
        font-size: 1.2rem;
        color: var(--text-light);
        text-align: center;
        margin-bottom: 2rem;
        font-weight: 400;
    }
    
    .sub-header {
        font-size: 1.8rem;
        color: var(--text-dark);
        margin-top: 1.5rem;
        margin-bottom: 1.5rem;
        font-weight: 600;
        border-bottom: 2px solid var(--primary-purple);
        padding-bottom: 0.5rem;
    }
    
    /* Enhanced tabs styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: white;
        border-radius: 12px;
        padding: 4px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        margin-bottom: 2rem;
    }
    
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: transparent;
        border-radius: 8px;
        gap: 0.5rem;
        padding: 0 1.5rem;
        color: var(--text-light);
        font-weight: 500;
        transition: all 0.3s ease;
        border: none;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, var(--primary-purple) 0%, var(--accent-purple) 100%);
        color: white;
        box-shadow: 0 2px 8px rgba(99, 102, 241, 0.3);
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background-color: var(--purple-bg);
        color: var(--primary-purple);
    }
    
    .stTabs [aria-selected="true"]:hover {
        background: linear-gradient(135deg, var(--primary-purple) 0%, var(--accent-purple) 100%);
        color: white;
    }
    
    /* Enhanced form styling */
    .stTextInput > div > div > input {
        border-radius: 8px;
        border: 2px solid var(--border-color);
        transition: all 0.3s ease;
        font-size: 1rem;
        padding: 0.75rem;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: var(--primary-purple);
        box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
    }
    
    .stSelectbox > div > div > div {
        border-radius: 8px;
        border: 2px solid var(--border-color);
        transition: all 0.3s ease;
    }
    
    .stSelectbox > div > div > div:focus-within {
        border-color: var(--primary-purple);
        box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
    }
    
    /* Enhanced button styling */
    .stButton > button {
        background: linear-gradient(135deg, var(--primary-purple) 0%, var(--accent-purple) 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(99, 102, 241, 0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 16px rgba(99, 102, 241, 0.4);
    }
    
    .stButton > button:active {
        transform: translateY(0);
    }
    
    /* Card-like containers */
    .feature-card {
        background: white;
        padding: 2rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        border: 1px solid var(--border-color);
        margin-bottom: 1.5rem;
        transition: all 0.3s ease;
    }
    
    .feature-card:hover {
        box-shadow: 0 4px 16px rgba(0,0,0,0.12);
        transform: translateY(-2px);
    }
    
    .generation-card {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.05) 0%, rgba(139, 92, 246, 0.05) 100%);
        border: 2px solid rgba(99, 102, 241, 0.2);
        border-radius: 12px;
        padding: 2rem;
        margin-bottom: 2rem;
    }
    
    /* Enhanced sidebar navigation */
    .nav-chapter {
        padding: 12px 16px;
        margin: 4px 0;
        border-radius: 8px;
        cursor: pointer;
        text-decoration: none;
        display: block;
        color: var(--text-dark);
        font-weight: 500;
        transition: all 0.3s ease;
        border: 1px solid transparent;
    }
    
    .nav-chapter:hover {
        background: rgba(99, 102, 241, 0.1);
        border-color: var(--light-purple);
        color: var(--primary-purple);
    }
    
    .nav-chapter.active {
        background: linear-gradient(135deg, var(--primary-purple) 0%, var(--accent-purple) 100%);
        color: white;
        font-weight: 600;
        box-shadow: 0 2px 8px rgba(99, 102, 241, 0.3);
    }
    
    /* Status indicators */
    .status-success {
        background: rgba(16, 185, 129, 0.1);
        color: var(--success-green);
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border-left: 4px solid var(--success-green);
        margin: 1rem 0;
    }
    
    .status-warning {
        background: rgba(245, 158, 11, 0.1);
        color: var(--warning-orange);
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border-left: 4px solid var(--warning-orange);
        margin: 1rem 0;
    }
    
    .status-error {
        background: rgba(239, 68, 68, 0.1);
        color: var(--error-red);
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border-left: 4px solid var(--error-red);
        margin: 1rem 0;
    }
    
    /* Code blocks enhancement */
    .stCode {
        border-radius: 8px;
        border: 1px solid var(--border-color);
    }
    
    /* Enhanced expander */
    .streamlit-expanderHeader {
        background: rgba(99, 102, 241, 0.05);
        border-radius: 8px;
        border: 1px solid rgba(99, 102, 241, 0.2);
    }
    
    /* Content styling */
    .content-text {
        font-size: 1.1rem;
        line-height: 1.7;
        color: var(--text-dark);
    }
    
    .mermaid {
        background-color: white;
        padding: 1.5rem;
        border-radius: 8px;
        margin: 1.5rem 0;
        border: 1px solid var(--border-color);
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    
    .blockquote {
        border-left: 4px solid var(--primary-purple);
        padding-left: 1.5rem;
        margin-left: 0;
        font-style: italic;
        background: rgba(99, 102, 241, 0.05);
        padding: 1rem 1.5rem;
        border-radius: 0 8px 8px 0;
    }
    
    /* Radio button styling */
    .stRadio > div {
        background: white;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid var(--border-color);
    }
    
    /* Loading animation */
    .stSpinner > div {
        border-top-color: var(--primary-purple) !important;
    }
    
    /* Sidebar logo */
    .sidebar-logo {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        padding: 1rem;
        margin-bottom: 1rem;
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
        border-radius: 8px;
    }
    
    .sidebar-logo img {
        width: 48px;
        height: 48px;
        border-radius: 6px;
    }
    
    .sidebar-logo-text {
        font-weight: 600;
        color: var(--primary-purple);
        font-size: 0.9rem;
    }
    
    /* Tutorial selector enhancement */
    .tutorial-selector {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin-bottom: 2rem;
    }
    
    /* Icon styling for tabs */
    .tab-icon {
        font-size: 1.2rem;
        margin-right: 0.5rem;
    }
    
    /* Responsive design */
    @media (max-width: 768px) {
        .main-header {
            font-size: 2.2rem;
        }
        
        .main .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }
        
        .feature-card {
            padding: 1.5rem;
        }
    }
    
    /* Animation for cards */
    @keyframes slideInUp {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .feature-card, .generation-card, .tutorial-selector {
        animation: slideInUp 0.6s ease-out;
    }
</style>
""", unsafe_allow_html=True)

# Add enhanced Mermaid.js support with better styling
st.markdown("""
<script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
<script>
    mermaid.initialize({
        startOnLoad: true,
        theme: 'base',
        themeVariables: {
            primaryColor: '#6366F1',
            primaryTextColor: '#1F2937',
            primaryBorderColor: '#6366F1',
            lineColor: '#6B7280',
            secondaryColor: '#F3F4F6',
            tertiaryColor: '#FAFAFB'
        },
        flowchart: {
            useMaxWidth: true,
            htmlLabels: true,
            curve: 'basis'
        },
        sequence: {
            useMaxWidth: true,
            showSequenceNumbers: false,
            wrap: true,
            width: 150,
            height: 65
        }
    });
</script>
""", unsafe_allow_html=True)

# Helper functions (keeping all original functionality)
def get_repo_info(owner: str, repo: str, token: Optional[str] = None) -> Dict[str, Any]:
    """Get repository information using PyGithub."""
    try:
        g = Github(token) if token else Github()
        repo_obj = g.get_repo(f"{owner}/{repo}")
        
        return {
            "name": repo_obj.name,
            "description": repo_obj.description,
            "stars": repo_obj.stargazers_count,
            "forks": repo_obj.forks_count,
            "language": repo_obj.language,
            "languages": repo_obj.get_languages(),
            "clone_url": repo_obj.clone_url
        }
    except GithubException as e:
        st.error(f"GitHub API Error: {str(e)}")
        return {}

def get_repo_name(repo_url: str) -> str:
    """Extract repository name from GitHub URL."""
    if not repo_url:
        return ""
    
    if "github.com" in repo_url:
        parts = repo_url.rstrip("/").split("/")
        if len(parts) >= 2:
            return parts[-1]
    return repo_url

def generate_tutorial(repo_url: str, include_patterns: str, exclude_patterns: str, github_token: Optional[str] = None, 
                     local_folder: Optional[str] = None, project_name: Optional[str] = None):
    """Generate a tutorial by running the flow.py script."""
    try:
        cmd = ["python", "main.py"]
        
        if local_folder:
            cmd.extend(["--local", local_folder])
        else:
            cmd.extend(["--repo", repo_url])
        
        if include_patterns:
            patterns = [p.strip() for p in include_patterns.split(",")]
            cmd.extend(["-i"] + patterns)
            
        if exclude_patterns:
            patterns = [p.strip() for p in exclude_patterns.split(",")]
            cmd.extend(["-e"] + patterns)
            
        if github_token:
            cmd.extend(["-t", github_token])
            
        if project_name:
            cmd.extend(["--name", project_name])
            
        process = subprocess.run(
            cmd,
            check=False,
            stdout=None,
            stderr=None
        )
        
        if process.returncode != 0:
            st.error("Failed to generate tutorial. Please check the terminal for errors.")
            return False
            
        return True
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return False

def render_mermaid(mermaid_code):
    """Render a mermaid diagram using the streamlit-mermaid component."""
    st_mermaid(mermaid_code)

def load_tutorial_content(output_dir):
    """Load all markdown files from the output directory."""
    if not os.path.exists(output_dir):
        return None
    
    md_files = sorted(glob.glob(os.path.join(output_dir, "*.md")))
    if not md_files:
        return None
    
    content = {}
    for file_path in md_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                filename = os.path.basename(file_path)
                content[filename] = f.read()
        except Exception as e:
            st.error(f"Error reading {file_path}: {e}")
    
    return content

def load_evaluation_content():
    """Load evaluation markdown files from the output_evaluation_docs directory."""
    eval_dir = "output_evaluation_docs"
    if not os.path.exists(eval_dir):
        return None
    
    md_files = sorted(glob.glob(os.path.join(eval_dir, "*.md")))
    if not md_files:
        return None
    
    content = {}
    for file_path in md_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                filename = os.path.basename(file_path)
                content[filename] = f.read()
        except Exception as e:
            st.error(f"Error reading {file_path}: {e}")
    
    return content

def display_tutorial_content(content, current_file):
    """Display tutorial content with proper formatting."""
    if current_file in content:
        chapter_content = content[current_file]
        
        # Process the content
        sections = chapter_content.split('```')
        for i, section in enumerate(sections):
            if i % 2 == 0:  # Regular markdown content
                st.markdown(section)
            else:  # Code blocks
                if section.startswith('mermaid'):
                    # Render mermaid diagram
                    mermaid_code = section.replace('mermaid\n', '').strip()
                    render_mermaid(mermaid_code)
                else:
                    # Regular code block
                    language = section.split('\n')[0]
                    code = '\n'.join(section.split('\n')[1:])
                    st.code(code, language=language if language else None)

def display_feature_cards():
    """Display feature cards on the main page."""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="feature-card">
            <h3 style="color: var(--primary-purple); margin-bottom: 1rem;">🚀 AI-Powered</h3>
            <p>Generate comprehensive documentation using advanced AI that understands your codebase structure and logic.</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="feature-card">
            <h3 style="color: var(--primary-purple); margin-bottom: 1rem;">📚 Multi-Format</h3>
            <p>Support for GitHub repositories and local folders with intelligent file filtering and pattern matching.</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="feature-card">
            <h3 style="color: var(--primary-purple); margin-bottom: 1rem;">⚡ Interactive</h3>
            <p>Beautiful, interactive documentation with diagrams, code highlighting, and easy navigation.</p>
        </div>
        """, unsafe_allow_html=True)

def get_logo_base64(logo_path="logo.png"):
    """Convert logo image to base64 string."""
    try:
        import base64
        with open(logo_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except FileNotFoundError:
        # Return None if logo file not found
        return None

def display_header_with_logo():
    """Display the header with company logo."""
    logo_base64 = get_logo_base64()
    
    if logo_base64:
        # Use actual logo if available
        logo_html = f'''
        <div style="display: flex; align-items: center; justify-content: center; margin-bottom: 2rem;">
            <div style="display: flex; align-items: center; gap: 1.5rem;">
                <div style="
                    width: 120px; 
                    height: 120px; 
                    border-radius: 16px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    background: white;
                    box-shadow: 0 4px 16px rgba(99, 102, 241, 0.2);
                    padding: 8px;
                ">
                    <img src="data:image/png;base64,{logo_base64}" 
                         style="width: 100%; height: 100%; object-fit: contain; border-radius: 8px;" 
                         alt="Company Logo"/>
                </div>
                <div>
                    <h1 style="
                        font-size: 3rem;
                        font-weight: 700;
                        background: linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%);
                        -webkit-background-clip: text;
                        -webkit-text-fill-color: transparent;
                        background-clip: text;
                        margin: 0;
                        letter-spacing: -0.02em;
                    ">Codebase Documentation AI</h1>
                </div>
            </div>
        </div>
        '''
    else:
        # Fallback with placeholder logo
        logo_html = '''
        <div style="display: flex; align-items: center; justify-content: center; margin-bottom: 2rem;">
            <div style="display: flex; align-items: center; gap: 1.5rem;">
                <div style="
                    width: 70px; 
                    height: 70px; 
                    background: linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%);
                    border-radius: 12px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    box-shadow: 0 4px 16px rgba(99, 102, 241, 0.3);
                ">
                    <svg width="70" height="70" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
                        <circle cx="50" cy="50" r="40" fill="none" stroke="white" stroke-width="6"/>
                        <path d="M30,35 Q50,15 70,35 L70,50 Q50,30 30,50 Z" fill="white"/>
                        <path d="M60,45 L75,60 L60,75 L60,60 L45,60 L45,45 Z" fill="white"/>
                    </svg>
                </div>
                <div>
                    <h1 style="
                        font-size: 3rem;
                        font-weight: 700;
                        background: linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%);
                        -webkit-background-clip: text;
                        -webkit-text-fill-color: transparent;
                        background-clip: text;
                        margin: 0;
                        letter-spacing: -0.02em;
                    ">Codebase Documentation AI</h1>
                </div>
            </div>
        </div>
        '''
    
    st.markdown(logo_html, unsafe_allow_html=True)
    st.markdown('<p class="main-subtitle">Transform your code into beautiful, comprehensive documentation with the power of AI</p>', unsafe_allow_html=True)

def main():
    # Main header with logo
    display_header_with_logo()
    
    # Feature cards
    display_feature_cards()
    
    # Create enhanced tabs
    tab1, tab2, tab3 = st.tabs(["🛠️ Generate Documentation", "📖 View Documentation", "📊 Evaluation Results"])
    
    with tab1:
        st.markdown('<h2 class="sub-header">Generate New Documentation</h2>', unsafe_allow_html=True)
        
        # Enhanced generation card
        st.markdown('<div class="generation-card">', unsafe_allow_html=True)
        
        # Source selection with better styling
        st.markdown("### 📂 Choose Your Source")
        source_type = st.radio(
            "Source Type",
            ["🌐 GitHub Repository", "📁 Local Folder"],
            help="Choose whether to analyze a GitHub repository or a local folder",
            horizontal=True
        )
        
        # Repository URL or local folder input
        if "GitHub Repository" in source_type:
            st.markdown("### 🔗 Repository Details")
            repo_url = st.text_input(
                "GitHub Repository URL",
                placeholder="https://github.com/username/awesome-project",
                help="Enter the URL of the GitHub repository you want to analyze"
            )
            local_folder = None
            default_project_name = get_repo_name(repo_url) if repo_url else None
            
            # Show repository info if URL is provided
            if repo_url and "github.com" in repo_url:
                try:
                    parts = repo_url.rstrip("/").split("/")
                    if len(parts) >= 2:
                        owner, repo = parts[-2], parts[-1]
                        with st.spinner("Fetching repository information..."):
                            repo_info = get_repo_info(owner, repo)
                            if repo_info:
                                st.markdown(f"""
                                <div class="status-success">
                                    <strong>✅ Repository found:</strong> {repo_info.get('name', 'N/A')}<br>
                                    <strong>Description:</strong> {repo_info.get('description', 'No description available')}<br>
                                    <strong>Language:</strong> {repo_info.get('language', 'N/A')} | 
                                    <strong>Stars:</strong> {repo_info.get('stars', 0)} | 
                                    <strong>Forks:</strong> {repo_info.get('forks', 0)}
                                </div>
                                """, unsafe_allow_html=True)
                except:
                    pass
        else:
            st.markdown("### 📁 Local Folder Details")
            local_folder = st.text_input(
                "Local Folder Path",
                placeholder="/path/to/your/awesome-project",
                help="Enter the path to your local code folder"
            )
            repo_url = None
            default_project_name = os.path.basename(os.path.normpath(local_folder)) if local_folder else None
            
            if local_folder and not os.path.exists(local_folder):
                st.markdown(f"""
                <div class="status-error">
                    <strong>❌ Folder not found:</strong> {local_folder}
                </div>
                """, unsafe_allow_html=True)
            elif local_folder and os.path.exists(local_folder):
                st.markdown(f"""
                <div class="status-success">
                    <strong>✅ Folder found:</strong> {local_folder}
                </div>
                """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Project configuration
        st.markdown("### ⚙️ Project Configuration")
        
        col1, col2 = st.columns(2)
        with col1:
            project_name = st.text_input(
                "Project Name (optional)",
                value=default_project_name if default_project_name else "",
                placeholder="My Awesome Project",
                help="Custom name for the generated documentation"
            )
        
        with col2:
            github_token = st.text_input(
                "GitHub Token (optional)",
                type="password",
                help="Enter your GitHub personal access token to avoid rate limits"
            )
        
        # Advanced options with enhanced styling
        with st.expander("🔧 Advanced Configuration Options"):
            st.markdown("**File Inclusion Patterns**")
            include_patterns = st.text_input(
                "Include Patterns", 
                value="*.py,*.js,*.jsx,*.ts,*.tsx,*.go,*.java,*.pyi,*.pyx,*.c,*.cc,*.cpp,*.h,*.md,*.rst,Dockerfile,Makefile,*.yaml,*.yml",
                help="Comma-separated list of file patterns to include"
            )
            
            st.markdown("**File Exclusion Patterns**")
            exclude_patterns = st.text_input(
                "Exclude Patterns", 
                value="*test*,tests/*,docs/*,examples/*,v1/*,dist/*,build/*,experimental/*,deprecated/*,legacy/*,.git/*,.github/*,.next/*,.vscode/*,obj/*,bin/*,node_modules/*,*.log",
                help="Comma-separated list of file patterns to exclude"
            )
        
        # Generate button with enhanced styling
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🚀 Generate Documentation", type="primary", use_container_width=True):
                if not repo_url and not local_folder:
                    st.markdown("""
                    <div class="status-error">
                        <strong>❌ Missing Source:</strong> Please enter a GitHub repository URL or local folder path!
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    with st.spinner("🤖 AI is analyzing your codebase and generating documentation..."):
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        
                        # Simulate progress updates
                        status_text.text("📥 Crawling files...")
                        progress_bar.progress(25)
                        time.sleep(0.5)
                        
                        status_text.text("🧠 AI is analyzing code structure...")
                        progress_bar.progress(50)
                        
                        if generate_tutorial(repo_url, include_patterns, exclude_patterns, github_token, local_folder, project_name):
                            progress_bar.progress(100)
                            status_text.text("✅ Documentation generated successfully!")
                            
                            st.markdown("""
                            <div class="status-success">
                                <strong>🎉 Success!</strong> Your documentation has been generated successfully!<br>
                                Navigate to the <strong>"View Documentation"</strong> tab to explore your new documentation.
                            </div>
                            """, unsafe_allow_html=True)
                            
                            st.balloons()
                        else:
                            progress_bar.progress(0)
                            status_text.text("❌ Generation failed")
                            st.markdown("""
                            <div class="status-error">
                                <strong>❌ Generation Failed:</strong> Please check the terminal for detailed error messages.
                            </div>
                            """, unsafe_allow_html=True)
    
    with tab2:
        st.markdown('<h2 class="sub-header">View Generated Documentation</h2>', unsafe_allow_html=True)
        
        # Find all tutorial directories
        output_dir = "output"
        if not os.path.exists(output_dir):
            st.markdown("""
            <div class="status-warning">
                <strong>📭 No Documentation Found</strong><br>
                No documentation has been generated yet. Please go to the "Generate Documentation" tab to create your first documentation.
            </div>
            """, unsafe_allow_html=True)
        else:
            tutorial_dirs = [d for d in os.listdir(output_dir) 
                           if os.path.isdir(os.path.join(output_dir, d))]
            
            if not tutorial_dirs:
                st.markdown("""
                <div class="status-warning">
                    <strong>📭 No Documentation Found</strong><br>
                    No documentation has been generated yet. Please go to the "Generate Documentation" tab to create your first documentation.
                </div>
                """, unsafe_allow_html=True)
            else:
                # Enhanced tutorial selector
                st.markdown('<div class="tutorial-selector">', unsafe_allow_html=True)
                st.markdown("### 📚 Select Documentation to View")
                selected_tutorial = st.selectbox(
                    "Choose from your generated documentation:",
                    tutorial_dirs,
                    format_func=lambda x: f"📖 {x.replace('_', ' ').title()}"
                )
                st.markdown('</div>', unsafe_allow_html=True)
                
                tutorial_path = os.path.join(output_dir, selected_tutorial)
                content = load_tutorial_content(tutorial_path)
                
                if content:
                    # Show index.md content at the top if it exists
                    if "index.md" in content:
                        st.markdown("### 📋 Overview")
                        display_tutorial_content(content, "index.md")
                        st.markdown("---")
                    
                    # Enhanced chapter navigation
                    files_list = sorted([f for f in content.keys() if f != "index.md"])
                    if files_list:
                        col_nav, col_content = st.columns([1, 4])
                        with col_nav:
                            st.markdown("<div style='position:sticky;top:2rem;'>", unsafe_allow_html=True)
                            st.markdown("#### 📑 Chapters")
                            for filename in files_list:
                                chapter_title = filename.replace('.md', '').replace('_', ' ').title()
                                is_selected = st.session_state.get('current_file') == filename
                                
                                if st.button(f"📄 {chapter_title}", key=f"nav_{filename}", use_container_width=True):
                                    st.session_state.current_file = filename
                            st.markdown("</div>", unsafe_allow_html=True)
                        
                        with col_content:
                            current_file = st.session_state.get('current_file')
                            if current_file and current_file in content:
                                st.markdown(f"### 📖 {current_file.replace('.md', '').replace('_', ' ').title()}")
                                display_tutorial_content(content, current_file)
                            else:
                                # Show first chapter by default
                                first_chapter = files_list[0]
                                st.session_state.current_file = first_chapter
                                st.markdown(f"### 📖 {first_chapter.replace('.md', '').replace('_', ' ').title()}")
                                display_tutorial_content(content, first_chapter)
                else:
                    st.markdown("""
                    <div class="status-warning">
                        <strong>📄 No Content Found</strong><br>
                        No documentation content found for this project. The documentation may still be generating.
                    </div>
                    """, unsafe_allow_html=True)
    
    with tab3:
        st.markdown('<h2 class="sub-header">View Evaluation Results</h2>', unsafe_allow_html=True)
        
        content = load_evaluation_content()
        
        if not content:
            st.markdown("""
            <div class="status-warning">
                <strong>📊 No Evaluation Results</strong><br>
                No evaluation files found in the output_evaluation_docs directory. Evaluations are generated after documentation creation.
            </div>
            """, unsafe_allow_html=True)
        else:
            # Enhanced evaluation display
            st.markdown("""
            <div class="feature-card">
                <h3 style="color: var(--primary-purple); margin-bottom: 1rem;">📊 Documentation Quality Evaluation</h3>
                <p>Review the quality assessment and metrics for your generated documentation.</p>
            </div>
            """, unsafe_allow_html=True)
            
            files_list = sorted(content.keys())
            if files_list:
                col_nav, col_content = st.columns([1, 4])
                with col_nav:
                    st.markdown("<div style='position:sticky;top:2rem;'>", unsafe_allow_html=True)
                    st.markdown("#### 📈 Evaluation Reports")
                    for filename in files_list:
                        eval_title = filename.replace('.md', '').replace('_', ' ').title()
                        is_selected = st.session_state.get('current_eval_file') == filename
                        
                        if st.button(f"📊 {eval_title}", key=f"eval_nav_{filename}", use_container_width=True):
                            st.session_state.current_eval_file = filename
                    st.markdown("</div>", unsafe_allow_html=True)
                
                with col_content:
                    current_file = st.session_state.get('current_eval_file')
                    if current_file and current_file in content:
                        st.markdown(f"### 📊 {current_file.replace('.md', '').replace('_', ' ').title()}")
                        display_tutorial_content(content, current_file)
                    else:
                        # Show first evaluation file by default
                        first_file = files_list[0]
                        st.session_state.current_eval_file = first_file
                        st.markdown(f"### 📊 {first_file.replace('.md', '').replace('_', ' ').title()}")
                        display_tutorial_content(content, first_file)

    # Enhanced footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; padding: 2rem; color: var(--text-light);">
        <p>🚀 <strong>Codebase Documentation AI</strong> - Powered by Advanced AI Technology</p>
        <p>Transform your code into beautiful, comprehensive documentation effortlessly.</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()