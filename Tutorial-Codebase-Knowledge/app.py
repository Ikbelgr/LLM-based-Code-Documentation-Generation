import streamlit as st
import os
import glob
from pathlib import Path
import streamlit.components.v1 as components
import uuid
import re
from utils.call_llm import call_llm

# Set page config
st.set_page_config(
    page_title="AI Chat Assistant",
    page_icon="🤖",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .sidebar .sidebar-content {
        width: 300px;
    }
    
    .main .block-container {
        padding-top: 2rem;
        max-width: 900px;
    }
    
    .chapter-title {
        margin-bottom: 2rem;
        padding-bottom: 1rem;
        border-bottom: 1px solid #eee;
    }
    
    .nav-chapter {
        padding: 8px 15px;
        margin: 2px 0;
        border-radius: 4px;
        cursor: pointer;
        text-decoration: none;
        display: block;
        color: #444;
    }
    
    .nav-chapter:hover {
        background-color: #f0f2f6;
    }
    
    .nav-chapter.active {
        background-color: #e6e9ef;
        font-weight: bold;
    }
    
    .mermaid-container {
        background: white;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 2rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .mermaid-wrapper {
        overflow: hidden;
        cursor: grab;
        transform-origin: 0 0;
    }
    
    .mermaid {
        text-align: center;
    }
    
    .mermaid svg {
        max-width: 100%;
        height: auto !important;
    }
    
    .mermaid-controls {
        margin-top: 0.5rem;
        text-align: right;
    }
    
    .zoom-btn {
        background: #f0f2f6;
        border: 1px solid #e0e2e6;
        border-radius: 4px;
        padding: 0.25rem 0.5rem;
        margin-left: 0.25rem;
        cursor: pointer;
        transition: background-color 0.2s;
    }
    
    .zoom-btn:hover {
        background: #e0e2e6;
    }
    
    pre {
        padding: 1rem;
        background-color: #f6f8fa;
        border-radius: 6px;
    }
    
    code {
        font-size: 0.9em;
    }
</style>
""", unsafe_allow_html=True)

def render_mermaid(mermaid_code):
    """Render a mermaid diagram with zoom and pan controls."""
    # Extract the Mermaid code from the markdown if needed
    if "```mermaid" in mermaid_code:
        mermaid_match = re.search(r"```mermaid\n(.*?)\n```", mermaid_code, re.DOTALL)
        if mermaid_match:
            mermaid_code = mermaid_match.group(1).strip()
    
    diagram_id = f"mermaid-{hash(mermaid_code) % 10000}"
    
    components.html(
        f"""
        <div class="mermaid-container" id="container-{diagram_id}">
            <div class="mermaid-wrapper" id="wrapper-{diagram_id}">
                <div class="mermaid" id="{diagram_id}">
{mermaid_code}
                </div>
            </div>
            <div class="mermaid-controls">
                <button class="zoom-btn" onclick="zoomIn(this)" title="Zoom In (+)">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="11" cy="11" r="8"></circle>
                        <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                        <line x1="11" y1="8" x2="11" y2="14"></line>
                        <line x1="8" y1="11" x2="14" y2="11"></line>
                    </svg>
                </button>
                <button class="zoom-btn" onclick="zoomOut(this)" title="Zoom Out (-)">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="11" cy="11" r="8"></circle>
                        <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
                        <line x1="8" y1="11" x2="14" y2="11"></line>
                    </svg>
                </button>
                <button class="zoom-btn" onclick="resetZoom(this)" title="Reset View">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
                        <path d="M3 3v5h5"></path>
                    </svg>
                </button>
                <button class="zoom-btn" onclick="toggleFullscreen(this)" title="Toggle Fullscreen">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"></path>
                    </svg>
                </button>
                <button class="zoom-btn" onclick="viewFullSize(this)" title="View Full Size">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                        <polyline points="7 10 12 15 17 10"></polyline>
                        <line x1="12" y1="15" x2="12" y2="3"></line>
                    </svg>
                </button>
                <button class="zoom-btn" onclick="downloadSVG(this)" title="Download SVG">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                        <polyline points="7 10 12 15 17 10"></polyline>
                        <line x1="12" y1="15" x2="12" y2="3"></line>
                    </svg>
                </button>
            </div>
        </div>
        <script src="https://cdn.jsdelivr.net/npm/mermaid@10.6.1/dist/mermaid.min.js"></script>
        <script>
            // Initialize mermaid with a small delay to ensure DOM is ready
            setTimeout(() => {{
                mermaid.initialize({{ 
                    startOnLoad: true,
                    theme: 'default',
                    flowchart: {{
                        useMaxWidth: true,
                        htmlLabels: true,
                        curve: 'basis'
                    }},
                    sequence: {{
                        useMaxWidth: true,
                        showSequenceNumbers: false,
                        wrap: true,
                        width: 150,
                        height: 65
                    }}
                }});
                
                // Force render the specific diagram
                mermaid.init(undefined, document.querySelector("#" + "{diagram_id}"));
            }}, 100);

            let currentX = 0;
            let currentY = 0;
            let isDragging = false;
            let startX = 0;
            let startY = 0;
            let isFullscreen = false;
            let isFullSize = false;

            function getWrapper(button) {{
                return button.closest('.mermaid-container').querySelector('.mermaid-wrapper');
            }}

            function getCurrentScale(wrapper) {{
                const transform = wrapper.style.transform;
                const match = transform.match(/scale\(([\d.]+)\)/);
                return match ? parseFloat(match[1]) : 1;
            }}

            function getCurrentTranslate(wrapper) {{
                const transform = wrapper.style.transform;
                const match = transform.match(/translate\(([\d.-]+)px,\s*([\d.-]+)px\)/);
                return {{
                    x: match ? parseFloat(match[1]) : 0,
                    y: match ? parseFloat(match[2]) : 0
                }};
            }}

            function zoomIn(button) {{
                const wrapper = getWrapper(button);
                const currentScale = getCurrentScale(wrapper);
                const pos = getCurrentTranslate(wrapper);
                currentX = pos.x;
                currentY = pos.y;
                const newScale = Math.min(currentScale + 0.25, 4);
                wrapper.style.transform = `scale(${{newScale}}) translate(${{currentX}}px, ${{currentY}}px)`;
            }}

            function zoomOut(button) {{
                const wrapper = getWrapper(button);
                const currentScale = getCurrentScale(wrapper);
                const pos = getCurrentTranslate(wrapper);
                currentX = pos.x;
                currentY = pos.y;
                const newScale = Math.max(currentScale - 0.25, 0.5);
                wrapper.style.transform = `scale(${{newScale}}) translate(${{currentX}}px, ${{currentY}}px)`;
            }}

            function resetZoom(button) {{
                const wrapper = getWrapper(button);
                wrapper.style.transform = 'scale(1) translate(0px, 0px)';
                currentX = 0;
                currentY = 0;
            }}

            function toggleFullscreen(button) {{
                const container = button.closest('.mermaid-container');
                if (!isFullscreen) {{
                    container.style.position = 'fixed';
                    container.style.top = '0';
                    container.style.left = '0';
                    container.style.width = '100vw';
                    container.style.height = '100vh';
                    container.style.zIndex = '9999';
                    container.style.background = 'white';
                    container.style.padding = '2rem';
                    isFullscreen = true;
                }} else {{
                    container.style.position = '';
                    container.style.top = '';
                    container.style.left = '';
                    container.style.width = '';
                    container.style.height = '';
                    container.style.zIndex = '';
                    container.style.background = '';
                    container.style.padding = '';
                    isFullscreen = false;
                }}
            }}

            function viewFullSize(button) {{
                const wrapper = getWrapper(button);
                const svg = wrapper.querySelector('svg');
                if (!isFullSize) {{
                    wrapper.dataset.originalWidth = svg.style.width;
                    wrapper.dataset.originalHeight = svg.style.height;
                    svg.style.width = '100%';
                    svg.style.height = 'auto';
                    wrapper.style.transform = 'scale(1) translate(0px, 0px)';
                    isFullSize = true;
                }} else {{
                    svg.style.width = wrapper.dataset.originalWidth || '';
                    svg.style.height = wrapper.dataset.originalHeight || '';
                    isFullSize = false;
                }}
            }}

            function downloadSVG(button) {{
                const wrapper = getWrapper(button);
                const svg = wrapper.querySelector('svg');
                const svgData = new XMLSerializer().serializeToString(svg);
                const svgBlob = new Blob([svgData], {{type: 'image/svg+xml;charset=utf-8'}});
                const svgUrl = URL.createObjectURL(svgBlob);
                
                const downloadLink = document.createElement('a');
                downloadLink.href = svgUrl;
                downloadLink.download = 'diagram.svg';
                document.body.appendChild(downloadLink);
                downloadLink.click();
                document.body.removeChild(downloadLink);
                URL.revokeObjectURL(svgUrl);
            }}

            // Add mouse wheel zoom support
            document.getElementById('wrapper-{diagram_id}').addEventListener('wheel', function(e) {{
                if (e.ctrlKey) {{
                    e.preventDefault();
                    if (e.deltaY < 0) {{
                        zoomIn(this.closest('.mermaid-container').querySelector('.zoom-btn'));
                    }} else {{
                        zoomOut(this.closest('.mermaid-container').querySelector('.zoom-btn'));
                    }}
                }}
            }});

            // Add drag support
            const wrapper = document.getElementById('wrapper-{diagram_id}');
            
            wrapper.addEventListener('mousedown', function(e) {{
                isDragging = true;
                startX = e.clientX - currentX;
                startY = e.clientY - currentY;
                wrapper.style.cursor = 'grabbing';
            }});

            document.addEventListener('mousemove', function(e) {{
                if (!isDragging) return;
                
                currentX = e.clientX - startX;
                currentY = e.clientY - startY;
                const scale = getCurrentScale(wrapper);
                wrapper.style.transform = `scale(${{scale}}) translate(${{currentX}}px, ${{currentY}}px)`;
            }});

            document.addEventListener('mouseup', function() {{
                isDragging = false;
                if (wrapper) wrapper.style.cursor = 'grab';
            }});
        </script>
        <style>
            .mermaid-container {{
                background: white;
                padding: 1rem;
                border-radius: 0.5rem;
                margin: 1rem 0;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                position: relative;
            }}
            
            .mermaid-wrapper {{
                overflow: hidden;
                cursor: grab;
                transform-origin: 0 0;
                transition: transform 0.1s ease-out;
            }}
            
            .mermaid {{
                text-align: center;
            }}
            
            .mermaid svg {{
                max-width: 100%;
                height: auto !important;
            }}
            
            .mermaid-controls {{
                position: absolute;
                top: 0.5rem;
                right: 0.5rem;
                display: flex;
                gap: 0.5rem;
                background: rgba(255, 255, 255, 0.9);
                padding: 0.5rem;
                border-radius: 0.5rem;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            
            .zoom-btn {{
                background: #f0f2f6;
                border: 1px solid #e0e2e6;
                border-radius: 4px;
                padding: 0.5rem;
                cursor: pointer;
                transition: all 0.2s;
                display: flex;
                align-items: center;
                justify-content: center;
            }}
            
            .zoom-btn:hover {{
                background: #e0e2e6;
                transform: scale(1.1);
            }}
            
            .zoom-btn:active {{
                transform: scale(0.95);
            }}
            
            .zoom-btn svg {{
                width: 16px;
                height: 16px;
                stroke: #666;
            }}
        </style>
        """,
        height=300,
    )

def load_tutorial_content(output_dir):
    """Load all markdown files from the output directory."""
    if not os.path.exists(output_dir):
        return None
    
    # Get all markdown files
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

def main():
    # Find all tutorial directories in output/
    output_dir = "output"
    if not os.path.exists(output_dir):
        st.error("No tutorials found. Please generate a tutorial first.")
        return
    
    tutorial_dirs = [d for d in os.listdir(output_dir) 
                    if os.path.isdir(os.path.join(output_dir, d))]
    
    if not tutorial_dirs:
        st.error("No tutorials found. Please generate a tutorial first.")
        return
    
    # Sidebar - Tutorial Selection
    with st.sidebar:
        st.title("📚 Tutorial Navigation")
        
        # Tutorial selector
        selected_tutorial = st.selectbox(
            "Select Tutorial",
            tutorial_dirs,
            format_func=lambda x: x.replace('_', ' ').title()
        )
        
        tutorial_path = os.path.join(output_dir, selected_tutorial)
        content = load_tutorial_content(tutorial_path)
        
        if content:
            st.markdown("### Chapters")
            # Create navigation links for each chapter
            for filename in sorted(content.keys()):
                # Skip index.md for chapter listing
                if filename == "index.md":
                    continue
                    
                # Extract chapter number and name
                name = filename.replace('.md', '').replace('_', ' ').title()
                is_active = st.session_state.get('current_file') == filename
                
                # Create a button styled as a nav link
                if st.button(
                    name,
                    key=f"nav_{filename}",
                    help=f"View {name}",
                    use_container_width=True,
                ):
                    st.session_state.current_file = filename

    # Main content area
    if content:
        # Show index.md content at the top if it exists
        if "index.md" in content:
            index_content = content["index.md"]
            # Split the content to extract the title and description
            index_lines = index_content.split('\n')
            if index_lines:
                st.title(index_lines[0].replace('# ', ''))
                if len(index_lines) > 1:
                    st.markdown('\n'.join(index_lines[1:]))
        
        # Show selected chapter content
        current_file = st.session_state.get('current_file')
        if current_file and current_file in content:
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
            
            # Chapter navigation
            st.markdown("---")
            col1, col2 = st.columns(2)
            
            # Get list of files for navigation
            files_list = sorted([f for f in content.keys() if f != "index.md"])
            if current_file in files_list:
                current_index = files_list.index(current_file)
                
                # Previous chapter
                if current_index > 0:
                    prev_file = files_list[current_index - 1]
                    prev_title = prev_file.replace('.md', '').replace('_', ' ').title()
                    with col1:
                        if st.button(f"← {prev_title}", use_container_width=True):
                            st.session_state.current_file = prev_file
                
                # Next chapter
                if current_index < len(files_list) - 1:
                    next_file = files_list[current_index + 1]
                    next_title = next_file.replace('.md', '').replace('_', ' ').title()
                    with col2:
                        if st.button(f"{next_title} →", use_container_width=True):
                            st.session_state.current_file = next_file
        
        elif "index.md" not in content:
            # If no chapter is selected and no index exists, show the first chapter
            first_chapter = sorted([f for f in content.keys() if f != "index.md"])[0]
            st.session_state.current_file = first_chapter
            st.rerun()

    st.title("🤖 AI Chat Assistant")

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat messages from history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input
    if prompt := st.chat_input("What would you like to know?"):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Display user message in chat message container
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Display assistant response in chat message container
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = call_llm(prompt, use_cache=True)
                st.markdown(response)
        
        # Add assistant response to chat history
        st.session_state.messages.append({"role": "assistant", "content": response})

def display_tutorial_output(output_dir: str):
    """Display the generated tutorial content."""
    if not os.path.exists(output_dir):
        st.error(f"Output directory not found: {output_dir}")
        return
    
    # Read and display index.md
    index_path = os.path.join(output_dir, "index.md")
    if os.path.exists(index_path):
        with open(index_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # Remove any generation attribution lines
            content = re.sub(r'Generated by.*?\n', '', content)
            content = content.replace('Generated by AI Codebase Knowledge Builder', '')
            
            # Process the content
            sections = content.split('```')
            for i, section in enumerate(sections):
                if i % 2 == 0:  # Regular markdown content
                    st.markdown(section, unsafe_allow_html=True)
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
    
    # Get all chapter files
    chapter_files = sorted([f for f in os.listdir(output_dir) if f.startswith('chapter_') and f.endswith('.md')])
    
    if chapter_files:
        # Create tabs for each chapter
        tabs = st.tabs([f.replace('.md', '').split('_', 1)[1].replace('_', ' ').title() for f in chapter_files])
        
        for tab, chapter_file in zip(tabs, chapter_files):
            with tab:
                with open(os.path.join(output_dir, chapter_file), 'r', encoding='utf-8') as f:
                    chapter_content = f.read()
                    # Remove any generation attribution lines
                    chapter_content = re.sub(r'Generated by.*?\n', '', chapter_content)
                    chapter_content = chapter_content.replace('Generated by AI Codebase Knowledge Builder', '')
                    
                    # Process the content
                    sections = chapter_content.split('```')
                    for i, section in enumerate(sections):
                        if i % 2 == 0:  # Regular markdown content
                            st.markdown(section, unsafe_allow_html=True)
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

if __name__ == "__main__":
    main()