"""Tool Orchestrator - Intelligent tool selection and execution."""

import os
import requests
from typing import Dict, List, Optional, Any
from ba_components.tools.tool_registry import get_tool_registry


class ToolOrchestrator:
    """
    Specialized orchestrator for tool selection and execution.
    
    Strategy:
    1. Check pattern cache (90% hit rate)
    2. Simple capability filtering
    3. LLM selection for ambiguous cases
    """
    
    def __init__(self, tool_loader=None):
        """Initialize orchestrator.
        
        Args:
            tool_loader: Optional FeatureToolLoader instance (Phase 1.3)
        """
        self.registry = get_tool_registry()
        self.tool_loader = tool_loader  # Phase 1.3: FeatureToolLoader injection
        self.decision_cache = {}  # pattern → tool_id
        self.selector_model = "phi3:mini"
        self.ollama_url = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
        
        if self.tool_loader:
            loaded_count = len(self.tool_loader.loaded_tools)
            print(f"[ToolOrchestrator] Initialized with FeatureToolLoader ({loaded_count} tools)")
    
    def select_tool(self, task: str, context: Optional[Dict] = None) -> Optional[Dict[str, Any]]:
        """
        Select appropriate tool for task.
        
        Strategy:
        1. Pattern matching (fast, cached)
        2. Capability filtering (medium)
        3. LLM selection (slow, for ambiguous)
        
        Args:
            task: Task description
            context: Optional context
        
        Returns:
            Selected tool dict or None
        """
        # STEP 1: Check pattern cache
        pattern_name = self.registry.match_pattern(task)
        
        if pattern_name:
            # Pattern matched - get preferred tool
            tool_id = self.registry.get_pattern_tool(pattern_name)
            if tool_id:
                tool = self.registry.get_tool(tool_id)
                if tool:
                    print(f"[ToolOrchestrator] Pattern '{pattern_name}' → {tool_id}")
                    return tool
        
        # STEP 2: Capability-based filtering
        candidates = self._filter_by_keywords(task)
        
        if len(candidates) == 0:
            print(f"[ToolOrchestrator] No tools found for: {task}")
            return None
        
        if len(candidates) == 1:
            # Only one candidate - use it
            tool = candidates[0]
            print(f"[ToolOrchestrator] Single candidate → {tool['id']}")
            return tool
        
        # STEP 3: Multiple candidates - use LLM selection
        print(f"[ToolOrchestrator] Multiple candidates ({len(candidates)}) - consulting LLM")
        
        selected = self._llm_select_tool(task, candidates, context or {})
        
        if selected:
            print(f"[ToolOrchestrator] LLM selected → {selected['id']}")
            return selected
        
        # STEP 4: Fallback to first candidate
        print(f"[ToolOrchestrator] LLM failed - using first candidate")
        return candidates[0]
    
    def _filter_by_keywords(self, task: str) -> List[Dict[str, Any]]:
        """Filter tools by task keywords."""
        task_lower = task.lower()
        
        # Extract capabilities from task
        capability_keywords = {
            'create': 'create_files',
            'make': 'create_files',
            'write': 'create_files',
            'edit': 'edit_files',
            'modify': 'edit_files',
            'read': 'read_files',
            'view': 'read_files',
            'list': 'list_files',
            'search': 'search_web',
            'google': 'search_web',
            'fetch': 'fetch_content',
            'scrape': 'web_scraping',
            'click': 'ui_interaction',
            'type': 'keyboard_input',
        }
        
        # Find matching capabilities
        matched_capabilities = []
        for keyword, capability in capability_keywords.items():
            if keyword in task_lower:
                matched_capabilities.append(capability)
        
        if not matched_capabilities:
            # No specific keywords - return all tools
            return self.registry.get_all_tools()
        
        # Filter by capabilities
        candidates = []
        for capability in matched_capabilities:
            tools = self.registry.filter_by_capability(capability)
            candidates.extend(tools)
        
        # Deduplicate
        seen = set()
        unique = []
        for tool in candidates:
            tool_id = tool['id']
            if tool_id not in seen:
                seen.add(tool_id)
                unique.append(tool)
        
        return unique
    
    def _llm_select_tool(
        self,
        task: str,
        candidates: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Use LLM to select best tool from candidates."""
        
        # Build prompt
        tools_desc = []
        for i, tool in enumerate(candidates, 1):
            caps = ', '.join(tool.get('capabilities', []))
            tools_desc.append(f"{i}. {tool['id']}: {caps}")
        
        tools_text = '\n'.join(tools_desc)
        
        prompt = f"""Given this task: "{task}"

Available tools:
{tools_text}

Which tool is most appropriate? Respond ONLY with the tool number (1-{len(candidates)}).
"""
        
        try:
            # Call Ollama
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.selector_model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=30  # Increased from 10 to 30 seconds
            )
            
            if response.status_code == 200:
                data = response.json()
                answer = data.get('response', '').strip()
                
                # Extract number
                import re
                match = re.search(r'\d+', answer)
                if match:
                    num = int(match.group())
                    if 1 <= num <= len(candidates):
                        return candidates[num - 1]
            
            return None
            
        except Exception as e:
            print(f"[ToolOrchestrator] LLM selection failed: {e}")
            return None
    
    def get_tool_description(self, tool_id: str) -> str:
        """Get human-readable tool description."""
        tool = self.registry.get_tool(tool_id)
        if not tool:
            return f"Unknown tool: {tool_id}"
        
        name = tool.get('name', tool_id)
        caps = ', '.join(tool.get('capabilities', []))
        return f"{name} - {caps}"
    
    def get_stats(self) -> Dict[str, int]:
        """Get orchestrator statistics."""
        feature_tools_count = len(self.tool_loader.loaded_tools) if self.tool_loader else 0
        registry_tools_count = len(self.registry.get_all_tools())
        
        return {
            'total_tools': feature_tools_count + registry_tools_count,
            'feature_tools': feature_tools_count,
            'registry_tools': registry_tools_count,
            'cached_patterns': len(self.decision_cache),
            'registry_patterns': len(self.registry.config.get('common_patterns', {}))
        }
    
    def get_available_tools(self) -> Dict[str, Any]:
        """Get all available tools (Feature + Registry).
        
        Returns:
            Dict mapping tool_name -> tool object
        """
        tools = {}
        
        # Add Feature Tools
        if self.tool_loader:
            for tool_name, tool_obj in self.tool_loader.loaded_tools.items():
                tools[tool_name] = tool_obj
        
        # Add Registry Tools (convert to similar format)
        for registry_tool in self.registry.get_all_tools():
            tool_id = registry_tool.get('id')
            if tool_id and tool_id not in tools:
                # Create minimal wrapper
                class RegistryToolWrapper:
                    def __init__(self, tool_dict):
                        self.name = tool_dict.get('id')
                        self.description = tool_dict.get('name', '')
                
                tools[tool_id] = RegistryToolWrapper(registry_tool)
        
        return tools
    
    def execute_tool(self, tool_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool with parameters.
        
        Phase 1.3: Now checks FeatureToolLoader FIRST, then falls back to registry.
        
        Args:
            tool_id: Tool identifier
            parameters: Tool parameters
        
        Returns:
            Execution result dict with 'success', 'result', 'error'
        """
        # Phase 1.3: Check FeatureToolLoader FIRST
        if self.tool_loader:
            feature_tool = self.tool_loader.get_tool(tool_id)
            if feature_tool:
                print(f"[ToolOrchestrator] Found in FeatureToolLoader: {tool_id}")
                try:
                    # Execute BA Feature Tool directly
                    result = feature_tool.execute(**parameters)
                    
                    if result.get('success'):
                        print(f"[ToolOrchestrator] ✓ Feature tool executed successfully")
                        return result
                    else:
                        error = result.get('error', 'Unknown error')
                        print(f"[ToolOrchestrator] Feature tool failed: {error}")
                        return result
                except Exception as e:
                    print(f"[ToolOrchestrator] Feature tool exception: {e}")
                    return {
                        'success': False,
                        'result': None,
                        'error': str(e)
                    }
        
        # Fallback to registry (Windows-MCP, Claude, Brave)
        tool = self.registry.get_tool(tool_id)
        if not tool:
            return {
                'success': False,
                'result': None,
                'error': f"Tool not found: {tool_id}"
            }
        
        tool_type = tool.get('type', 'unknown')
        
        try:
            if tool_type == 'windows_mcp':
                return self._execute_windows_mcp_tool(tool_id, parameters)
            elif tool_type == 'claude':
                return self._execute_claude_tool(tool_id, parameters)
            elif tool_type == 'brave':
                return self._execute_brave_search(tool_id, parameters)
            else:
                return {
                    'success': False,
                    'result': None,
                    'error': f"Unknown tool type: {tool_type}"
                }
        except Exception as e:
            return {
                'success': False,
                'result': None,
                'error': str(e)
            }
    

    def execute_tool_with_fallback(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
        fallback_strategy: str = 'alternative'
    ) -> Dict[str, Any]:
        """
        Execute tool with intelligent fallback strategy.
        
        Fallback Chain:
        1. Try primary tool
        2. If ToolNotFoundError → Try alternative tool
        3. If ToolExecutionError → Retry once
        4. If still fails → Return graceful error
        
        Args:
            tool_id: Primary tool to execute
            parameters: Tool parameters
            fallback_strategy: 'alternative' or 'retry'
        
        Returns:
            Result dict with success, result, error
        """
        from ba_components.exceptions import (
            ToolNotFoundError,
            ToolExecutionError,
            is_recoverable
        )
        
        print(f"[ToolOrchestrator] Executing with fallback: {tool_id}")
        
        # ATTEMPT 1: Try primary tool
        try:
            result = self.execute_tool(tool_id, parameters)
            
            if result['success']:
                print(f"[ToolOrchestrator] ✓ Primary tool succeeded")
                return result
            else:
                # Tool executed but failed
                error_msg = result.get('error', 'Unknown error')
                print(f"[ToolOrchestrator] ⚠️ Primary tool failed: {error_msg}")
                
                # Check if recoverable
                if 'not found' in error_msg.lower():
                    # Treat as ToolNotFoundError
                    return self._fallback_to_alternative(tool_id, parameters, error_msg)
                else:
                    # Treat as ToolExecutionError
                    return self._fallback_retry(tool_id, parameters, error_msg)
                    
        except ToolNotFoundError as e:
            print(f"[ToolOrchestrator] ⚠️ Tool not found: {e}")
            return self._fallback_to_alternative(tool_id, parameters, str(e))
            
        except ToolExecutionError as e:
            print(f"[ToolOrchestrator] ⚠️ Execution failed: {e}")
            return self._fallback_retry(tool_id, parameters, str(e))
            
        except Exception as e:
            print(f"[ToolOrchestrator] ❌ Unexpected error: {e}")
            return {
                'success': False,
                'result': None,
                'error': f"Unexpected error: {str(e)}"
            }
    
    def _fallback_to_alternative(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
        original_error: str
    ) -> Dict[str, Any]:
        """
        Fallback to alternative tool when primary not found.
        
        Strategy:
        - filesystem:list_directory → Try BA feature 'list_directory'
        - web_search_brave → Try Claude web_search
        - If no alternative → Return error
        """
        print(f"[ToolOrchestrator] Attempting alternative tool...")
        
        # Define alternatives
        alternatives = {
            'filesystem:list_directory': ['list_directory', 'ba_list_directory'],
            'filesystem:read_file': ['read_file', 'ba_read_file'],
            'web_search_brave': ['web_search_claude'],
        }
        
        alternative_tools = alternatives.get(tool_id, [])
        
        if not alternative_tools:
            print(f"[ToolOrchestrator] No alternatives available for {tool_id}")
            return {
                'success': False,
                'result': None,
                'error': f"Tool not found and no alternatives: {original_error}"
            }
        
        # Try alternatives
        for alt_tool in alternative_tools:
            print(f"[ToolOrchestrator] Trying alternative: {alt_tool}")
            
            try:
                result = self.execute_tool(alt_tool, parameters)
                
                if result['success']:
                    print(f"[ToolOrchestrator] ✓ Alternative succeeded: {alt_tool}")
                    return result
                else:
                    print(f"[ToolOrchestrator] ⚠️ Alternative failed: {result.get('error')}")
                    
            except Exception as e:
                print(f"[ToolOrchestrator] ⚠️ Alternative error: {e}")
                continue
        
        # All alternatives failed
        print(f"[ToolOrchestrator] ❌ All alternatives failed")
        return {
            'success': False,
            'result': None,
            'error': f"Primary tool and all alternatives failed. Original: {original_error}"
        }
    
    def _fallback_retry(
        self,
        tool_id: str,
        parameters: Dict[str, Any],
        original_error: str,
        max_retries: int = 1
    ) -> Dict[str, Any]:
        """
        Retry tool execution on failure.
        
        Args:
            tool_id: Tool to retry
            parameters: Tool parameters
            original_error: Original error message
            max_retries: Maximum retry attempts
        
        Returns:
            Result dict
        """
        import time
        
        print(f"[ToolOrchestrator] Retrying tool (max {max_retries} attempts)...")
        
        for attempt in range(max_retries):
            print(f"[ToolOrchestrator] Retry attempt {attempt + 1}/{max_retries}")
            
            # Wait before retry
            time.sleep(1)
            
            try:
                result = self.execute_tool(tool_id, parameters)
                
                if result['success']:
                    print(f"[ToolOrchestrator] ✓ Retry succeeded!")
                    return result
                else:
                    print(f"[ToolOrchestrator] ⚠️ Retry failed: {result.get('error')}")
                    
            except Exception as e:
                print(f"[ToolOrchestrator] ⚠️ Retry error: {e}")
                continue
        
        # All retries failed
        print(f"[ToolOrchestrator] ❌ All retries exhausted")
        return {
            'success': False,
            'result': None,
            'error': f"Tool execution failed after {max_retries} retries. Original: {original_error}"
        }

    def _execute_windows_mcp_tool(self, tool_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Windows-MCP tool OR BA Feature tool.
        
        Strategy:
        1. Check if it's a BA Feature tool (filesystem:*)
        2. If yes → use FeatureToolLoader
        3. If no → placeholder (not yet implemented)
        """
        print(f"[ToolOrchestrator] Executing tool: {tool_id}")
        print(f"[ToolOrchestrator] Parameters: {parameters}")
        
        # Check if it's a filesystem tool (BA Feature)
        if tool_id.startswith('filesystem:'):
            return self._execute_ba_feature_tool(tool_id, parameters)
        
        # Not a BA Feature tool - placeholder
        return {
            'success': False,
            'result': None,
            'error': 'Windows-MCP execution not yet implemented in WP 1.4'
        }
    
    def _execute_ba_feature_tool(self, tool_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute BA Feature tool (e.g., list_directory, read_file).
        
        Uses Tool Anreicher (Singleton) to get tools.
        """
        try:
            # WP 1.6.1: Use Anreicher instead of direct FeatureToolLoader
            from ba_components.helpers.tool_helpers import get_tool
            from ba_components.exceptions import ToolNotFoundError, ToolExecutionError
            
            # Extract tool name from ID (filesystem:list_directory → list_directory)
            tool_name = tool_id.split(':')[1] if ':' in tool_id else tool_id
            
            # Get tool from Anreicher (Singleton!)
            tool = get_tool(tool_name)
            
            print(f"[ToolOrchestrator] ✓ Found BA Feature tool: {tool_name}")
            
            # CRITICAL: Transform parameters for BA Feature tools
            # BA Feature tools expect specific parameter names!
            # Common issue: LLM passes 'query' but tool expects 'path'
            transformed_params = self._transform_parameters_for_ba_tool(tool_name, parameters)
            
            print(f"[ToolOrchestrator] Transformed params: {transformed_params}")
            
            # Execute tool with **kwargs (keyword arguments)
            result = tool.execute(**transformed_params)
            
            print(f"[ToolOrchestrator] ✓ Tool executed successfully")
            
            return {
                'success': True,
                'result': str(result),  # Convert to string for consistency
                'error': None
            }
            
        except ToolNotFoundError as e:
            print(f"[ToolOrchestrator] Tool not found: {e}")
            return {
                'success': False,
                'result': None,
                'error': str(e)
            }
        except ToolExecutionError as e:
            print(f"[ToolOrchestrator] Tool execution failed: {e}")
            return {
                'success': False,
                'result': None,
                'error': str(e)
            }
        except Exception as e:
            print(f"[ToolOrchestrator] Unexpected error: {e}")
            return {
                'success': False,
                'result': None,
                'error': str(e)
            }
    
    def _transform_parameters_for_ba_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform generic parameters to BA Feature tool-specific parameters.
        
        LLM often passes 'query' but BA tools expect 'path', 'content', etc.
        """
        # Extract path from query if present
        query = parameters.get('query', '')
        
        # Filesystem tools transformations
        if tool_name == 'list_directory':
            # Extract path from query string
            # Example: "Zeige mir alle Einträge im Ordner E:\\Building_Agent"
            import re
            path_match = re.search(r'[A-Za-z]:\\[^\s]+|/[^\s]+', query)
            if path_match:
                return {'path': path_match.group(0)}
            elif 'path' in parameters:
                # Use existing path parameter
                return {'path': parameters['path']}
            else:
                # No path found - try to extract from query or use current directory
                # If query looks like a file operation without path, use '.'
                return {'path': '.'}
        
        elif tool_name == 'read_file':
            # Extract path from query
            import re
            path_match = re.search(r'[A-Za-z]:\\[^\s]+|/[^\s]+', query)
            if path_match:
                return {'path': path_match.group(0)}
            elif 'path' in parameters:
                return {'path': parameters['path']}
            else:
                # No path found - return empty dict to trigger error
                return {}
        
        elif tool_name == 'create_file' or tool_name == 'write_file':
            # Need both path and content
            return {
                'path': parameters.get('path', ''),
                'content': parameters.get('content', '')
            }
        
        # Default: return parameters as-is
        return parameters
    
    def _execute_claude_tool(self, tool_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Claude API tool.
        
        Supports:
        - web_search: Search the web for current information
        """
        try:
            import anthropic
            
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                return {
                    'success': False,
                    'result': None,
                    'error': 'ANTHROPIC_API_KEY not set'
                }
            
            client = anthropic.Anthropic(api_key=api_key)
            
            # Get query from parameters
            query = parameters.get('query', '')
            if not query:
                return {
                    'success': False,
                    'result': None,
                    'error': 'No query provided'
                }
            
            print(f"[ToolOrchestrator] Calling Claude with web_search: '{query}'")
            
            # Call Claude with web_search tool
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2000,
                tools=[
                    {
                        "type": "web_search_20250305",
                        "name": "web_search"
                    }
                ],
                messages=[
                    {
                        "role": "user",
                        "content": query
                    }
                ]
            )
            
            # Extract text from response
            result_text = ""
            for block in response.content:
                if hasattr(block, 'text'):
                    result_text += block.text
            
            if result_text:
                print(f"[ToolOrchestrator] ✅ Claude search successful ({len(result_text)} chars)")
                return {
                    'success': True,
                    'result': result_text,
                    'error': None
                }
            else:
                return {
                    'success': False,
                    'result': None,
                    'error': 'Claude returned no content'
                }
                
        except Exception as e:
            print(f"[ToolOrchestrator] Claude tool execution failed: {e}")
            return {
                'success': False,
                'result': None,
                'error': str(e)
            }
    
    def _execute_brave_search(self, tool_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute Brave Search API.
        
        Args:
            tool_id: Tool identifier (web_search_brave)
            parameters: Must contain 'query'
        
        Returns:
            Result dict with success, result, error
        """
        try:
            api_key = os.getenv('BRAVE_API_KEY')
            if not api_key:
                return {
                    'success': False,
                    'result': None,
                    'error': 'BRAVE_API_KEY not set'
                }
            
            # Get query
            query = parameters.get('query', '')
            if not query:
                return {
                    'success': False,
                    'result': None,
                    'error': 'No query provided'
                }
            
            print(f"[ToolOrchestrator] Calling Brave Search: '{query}'")
            
            # Call Brave Search API
            headers = {
                'Accept': 'application/json',
                'X-Subscription-Token': api_key
            }
            
            params = {
                'q': query,
                'count': 5,  # Top 5 results
                'search_lang': 'de',  # German
                'country': 'DE'  # Germany
            }
            
            response = requests.get(
                'https://api.search.brave.com/res/v1/web/search',
                headers=headers,
                params=params,
                timeout=10
            )
            
            if response.status_code != 200:
                return {
                    'success': False,
                    'result': None,
                    'error': f"Brave API error: {response.status_code}"
                }
            
            data = response.json()
            
            # Extract web results
            web_results = data.get('web', {}).get('results', [])
            
            if not web_results:
                return {
                    'success': False,
                    'result': None,
                    'error': 'No search results found'
                }
            
            # Format results
            formatted_results = []
            for i, result in enumerate(web_results[:5], 1):
                title = result.get('title', 'No title')
                description = result.get('description', 'No description')
                url = result.get('url', '')
                
                formatted_results.append(
                    f"{i}. {title}\n   {description}\n   URL: {url}"
                )
            
            result_text = "\n\n".join(formatted_results)
            
            print(f"[ToolOrchestrator] ✅ Brave search successful ({len(web_results)} results)")
            
            return {
                'success': True,
                'result': result_text,
                'error': None
            }
            
        except Exception as e:
            print(f"[ToolOrchestrator] Brave search failed: {e}")
            return {
                'success': False,
                'result': None,
                'error': str(e)
            }


# Singleton
_tool_orchestrator_instance: Optional[ToolOrchestrator] = None

def get_tool_orchestrator(tool_loader=None) -> ToolOrchestrator:
    """Get tool orchestrator singleton.
    
    Args:
        tool_loader: Optional FeatureToolLoader (Phase 1.3)
    """
    global _tool_orchestrator_instance
    
    if _tool_orchestrator_instance is None:
        _tool_orchestrator_instance = ToolOrchestrator(tool_loader=tool_loader)
    
    return _tool_orchestrator_instance
