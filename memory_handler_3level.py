"""
3-Level Memory Query Handler for BA1.0
Level 1: Function Calling
Level 2: Prompt Engineering  
Level 3: Claude Fallback
"""

# Add this to feature_integration/memory_handler.py

class MemoryQueryHandler:
    def __init__(self, ollama_client, claude_client=None):
        self.ollama_client = ollama_client
        self.claude_client = claude_client
        self.function_calling_models = ["llama3.1", "llama3.2", "mistral"]
    
    def handle_memory_query(self, user_query: str, model: str) -> str:
        """
        3-Level approach for memory queries
        """
        
        # Level 1: Function Calling (if model supports it)
        if self.supports_function_calling(model):
            try:
                result = self.try_function_calling(user_query, model)
                if result and "Direct Content" in result:
                    return result
            except Exception as e:
                print(f"Level 1 failed: {e}")
        
        # Level 2: Prompt Engineering (direct context injection)
        try:
            result = self.try_prompt_engineering(user_query, model)
            if result and not "keine informationen" in result.lower():
                return result
        except Exception as e:
            print(f"Level 2 failed: {e}")
        
        # Level 3: Claude Fallback
        if self.claude_client:
            return self.claude_fallback(user_query)
        
        return "Entschuldigung, ich kann diese Information nicht finden."
    
    def try_prompt_engineering(self, user_query: str, model: str) -> str:
        """
        Level 2: Direct context injection into user message
        """
        # Get RAG context (this is the key!)
        from features.memory_rag_system.src.memory_tools import MemoryTools
        memory = MemoryTools()
        
        # Search for relevant information
        search_result = memory.recall_information(query=user_query)
        
        if not search_result.get('success') or not search_result.get('results'):
            return None
        
        # Build context string
        context_parts = []
        for i, result in enumerate(search_result['results'][:3]):  # Top 3 results
            content = result.get('content', '')[:200]  # Limit length
            context_parts.append(f"[Info {i+1}]: {content}")
        
        context_string = "\\n".join(context_parts)
        
        # Create enhanced prompt with direct context
        enhanced_prompt = f"""Hier sind relevante Informationen aus unseren früheren Gesprächen:

{context_string}

---

Basierend auf diesen Informationen, bitte beantworte folgende Frage:
{user_query}

Wenn die Informationen oben die Antwort enthalten, nutze sie. Falls nicht, sage dass du die Information nicht findest."""
        
        # Send to Ollama with enhanced prompt
        messages = [{"role": "user", "content": enhanced_prompt}]
        
        response = ""
        for chunk in self.ollama_client.send_chat_request(model, messages):
            response += chunk
        
        return response.strip()
    
    def claude_fallback(self, user_query: str) -> str:
        """
        Level 3: Claude API with RAG context
        """
        # Implementation for Claude fallback
        return "Claude fallback würde hier implementiert werden..."
    
    def supports_function_calling(self, model: str) -> bool:
        return any(supported in model.lower() for supported in self.function_calling_models)
