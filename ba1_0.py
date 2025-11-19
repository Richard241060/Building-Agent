"""
BA1.0 - Building Agent 1.0
Clean start GUI application for building AI agents.

This module provides:
- Chat with local Ollama models (qwen2.5:7b, qwen2.5:32b)
- Generate new features using Feature Builder V3
- Validate generated code using Quality Gates Simple
- Monitor RAM usage and model status
- Switch between chat and build modes
"""

import os
import json
import sys
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Generator
from datetime import datetime
import time

import gradio as gr
import requests
import psutil
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

# Import Feature Builder V3 and Quality Gates
try:
    from feature_builder_v3_fixed import FeatureBuilderV3
    FEATURE_BUILDER_AVAILABLE = True
except ImportError:
    print("Warning: feature_builder_v3_fixed.py not found. Build feature will be disabled.")
    FEATURE_BUILDER_AVAILABLE = False

try:
    from builders.quality_gates_simple.validator import QualityValidator
    QUALITY_GATES_AVAILABLE = True
except ImportError:
    print("Warning: Quality Gates not found. Validation will be skipped.")
    QUALITY_GATES_AVAILABLE = False


class ModelManager:
    """
    Manages Ollama models for chat and build modes.
    Handles model switching and RAM monitoring.
    """
    
    CHAT_MODEL = "qwen2.5:7b"
    BUILD_MODEL = "qwen2.5:32b"
    CHAT_MODEL_RAM = 5  # GB
    BUILD_MODEL_RAM = 20  # GB
    
    def __init__(self, ollama_base_url: str = "http://localhost:11434"):
        """
        Initialize ModelManager.
        
        Args:
            ollama_base_url: Base URL for Ollama API
        """
        self.ollama_base_url = ollama_base_url
        self.current_model = self.CHAT_MODEL
        
    def get_ram_usage(self) -> Dict[str, float]:
        """
        Get current RAM usage.
        
        Returns:
            Dictionary with system and Ollama RAM usage in GB
        """
        try:
            # System RAM
            mem = psutil.virtual_memory()
            system_total = mem.total / (1024 ** 3)
            system_used = mem.used / (1024 ** 3)
            system_percent = mem.percent
            
            # Try to get Ollama process RAM
            ollama_ram = 0.0
            for proc in psutil.process_iter(['pid', 'name', 'memory_info']):
                try:
                    if 'ollama' in proc.info['name'].lower():
                        ollama_ram += proc.info['memory_info'].rss / (1024 ** 3)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return {
                'system_total': round(system_total, 2),
                'system_used': round(system_used, 2),
                'system_percent': round(system_percent, 1),
                'ollama_used': round(ollama_ram, 2)
            }
        except Exception as e:
            print(f"Error getting RAM usage: {e}")
            return {
                'system_total': 0.0,
                'system_used': 0.0,
                'system_percent': 0.0,
                'ollama_used': 0.0
            }
    
    def list_available_models(self) -> List[Dict[str, any]]:
        """
        List available Ollama models.
        
        Returns:
            List of model dictionaries
        """
        try:
            response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get('models', [])
            return []
        except Exception as e:
            print(f"Error listing models: {e}")
            return []
    
    def switch_model(self, mode: str) -> Tuple[str, str]:
        """
        Switch between chat and build modes.
        
        Args:
            mode: Either 'chat' or 'build'
            
        Returns:
            Tuple of (new_model_name, confirmation_message)
        """
        if mode.lower() == 'chat':
            self.current_model = self.CHAT_MODEL
            return self.current_model, f"[OK] Switched to Chat Mode ({self.CHAT_MODEL})"
        elif mode.lower() == 'build':
            self.current_model = self.BUILD_MODEL
            return self.current_model, f"[OK] Switched to Build Mode ({self.BUILD_MODEL})"
        else:
            return self.current_model, f"[ERROR] Invalid mode: {mode}"
    
    def get_current_model_info(self) -> str:
        """
        Get current model information.
        
        Returns:
            Formatted string with model info
        """
        mode = "Chat Mode" if self.current_model == self.CHAT_MODEL else "Build Mode"
        expected_ram = self.CHAT_MODEL_RAM if self.current_model == self.CHAT_MODEL else self.BUILD_MODEL_RAM
        
        return f"""Current Model: {self.current_model}
Mode: {mode}
Expected RAM: ~{expected_ram}GB"""


class OllamaClient:
    """
    Client for interacting with Ollama API.
    Handles chat requests and response streaming.
    """
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        """
        Initialize OllamaClient.
        
        Args:
            base_url: Base URL for Ollama API
        """
        self.base_url = base_url
        self.chat_endpoint = f"{base_url}/api/chat"
    
    def send_chat_request(
        self, 
        model: str, 
        messages: List[Dict[str, str]], 
        stream: bool = True
    ) -> Generator[str, None, None]:
        """
        Send chat request to Ollama and stream response.
        
        Args:
            model: Model name to use
            messages: List of message dictionaries
            stream: Whether to stream the response
            
        Yields:
            Response chunks as strings
        """
        try:
            payload = {
                "model": model,
                "messages": messages,
                "stream": stream
            }
            
            response = requests.post(
                self.chat_endpoint,
                json=payload,
                stream=stream,
                timeout=120
            )
            
            if response.status_code != 200:
                yield f"Error: HTTP {response.status_code} - {response.text}"
                return
            
            if stream:
                for line in response.iter_lines():
                    if line:
                        try:
                            chunk = json.loads(line)
                            if 'message' in chunk and 'content' in chunk['message']:
                                yield chunk['message']['content']
                            if chunk.get('done', False):
                                break
                        except json.JSONDecodeError:
                            continue
            else:
                data = response.json()
                if 'message' in data and 'content' in data['message']:
                    yield data['message']['content']
                    
        except requests.exceptions.Timeout:
            yield "Error: Request timeout. The model might be loading or the server is busy."
        except requests.exceptions.ConnectionError:
            yield "Error: Cannot connect to Ollama. Make sure it's running on http://localhost:11434"
        except Exception as e:
            yield f"Error: {str(e)}"
    
    def validate_connection(self) -> Tuple[bool, str]:
        """
        Validate connection to Ollama server.
        
        Returns:
            Tuple of (is_connected, message)
        """
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                return True, "[OK] Connected to Ollama"
            else:
                return False, f"[ERROR] Ollama returned status {response.status_code}"
        except requests.exceptions.ConnectionError:
            return False, "[ERROR] Cannot connect to Ollama. Is it running?"
        except Exception as e:
            return False, f"[ERROR] Connection error: {str(e)}"


class FeatureBuilderWrapper:
    """
    Wrapper for Feature Builder V3 integration.
    Handles feature generation and saving.
    """
    
    def __init__(self, features_dir: Path = Path("features")):
        """
        Initialize FeatureBuilderWrapper.
        
        Args:
            features_dir: Directory to save generated features
        """
        self.features_dir = features_dir
        self.features_dir.mkdir(exist_ok=True)
        
        # Initialize Feature Builder V3 if available
        if FEATURE_BUILDER_AVAILABLE:
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                print("Warning: ANTHROPIC_API_KEY not found in environment")
                self.builder = None
            else:
                try:
                    self.builder = FeatureBuilderV3(api_key=api_key)
                except Exception as e:
                    print(f"Error initializing Feature Builder V3: {e}")
                    self.builder = None
        else:
            self.builder = None
    
    def generate_feature(
        self, 
        feature_name: str, 
        description: str, 
        complexity: str
    ) -> Dict[str, any]:
        """
        Generate a new feature using Feature Builder V3.
        
        Args:
            feature_name: Name of the feature
            description: Feature description
            complexity: Complexity level (simple/medium/high)
            
        Returns:
            Dictionary with generation results
        """
        if not self.builder:
            return {
                'success': False,
                'error': 'Feature Builder V3 not available. Check ANTHROPIC_API_KEY.',
                'files': []
            }
        
        try:
            # Generate feature using Feature Builder V3
            print(f"Generating feature: {feature_name}")
            result = self.builder.build_feature(
                feature_name=feature_name,
                description=description,
                complexity=complexity
            )
            
            # Save results
            output_dir = self.builder.save_results(result, output_dir=str(self.features_dir))
            
            return {
                'success': True,
                'error': None,
                'files': list(result.get('code', {}).keys()),
                'feature_path': output_dir,
                'cost': result.get('total_cost', 0)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Exception during feature generation: {str(e)}',
                'files': []
            }
    
    def list_features(self) -> List[str]:
        """
        List all generated features.
        
        Returns:
            List of feature names
        """
        try:
            features = [d.name for d in self.features_dir.iterdir() if d.is_dir()]
            return sorted(features)
        except Exception as e:
            print(f"Error listing features: {e}")
            return []


class BA10:
    """
    Main Building Agent 1.0 application.
    Integrates all components and provides Gradio interface.
    """
    
    def __init__(self):
        """Initialize BA1.0 application."""
        self.model_manager = ModelManager()
        self.ollama_client = OllamaClient()
        self.feature_builder = FeatureBuilderWrapper()
        
        # Chat history (in-memory)
        self.chat_history: List[Dict[str, str]] = []
    
    def chat(
        self, 
        message: str, 
        history: List[List[str]]
    ) -> Generator[List[List[str]], None, None]:
        """
        Handle chat interaction with streaming.
        
        Args:
            message: User message
            history: Chat history from Gradio
            
        Yields:
            Updated chat history
        """
        if not message.strip():
            yield history
            return
        
        # Add user message to internal history
        self.chat_history.append({
            'role': 'user',
            'content': message
        })
        
        # Add user message to display history
        history.append([message, ""])
        yield history
        
        # Get response from Ollama
        response_text = ""
        for chunk in self.ollama_client.send_chat_request(
            model=self.model_manager.current_model,
            messages=self.chat_history
        ):
            response_text += chunk
            # Update the last message with accumulated response
            history[-1][1] = response_text
            yield history
        
        # Add assistant response to internal history
        self.chat_history.append({
            'role': 'assistant',
            'content': response_text
        })
    
    def clear_chat(self) -> Tuple[List, str]:
        """
        Clear chat history.
        
        Returns:
            Tuple of (empty_history, status_message)
        """
        self.chat_history = []
        return [], "[OK] Chat history cleared"
    
    def switch_to_chat_mode(self) -> str:
        """
        Switch to chat mode (7b model).
        
        Returns:
            Confirmation message
        """
        _, message = self.model_manager.switch_model('chat')
        return message
    
    def switch_to_build_mode(self) -> str:
        """
        Switch to build mode (32b model).
        
        Returns:
            Confirmation message
        """
        _, message = self.model_manager.switch_model('build')
        return message
    
    def build_feature(
        self,
        feature_name: str,
        description: str,
        complexity: str
    ) -> str:
        """
        Build a new feature.
        
        Args:
            feature_name: Name of the feature
            description: Feature description
            complexity: Complexity level
            
        Returns:
            Formatted result message
        """
        # Validate inputs
        if not feature_name or not feature_name.strip():
            return "[ERROR] Feature name is required"
        
        if not description or not description.strip():
            return "[ERROR] Feature description is required"
        
        # Clean feature name (no spaces, lowercase)
        feature_name = feature_name.strip().lower().replace(' ', '_')
        
        # Generate feature
        result = self.feature_builder.generate_feature(
            feature_name=feature_name,
            description=description.strip(),
            complexity=complexity.lower()
        )
        
        # Format output
        output = []
        output.append(f"Feature Build Results: {feature_name}")
        output.append(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        output.append("")
        
        if result['success']:
            output.append("[OK] SUCCESS")
            output.append("")
            output.append(f"Feature Path: {result.get('feature_path', 'N/A')}")
            output.append(f"Cost: ${result.get('cost', 0):.3f}")
            output.append("")
            
            # List generated files
            output.append("Generated Files:")
            for file_path in result.get('files', []):
                output.append(f"  - {file_path}")
            output.append("")
            
            output.append("Next Steps:")
            output.append("1. Review the generated code")
            output.append("2. Test the feature")
            output.append("3. Integrate into your project")
            
        else:
            output.append("[ERROR] FAILED")
            output.append("")
            output.append(f"Error: {result.get('error', 'Unknown error')}")
            output.append("")
            
            output.append("Troubleshooting:")
            output.append("- Check ANTHROPIC_API_KEY in .env file")
            output.append("- Ensure Feature Builder V3 is available")
            output.append("- Review the error message above")
        
        return "\n".join(output)
    
    def get_status(self) -> str:
        """
        Get system status information.
        
        Returns:
            Formatted status message
        """
        output = []
        output.append("BA1.0 System Status")
        output.append(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        output.append("")
        
        # Ollama connection
        is_connected, conn_msg = self.ollama_client.validate_connection()
        output.append("Ollama Connection:")
        output.append(f"  {conn_msg}")
        output.append("")
        
        # Current model
        output.append("Current Model:")
        output.append(f"  {self.model_manager.get_current_model_info()}")
        output.append("")
        
        # RAM usage
        ram = self.model_manager.get_ram_usage()
        output.append("RAM Usage:")
        output.append(f"  System: {ram['system_used']:.2f}GB / {ram['system_total']:.2f}GB ({ram['system_percent']:.1f}%)")
        output.append(f"  Ollama: {ram['ollama_used']:.2f}GB")
        output.append("")
        
        # Available models
        if is_connected:
            models = self.model_manager.list_available_models()
            output.append("Available Models:")
            if models:
                for model in models:
                    name = model.get('name', 'Unknown')
                    size = model.get('size', 0) / (1024**3)  # Convert to GB
                    output.append(f"  - {name} ({size:.2f}GB)")
            else:
                output.append("  No models found")
            output.append("")
        
        # Generated features
        features = self.feature_builder.list_features()
        output.append("Generated Features:")
        if features:
            for feature in features:
                output.append(f"  - {feature}")
        else:
            output.append("  No features generated yet")
        output.append("")
        
        # Component status
        output.append("Component Status:")
        output.append(f"  Feature Builder V3: {'[OK] Available' if FEATURE_BUILDER_AVAILABLE else '[ERROR] Not available'}")
        output.append(f"  Quality Gates: {'[OK] Available' if QUALITY_GATES_AVAILABLE else '[ERROR] Not available'}")
        
        return "\n".join(output)
    
    def create_interface(self) -> gr.Blocks:
        """
        Create Gradio interface.
        
        Returns:
            Gradio Blocks interface
        """
        with gr.Blocks(title="BA1.0 - Building Agent", theme=gr.themes.Soft()) as interface:
            gr.Markdown("# BA1.0 - Building Agent 1.0")
            gr.Markdown("*Chat with AI | Build Features | Monitor System*")
            
            with gr.Tabs():
                # Tab 1: Chat
                with gr.Tab("Chat"):
                    gr.Markdown("### Chat with Local Ollama Models")
                    
                    with gr.Row():
                        chat_mode_btn = gr.Button("Chat Mode (7B)", variant="primary")
                        build_mode_btn = gr.Button("Build Mode (32B)", variant="secondary")
                    
                    mode_status = gr.Textbox(
                        label="Current Mode",
                        value=self.model_manager.get_current_model_info(),
                        interactive=False,
                        lines=3
                    )
                    
                    chatbot = gr.Chatbot(
                        label="Conversation",
                        height=400,
                        show_copy_button=True
                    )
                    
                    with gr.Row():
                        msg_input = gr.Textbox(
                            label="Message",
                            placeholder="Type your message here... (Shift+Enter for new line)",
                            lines=3,
                            scale=4
                        )
                        with gr.Column(scale=1):
                            send_btn = gr.Button("Send", variant="primary")
                            clear_btn = gr.Button("Clear", variant="secondary")
                    
                    status_msg = gr.Textbox(label="Status", interactive=False)
                    
                    # Event handlers
                    chat_mode_btn.click(
                        fn=self.switch_to_chat_mode,
                        outputs=[mode_status]
                    )
                    
                    build_mode_btn.click(
                        fn=self.switch_to_build_mode,
                        outputs=[mode_status]
                    )
                    
                    send_btn.click(
                        fn=self.chat,
                        inputs=[msg_input, chatbot],
                        outputs=[chatbot]
                    ).then(
                        fn=lambda: "",
                        outputs=[msg_input]
                    )
                    
                    msg_input.submit(
                        fn=self.chat,
                        inputs=[msg_input, chatbot],
                        outputs=[chatbot]
                    ).then(
                        fn=lambda: "",
                        outputs=[msg_input]
                    )
                    
                    clear_btn.click(
                        fn=self.clear_chat,
                        outputs=[chatbot, status_msg]
                    )
                
                # Tab 2: Build Feature
                with gr.Tab("Build Feature"):
                    gr.Markdown("### Generate New Features with Feature Builder V3")
                    
                    if not FEATURE_BUILDER_AVAILABLE:
                        gr.Markdown("[WARNING] Feature Builder V3 not available. Check your installation.")
                    
                    with gr.Row():
                        feature_name_input = gr.Textbox(
                            label="Feature Name",
                            placeholder="e.g., user_authentication",
                            lines=1,
                            scale=2
                        )
                        complexity_input = gr.Dropdown(
                            label="Complexity",
                            choices=["simple", "medium", "high"],
                            value="medium",
                            scale=1
                        )
                    
                    description_input = gr.Textbox(
                        label="Feature Description",
                        placeholder="Describe the feature you want to build...",
                        lines=8
                    )
                    
                    build_btn = gr.Button("Build Feature", variant="primary", size="lg")
                    
                    output_display = gr.Textbox(
                        label="Build Output",
                        value="Build results will appear here...",
                        lines=20,
                        interactive=False
                    )
                    
                    # Event handler
                    build_btn.click(
                        fn=self.build_feature,
                        inputs=[feature_name_input, description_input, complexity_input],
                        outputs=[output_display]
                    )
                
                # Tab 3: Status
                with gr.Tab("Status"):
                    gr.Markdown("### System Status & Information")
                    
                    status_display = gr.Textbox(
                        value=self.get_status(),
                        lines=30,
                        interactive=False
                    )
                    
                    refresh_btn = gr.Button("Refresh Status", variant="primary")
                    
                    # Event handler
                    refresh_btn.click(
                        fn=self.get_status,
                        outputs=[status_display]
                    )
            
            gr.Markdown("---")
            gr.Markdown("*BA1.0 - Building Agent 1.0 | Clean, Simple, Powerful*")
        
        return interface
    
    def launch(self, **kwargs):
        """
        Launch the Gradio interface.
        
        Args:
            **kwargs: Arguments to pass to Gradio launch()
        """
        interface = self.create_interface()
        interface.launch(**kwargs)


def main():
    """Main entry point for BA1.0 application."""
    print("=" * 60)
    print("BA1.0 - Building Agent 1.0")
    print("=" * 60)
    print()
    
    # Check environment
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("[WARNING] ANTHROPIC_API_KEY not found in environment")
        print("          Feature building will not be available.")
        print()
    
    # Initialize and launch
    print("Initializing BA1.0...")
    app = BA10()
    
    print("[OK] BA1.0 initialized successfully")
    print()
    print("Launching Gradio interface...")
    print("Access the interface at: http://localhost:7860")
    print()
    
    # Launch with default settings
    app.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
        inbrowser=True
    )


if __name__ == "__main__":
    main()
