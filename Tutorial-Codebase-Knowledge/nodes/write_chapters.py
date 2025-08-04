import os
from typing import Dict, List, Any
from pocketflow.nodes import BatchNode
from pocketflow.utils import get_logger
from Tutorial_Codebase_Knowledge.utils.chapter_utils import (
    generate_project_stats,
    create_chapter_filename,
    validate_chapter_content
)

logger = get_logger(__name__)

class WriteChapters(BatchNode):
    """Node for writing chapters about codebase abstractions."""
    
    def prep(self, context: Dict[str, Any]) -> None:
        """Prepare the node for execution."""
        # Ensure output directory exists
        self.output_dir = os.path.join(context['workspace_dir'], 'chapters')
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Get abstractions from context
        self.abstractions = context.get('abstractions', [])
        if not self.abstractions:
            raise ValueError("No abstractions found in context")
        
        # Generate project stats
        self.project_stats = generate_project_stats(context.get('files_data', []))
        
        # Initialize chapter counter
        self.chapter_num = 1
        
        logger.info(f"Prepared to write {len(self.abstractions)} chapters")
    
    def exec(self, abstraction: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the node for a single abstraction."""
        try:
            # Create chapter filename
            filename = create_chapter_filename(self.chapter_num, abstraction['name'])
            filepath = os.path.join(self.output_dir, filename)
            
            # Generate chapter content
            content = self._generate_chapter_content(abstraction)
            
            # Validate and fix content if needed
            content = validate_chapter_content(content, self.chapter_num, abstraction['name'])
            
            # Write chapter to file
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Wrote chapter {self.chapter_num}: {abstraction['name']}")
            
            # Increment chapter counter
            self.chapter_num += 1
            
            return {
                'chapter_num': self.chapter_num - 1,
                'abstraction_name': abstraction['name'],
                'filepath': filepath
            }
            
        except Exception as e:
            logger.error(f"Error writing chapter for {abstraction['name']}: {str(e)}")
            raise
    
    def post(self, context: Dict[str, Any]) -> None:
        """Clean up after execution."""
        # Add chapter information to context
        context['chapters'] = {
            'total_chapters': len(self.abstractions),
            'output_dir': self.output_dir,
            'project_stats': self.project_stats
        }
        
        logger.info(f"Completed writing {len(self.abstractions)} chapters")
    
    def _generate_chapter_content(self, abstraction: Dict[str, Any]) -> str:
        """Generate content for a single chapter."""
        # Get abstraction details
        name = abstraction['name']
        description = abstraction.get('description', '')
        files = abstraction.get('files', [])
        
        # Start with chapter heading
        content = [f"# Chapter {self.chapter_num}: {name}\n"]
        
        # Add description
        if description:
            content.append(f"## Overview\n\n{description}\n")
        
        # Add project statistics
        content.append("## Project Statistics\n")
        content.append(f"- Total Files: {self.project_stats['total_files']}")
        content.append(f"- Total Lines of Code: {self.project_stats['total_lines']}")
        
        # Add language statistics
        if self.project_stats['languages']:
            content.append("\n### Languages Used")
            for lang, count in self.project_stats['languages'].items():
                content.append(f"- {lang}: {count} files")
        
        # Add code metrics
        metrics = self.project_stats['code_metrics']
        content.append("\n### Code Metrics")
        content.append(f"- Classes: {metrics['classes']}")
        content.append(f"- Functions: {metrics['functions']}")
        content.append(f"- Methods: {metrics['methods']}")
        
        # Add related files
        if files:
            content.append("\n## Related Files")
            for file in files:
                content.append(f"- {file}")
        
        return "\n".join(content) 