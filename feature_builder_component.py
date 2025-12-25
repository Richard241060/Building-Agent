"""
Feature Builder Component for BA1.0
Modular integration for Feature Builder V3 functionality
"""
import re
from typing import Generator, List, Dict, Optional
from pathlib import Path


class FeatureBuilderComponent:
    """
    Encapsulates Feature Builder functionality for BA1.0.
    Provides clean interface for building features with orchestrator integration.
    """
    
    def __init__(self, orchestrator, feature_builder_class):
        """
        Initialize Feature Builder Component.
        
        Args:
            orchestrator: AI Orchestrator instance for spec generation
            feature_builder_class: FeatureBuilderV3WithQG class
        """
        self.orchestrator = orchestrator
        self.builder_class = feature_builder_class
        
    def build_feature(self, description: str, history: List) -> Generator[List, None, None]:
        """
        Build complete feature using Feature Builder V3 with Quality Gates.
        Streams progress updates to chat interface.
        
        Args:
            description: Feature description from user
            history: Gradio chat history
            
        Yields:
            Updated chat history with progress
        """
        try:
            # Step 1: Initial progress
            history.append({
                "role": "assistant",
                "content": "🏗️ **Starting Feature Build**\n\nAnalyzing your request..."
            })
            yield history
            
            # Step 2: Extract feature name
            feature_name = self._extract_feature_name(description)
            history[-1]["content"] = f"🏗️ **Building: {feature_name}**\n\n📋 Generating specification..."
            yield history
            
            # Step 3: Generate detailed spec
            spec_result = self._generate_spec(description)
            
            if not spec_result.get('success'):
                history[-1]["content"] = f"❌ Error generating spec: {spec_result.get('error', 'Unknown error')}"
                yield history
                return
            
            feature_spec = spec_result['content']
            history[-1]["content"] = f"🏗️ **Building: {feature_name}**\n\n✅ Specification generated\n🔨 Building code..."
            yield history
            
            # Step 4: Build with Feature Builder V3
            complexity = self._determine_complexity(description)
            
            history[-1]["content"] = f"🏗️ **Building: {feature_name}**\n\n✅ Specification generated\n🔨 Generating code with Feature Builder V3..."
            yield history
            
            builder = self.builder_class(enable_quality_gates=True)
            
            build_result = builder.build_feature(
                feature_name=feature_name,
                description=f"{description}\n\nTechnical Spec:\n{feature_spec}",
                complexity=complexity,
                validate_code=True,
                apply_fixes=True
            )
            
            # Step 5: Format and display results
            result_markdown = self._format_result(
                feature_name=feature_name,
                build_result=build_result,
                complexity=complexity
            )
            
            history[-1]["content"] = result_markdown
            yield history
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"[Feature Build Error] {error_details}")
            
            history[-1]["content"] = f"❌ **Feature Build Failed**\n\n```\n{str(e)}\n```"
            yield history
    
    def _generate_spec(self, description: str) -> Dict:
        """Generate detailed technical specification using orchestrator."""
        spec_prompt = f"""Generate a detailed technical specification for this feature:

Feature: {description}

Include:
- Architecture overview
- Key components and their responsibilities
- File structure
- Dependencies
- Implementation approach

Be specific and technical."""
        
        return self.orchestrator.process_query_cached(
            query=spec_prompt,
            context="",
            use_cache=True
        )
    
    def _extract_feature_name(self, description: str) -> str:
        """
        Extract a clean feature name from description.
        
        Args:
            description: User's feature description
            
        Returns:
            Clean feature name (snake_case)
        """
        # Try to find key nouns/verbs
        words = re.findall(r'\b[a-z]+\b', description.lower())
        
        # Remove common words
        stop_words = {
            'a', 'an', 'the', 'for', 'to', 'of', 'in', 'on', 'with', 
            'that', 'can', 'will', 'would', 'build', 'create', 'make'
        }
        words = [w for w in words if w not in stop_words and len(w) > 2]
        
        # Take first 2-3 meaningful words
        name_words = words[:min(3, len(words))]
        
        if not name_words:
            return "custom_feature"
        
        return "_".join(name_words)
    
    def _determine_complexity(self, description: str) -> str:
        """Determine feature complexity from description length and content."""
        desc_len = len(description)
        
        # Check for complexity indicators
        complex_keywords = ['integration', 'api', 'database', 'authentication', 'distributed']
        has_complex_keywords = any(keyword in description.lower() for keyword in complex_keywords)
        
        if desc_len > 300 or has_complex_keywords:
            return "high"
        elif desc_len > 100:
            return "medium"
        else:
            return "low"
    
    def _format_result(self, feature_name: str, build_result: Dict, complexity: str) -> str:
        """
        Format feature build result as markdown for chat display.
        
        Args:
            feature_name: Name of the feature
            build_result: Result dict from Feature Builder
            complexity: Complexity level used
            
        Returns:
            Formatted markdown string
        """
        output = []
        
        output.append(f"# ✅ Feature Built: **{feature_name}**")
        output.append("")
        
        # Quality Gates Results
        qg_report = build_result.get('quality_report', {})
        if qg_report:
            overall_score = qg_report.get('overall_score', 'N/A')
            output.append(f"## 📊 Quality Score: **{overall_score}/100**")
            output.append("")
            
            # Show validation details
            validations = qg_report.get('validations', {})
            if validations:
                output.append("### Validation Results:")
                for file_path, file_results in validations.items():
                    score = file_results.get('score', 0)
                    status = "✅" if score >= 70 else "⚠️" if score >= 50 else "❌"
                    output.append(f"- {status} `{file_path}`: {score}/100")
                output.append("")
        
        # Generated Files
        code_files = build_result.get('code', {})
        if code_files:
            output.append(f"## 📁 Generated Files ({len(code_files)} files):")
            output.append("")
            for file_path in sorted(code_files.keys()):
                content = code_files[file_path]
                lines = content.count('\n')
                output.append(f"- `{file_path}` ({lines} lines)")
            output.append("")
        
        # Build Statistics
        build_time = build_result.get('total_time', 0)
        total_cost = build_result.get('total_cost', 0)
        
        output.append("## 📈 Build Statistics:")
        output.append(f"- **Complexity**: {complexity}")
        output.append(f"- **Build Time**: {build_time:.1f}s")
        output.append(f"- **Total Cost**: ${total_cost:.4f}")
        output.append("")
        
        # Output Location
        output_dir = f"features/{feature_name}"
        output.append("## 💾 Output Location:")
        output.append(f"Files saved to: `{output_dir}/`")
        output.append("")
        
        output.append("---")
        output.append("*Feature ready to use! Check the output directory for all files.*")
        
        return "\n".join(output)


def create_feature_builder_ui(component: FeatureBuilderComponent, chatbot_ref):
    """
    Create Gradio UI components for Feature Builder.
    
    Args:
        component: FeatureBuilderComponent instance
        chatbot_ref: Reference to main chatbot component
        
    Returns:
        Tuple of (inputs, outputs, event_config)
    """
    import gradio as gr
    
    with gr.Accordion("🏗️ Feature Builder", open=False):
        gr.Markdown("**Build complete features with AI-powered code generation**")
        
        feature_desc = gr.Textbox(
            label="Feature Description",
            placeholder="Describe the feature you want to build... (e.g., 'PDF parser with text extraction')",
            lines=4
        )
        
        with gr.Row():
            build_btn = gr.Button("🏗️ Build Feature", variant="primary")
            clear_desc_btn = gr.Button("Clear", variant="secondary")
        
        gr.Markdown("*Feature Builder uses orchestrator + Claude for spec generation, then generates validated code.*")
    
    # Event handlers configuration
    event_config = {
        'build_button': build_btn,
        'clear_button': clear_desc_btn,
        'feature_input': feature_desc,
        'chatbot_output': chatbot_ref,
        'build_handler': component.build_feature
    }
    
    return event_config
