"""
Prompt Template Management System
Comprehensive template management with versioning and Jinja2 integration
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from datetime import datetime
import hashlib

try:
    from jinja2 import Environment, FileSystemLoader, Template, meta
except ImportError:
    # Fallback if Jinja2 not available
    Environment = None
    FileSystemLoader = None
    Template = None
    meta = None

from utils.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class FewShotExample:
    """Few-shot learning example structure"""
    input: str
    output: str
    context: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class PromptTemplate:
    """Prompt template structure with metadata"""
    name: str
    content: str
    variables: List[str]
    category: str = "general"
    description: str = ""
    version: str = "1.0.0"
    author: str = "system"
    created_at: str = ""
    updated_at: str = ""
    tags: List[str] = None
    few_shot_examples: List[FewShotExample] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        """Initialize default values"""
        if self.tags is None:
            self.tags = []
        if self.few_shot_examples is None:
            self.few_shot_examples = []
        if self.metadata is None:
            self.metadata = {}
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        # Convert FewShotExample objects to dicts
        data['few_shot_examples'] = [asdict(ex) for ex in self.few_shot_examples]
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'PromptTemplate':
        """Create from dictionary"""
        # Convert few_shot_examples back to objects
        if 'few_shot_examples' in data and data['few_shot_examples']:
            data['few_shot_examples'] = [
                FewShotExample(**ex) for ex in data['few_shot_examples']
            ]
        return cls(**data)
    
    def get_hash(self) -> str:
        """Get content hash for version tracking"""
        content_str = f"{self.content}{self.variables}{self.few_shot_examples}"
        return hashlib.md5(content_str.encode()).hexdigest()[:8]


class TemplateManager:
    """Manage prompt templates with versioning and categories"""
    
    def __init__(self, templates_dir: Optional[str] = None):
        """Initialize template manager"""
        self.templates_dir = Path(templates_dir or "src/data/templates")
        self.base_dir = self.templates_dir / "base"
        self.content_types_dir = self.templates_dir / "content_types"
        self.few_shot_dir = self.templates_dir / "few_shot"
        
        # Create directories if they don't exist
        for directory in [self.base_dir, self.content_types_dir, self.few_shot_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        # Initialize Jinja2 environment if available
        if Environment and FileSystemLoader:
            self.jinja_env = Environment(
                loader=FileSystemLoader(str(self.templates_dir)),
                autoescape=False,
                trim_blocks=True,
                lstrip_blocks=True
            )
        else:
            self.jinja_env = None
            logger.warning("Jinja2 not available, using simple string substitution")
        
        # Template cache
        self.template_cache: Dict[str, PromptTemplate] = {}
        
        logger.info(f"TemplateManager initialized with directory: {self.templates_dir}")
        
        # Create default templates if they don't exist
        self._create_default_templates()
    
    def _get_template_path(self, name: str, category: str = "base") -> Path:
        """Get full path for template file"""
        if category == "base":
            return self.base_dir / f"{name}.json"
        elif category == "content_types":
            return self.content_types_dir / f"{name}.json"
        elif category == "few_shot":
            return self.few_shot_dir / f"{name}.json"
        else:
            return self.templates_dir / category / f"{name}.json"
    
    def save_template(self, template: PromptTemplate) -> bool:
        """Save template to file"""
        try:
            template.updated_at = datetime.now().isoformat()
            template_path = self._get_template_path(template.name, template.category)
            
            # Ensure directory exists
            template_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(template_path, 'w', encoding='utf-8') as f:
                json.dump(template.to_dict(), f, indent=2, ensure_ascii=False)
            
            # Update cache
            cache_key = f"{template.category}/{template.name}"
            self.template_cache[cache_key] = template
            
            logger.info(f"Saved template: {template.name} (category: {template.category})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save template {template.name}: {e}")
            return False
    
    def load_template(self, name: str, category: str = "base") -> Optional[PromptTemplate]:
        """Load template from file"""
        cache_key = f"{category}/{name}"
        
        # Check cache first
        if cache_key in self.template_cache:
            return self.template_cache[cache_key]
        
        try:
            template_path = self._get_template_path(name, category)
            
            if not template_path.exists():
                logger.warning(f"Template not found: {name} (category: {category})")
                return None
            
            with open(template_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            template = PromptTemplate.from_dict(data)
            
            # Cache the template
            self.template_cache[cache_key] = template
            
            logger.debug(f"Loaded template: {name} (category: {category})")
            return template
            
        except Exception as e:
            logger.error(f"Failed to load template {name}: {e}")
            return None
    
    def list_templates(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all templates, optionally filtered by category"""
        templates = []
        
        directories_to_scan = []
        if category:
            if category == "base":
                directories_to_scan = [("base", self.base_dir)]
            elif category == "content_types":
                directories_to_scan = [("content_types", self.content_types_dir)]
            elif category == "few_shot":
                directories_to_scan = [("few_shot", self.few_shot_dir)]
            else:
                custom_dir = self.templates_dir / category
                if custom_dir.exists():
                    directories_to_scan = [(category, custom_dir)]
        else:
            directories_to_scan = [
                ("base", self.base_dir),
                ("content_types", self.content_types_dir),
                ("few_shot", self.few_shot_dir)
            ]
        
        for cat, directory in directories_to_scan:
            if directory.exists():
                for template_file in directory.glob("*.json"):
                    try:
                        with open(template_file, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                        
                        templates.append({
                            'name': data.get('name', template_file.stem),
                            'category': cat,
                            'description': data.get('description', ''),
                            'version': data.get('version', '1.0.0'),
                            'author': data.get('author', 'unknown'),
                            'created_at': data.get('created_at', ''),
                            'updated_at': data.get('updated_at', ''),
                            'tags': data.get('tags', []),
                            'variables': data.get('variables', [])
                        })
                    except Exception as e:
                        logger.error(f"Error reading template {template_file}: {e}")
        
        return sorted(templates, key=lambda x: x['name'])
    
    def delete_template(self, name: str, category: str = "base") -> bool:
        """Delete template file"""
        try:
            template_path = self._get_template_path(name, category)
            
            if template_path.exists():
                template_path.unlink()
                
                # Remove from cache
                cache_key = f"{category}/{name}"
                self.template_cache.pop(cache_key, None)
                
                logger.info(f"Deleted template: {name} (category: {category})")
                return True
            else:
                logger.warning(f"Template not found for deletion: {name} (category: {category})")
                return False
                
        except Exception as e:
            logger.error(f"Failed to delete template {name}: {e}")
            return False
    
    def render_template(self, template: PromptTemplate, variables: Dict[str, Any]) -> str:
        """Render template with variables"""
        try:
            if self.jinja_env:
                # Use Jinja2 for advanced templating
                jinja_template = self.jinja_env.from_string(template.content)
                rendered = jinja_template.render(**variables)
            else:
                # Simple string substitution fallback
                rendered = template.content
                for var_name, var_value in variables.items():
                    placeholder = f"{{{{{var_name}}}}}"
                    rendered = rendered.replace(placeholder, str(var_value))
            
            logger.debug(f"Rendered template: {template.name}")
            return rendered
            
        except Exception as e:
            logger.error(f"Failed to render template {template.name}: {e}")
            return template.content
    
    def extract_variables(self, content: str) -> List[str]:
        """Extract variable names from template content"""
        variables = []
        
        if self.jinja_env and meta:
            # Use Jinja2 to parse variables
            try:
                ast = self.jinja_env.parse(content)
                variables = list(meta.find_undeclared_variables(ast))
            except Exception as e:
                logger.warning(f"Failed to parse template with Jinja2: {e}")
        
        # Fallback: simple regex for {{variable}} patterns
        if not variables:
            import re
            pattern = r'\{\{\s*(\w+)\s*\}\}'
            variables = re.findall(pattern, content)
        
        return sorted(list(set(variables)))
    
    def add_few_shot_examples(self, template_name: str, examples: List[FewShotExample], 
                            category: str = "base") -> bool:
        """Add few-shot examples to a template"""
        template = self.load_template(template_name, category)
        if not template:
            return False
        
        template.few_shot_examples.extend(examples)
        return self.save_template(template)
    
    def format_few_shot_prompt(self, template: PromptTemplate, query: str, 
                             max_examples: int = 3) -> str:
        """Format prompt with few-shot examples"""
        if not template.few_shot_examples:
            return template.content.replace("{{query}}", query)
        
        # Select examples (limit to max_examples)
        examples = template.few_shot_examples[:max_examples]
        
        # Format examples
        examples_text = ""
        for i, example in enumerate(examples, 1):
            examples_text += f"Example {i}:\n"
            examples_text += f"Input: {example.input}\n"
            examples_text += f"Output: {example.output}\n"
            if example.context:
                examples_text += f"Context: {example.context}\n"
            examples_text += "\n"
        
        # Combine template with examples
        full_prompt = f"{examples_text}\nNow, please respond to:\nInput: {query}\nOutput:"
        
        return full_prompt
    
    def create_template_version(self, template: PromptTemplate) -> str:
        """Create a new version of template based on content hash"""
        content_hash = template.get_hash()
        version_parts = template.version.split('.')
        
        try:
            major, minor, patch = map(int, version_parts)
            new_version = f"{major}.{minor}.{patch + 1}"
        except:
            new_version = f"1.0.1-{content_hash}"
        
        template.version = new_version
        return new_version
    
    def _create_default_templates(self):
        """Create default templates if they don't exist"""
        default_templates = [
            {
                "name": "base_content_generation",
                "category": "base",
                "content": """You are an AI assistant helping to generate high-quality content.

Task: {{task}}
Context: {{context}}
Requirements: {{requirements}}

Please generate content that is:
- Clear and well-structured
- Appropriate for the target audience
- Engaging and informative
- Following the specified requirements

Content to generate: {{prompt}}""",
                "description": "Base template for general content generation",
                "tags": ["base", "content", "general"]
            },
            {
                "name": "ab_testing_variation",
                "category": "base", 
                "content": """Generate a variation of the following content for A/B testing:

Original Content: {{original_content}}
Variation Type: {{variation_type}}
Target Audience: {{target_audience}}
Key Metrics: {{key_metrics}}

Create a {{variation_type}} variation that:
- Maintains the core message
- Tests a different approach for {{key_metrics}}
- Is suitable for {{target_audience}}
- Provides clear differentiation for testing

Generate the variation:""",
                "description": "Template for generating A/B test variations",
                "tags": ["ab_testing", "variation", "testing"]
            },
            {
                "name": "analysis_comparison",
                "category": "content_types",
                "content": """Analyze and compare the following content variations:

Variation A: {{variation_a}}
Variation B: {{variation_b}}

Analysis Criteria:
{{analysis_criteria}}

Please provide:
1. Detailed comparison of both variations
2. Strengths and weaknesses of each
3. Predicted performance for target metrics
4. Recommendations for optimization

Analysis:""",
                "description": "Template for analyzing content variations",
                "tags": ["analysis", "comparison", "optimization"]
            },
            {
                "name": "structured_output",
                "category": "content_types",
                "content": """Generate structured output in the following format:

Output Format: {{output_format}}
Required Fields: {{required_fields}}
Content Topic: {{topic}}
Additional Requirements: {{requirements}}

Please ensure the output:
- Follows the exact format specified
- Includes all required fields
- Is well-structured and consistent
- Meets all additional requirements

Generate the structured content:""",
                "description": "Template for generating structured output",
                "tags": ["structured", "format", "json", "data"]
            }
        ]
        
        for template_data in default_templates:
            template_name = template_data["name"]
            category = template_data["category"]
            
            # Check if template already exists
            if not self.load_template(template_name, category):
                # Extract variables from content
                variables = self.extract_variables(template_data["content"])
                
                # Create template object
                template = PromptTemplate(
                    name=template_name,
                    content=template_data["content"],
                    variables=variables,
                    category=category,
                    description=template_data["description"],
                    tags=template_data["tags"]
                )
                
                # Save template
                self.save_template(template)
                logger.info(f"Created default template: {template_name}")


# Global template manager instance
template_manager = TemplateManager()
