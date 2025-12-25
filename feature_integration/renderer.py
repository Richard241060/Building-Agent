"""
BA1.0 Dynamic Feature Renderer
Erstellt Gradio GUI Komponenten aus Feature Manifests
"""

import gradio as gr
from typing import List, Dict, Any, Callable
from feature_integration import Feature, InputType, OutputType


class DynamicFeatureRenderer:
    """Rendert Features dynamisch basierend auf Manifest"""
    
    def __init__(self):
        """Initialize renderer"""
        self.feature_handlers: Dict[str, Dict[str, Callable]] = {}
    
    def render_feature_tab(self, feature: Feature) -> gr.Column:
        """
        Rendert einen Tab für ein Feature
        
        Args:
            feature: Feature to render
            
        Returns:
            Gradio Column component
        """
        with gr.Column() as col:
            # Header
            gr.Markdown(f"## {feature.gui_config.icon} {feature.manifest.description}")
            
            if feature.gui_config.description:
                gr.Markdown(feature.gui_config.description)
            
            gr.Markdown("---")
            
            # Create inputs
            inputs = {}
            for input_config in feature.gui_config.inputs:
                component = self._create_input_component(input_config)
                inputs[input_config.name] = component
            
            # Create outputs
            outputs = {}
            for output_config in feature.gui_config.outputs:
                component = self._create_output_component(output_config)
                outputs[output_config.name] = component
            
            # Create action buttons
            for action in feature.gui_config.actions:
                btn = gr.Button(
                    action.label,
                    variant=action.variant,
                    size=action.size
                )
                
                # Create handler for this action
                handler = self._create_action_handler(
                    feature,
                    action.function,
                    list(inputs.keys()),
                    list(outputs.keys())
                )
                
                # Connect button to handler
                btn.click(
                    fn=handler,
                    inputs=list(inputs.values()),
                    outputs=list(outputs.values())
                )
            
            # Info section
            gr.Markdown("---")
            gr.Markdown(f"*Feature: {feature.name} v{feature.version}*")
        
        return col
    
    def _create_input_component(self, config):
        """Erstellt Gradio Input Component basierend auf Config"""
        if config.type == InputType.TEXT:
            return gr.Textbox(
                label=config.label,
                value=config.default or "",
                placeholder=config.placeholder,
                info=config.help_text if config.help_text else None
            )
        
        elif config.type == InputType.NUMBER:
            return gr.Number(
                label=config.label,
                value=config.default or 0,
                minimum=config.min_value,
                maximum=config.max_value,
                info=config.help_text if config.help_text else None
            )
        
        elif config.type == InputType.DROPDOWN:
            return gr.Dropdown(
                label=config.label,
                choices=config.choices,
                value=config.default,
                info=config.help_text if config.help_text else None
            )
        
        elif config.type == InputType.CHECKBOX:
            return gr.Checkbox(
                label=config.label,
                value=config.default or False,
                info=config.help_text if config.help_text else None
            )
        
        elif config.type == InputType.SLIDER:
            return gr.Slider(
                label=config.label,
                minimum=config.min_value or 0,
                maximum=config.max_value or 100,
                step=config.step or 1,
                value=config.default or 0,
                info=config.help_text if config.help_text else None
            )
        
        elif config.type == InputType.FILE:
            return gr.File(
                label=config.label,
                file_types=config.choices if config.choices else None
            )
        
        elif config.type == InputType.IMAGE:
            return gr.Image(
                label=config.label,
                type="pil"
            )
        
        else:
            # Fallback to textbox
            return gr.Textbox(
                label=config.label,
                value=config.default or ""
            )
    
    def _create_output_component(self, config):
        """Erstellt Gradio Output Component basierend auf Config"""
        if config.type == OutputType.TEXT:
            return gr.Textbox(
                label=config.label,
                interactive=False,
                lines=3
            )
        
        elif config.type == OutputType.MARKDOWN:
            return gr.Markdown(
                value="",
                label=config.label
            )
        
        elif config.type == OutputType.JSON:
            return gr.JSON(
                label=config.label
            )
        
        elif config.type == OutputType.IMAGE:
            return gr.Image(
                label=config.label,
                type="pil"
            )
        
        elif config.type == OutputType.FILE:
            return gr.File(
                label=config.label
            )
        
        else:
            # Fallback to textbox
            return gr.Textbox(
                label=config.label,
                interactive=False
            )
    
    def _create_action_handler(
        self,
        feature: Feature,
        function_name: str,
        input_names: List[str],
        output_names: List[str]
    ) -> Callable:
        """
        Erstellt Handler-Funktion für eine Action
        
        Args:
            feature: Feature instance
            function_name: Name of the function to call
            input_names: Names of input fields
            output_names: Names of output fields
            
        Returns:
            Handler function
        """
        def handler(*input_values):
            """Handler function that calls feature method"""
            try:
                # Create kwargs from input names and values
                kwargs = dict(zip(input_names, input_values))
                
                # Call feature function
                result = feature.call_function(function_name, **kwargs)
                
                # Handle result based on output count
                if len(output_names) == 0:
                    return ()
                elif len(output_names) == 1:
                    return (result,)
                else:
                    # Result should be dict or tuple matching outputs
                    if isinstance(result, dict):
                        return tuple(result.get(name, "") for name in output_names)
                    elif isinstance(result, (list, tuple)):
                        return tuple(result)
                    else:
                        # Single result for multiple outputs
                        return (result,) + ("",) * (len(output_names) - 1)
            
            except Exception as e:
                error_msg = f"Error: {str(e)}"
                print(f"[ERROR] Feature {feature.name}.{function_name}: {e}")
                
                # Return error to all outputs
                return tuple([error_msg] * len(output_names))
        
        return handler
