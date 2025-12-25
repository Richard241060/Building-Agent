"""
P1.3 - Feature Intelligence System
Automatic feature suggestions based on context and usage patterns
"""
import re
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from pathlib import Path


class FeatureIntelligence:
    """
    Intelligent feature suggestion system.
    Analyzes user queries and suggests relevant tools/features.
    """
    
    def __init__(self, available_tools: Dict[str, any] = None):
        """Initialize Feature Intelligence with available tools."""
        self.available_tools = available_tools or {}
        self.usage_stats = {}  # Track tool usage
        self.context_history = []  # Last N queries for context
        self.max_history = 10
        
        # Pattern-based feature suggestions
        self.feature_patterns = {
            # Web & URLs
            'web_search': {
                'patterns': [
                    r'\b(search|google|find|look up|suche)\b.*\b(for|nach|über)\b',
                    r'\b(what is|was ist|tell me about|erkläre)\b',
                    r'\b(latest|newest|aktuelle|neue)\b.*\b(news|information)\b'
                ],
                'keywords': ['search', 'google', 'find', 'suche', 'information'],
                'description': 'Web search for current information'
            },
            'fetch_url': {
                'patterns': [
                    r'(https?://|www\.)[^\s]+',
                    r'\b(open|öffne|read|lies|fetch|hole)\b.*\b(url|link|website|seite)\b',
                    r'\.(com|de|org|net|io)\b'
                ],
                'keywords': ['url', 'link', 'website', 'http', 'www', 'domain'],
                'description': 'Fetch and analyze web pages'
            },
            
            # Files & Filesystem
            'list_directory': {
                'patterns': [
                    r'\b(list|show|zeige|ls|dir)\b.*\b(files|directory|folder|verzeichnis|ordner)\b',
                    r'[A-Z]:\\[\w\\]+',  # Windows path
                    r'/[\w/]+',  # Unix path
                ],
                'keywords': ['list', 'directory', 'folder', 'files', 'verzeichnis'],
                'description': 'List directory contents'
            },
            'read_file': {
                'patterns': [
                    r'\b(read|open|show|cat|type|lies|öffne)\b.*\b(file|datei)\b',
                    r'\.(txt|py|json|md|log|conf|cfg)$'
                ],
                'keywords': ['read', 'file', 'open', 'content', 'datei'],
                'description': 'Read file contents'
            },
            'search_files': {
                'patterns': [
                    r'\b(find|search|suche)\b.*\b(file|files|datei)\b',
                    r'\b(where is|wo ist)\b.*\b(file|datei)\b'
                ],
                'keywords': ['find', 'search', 'locate', 'suche', 'finde'],
                'description': 'Search for files by name'
            },
            
            # Memory & Knowledge
            'ba_remember': {
                'patterns': [
                    r'\b(remember|save|store|speichere|merke)\b.*\b(this|that|dies|das)\b',
                    r'\b(wichtig|important|note|notiz)\b'
                ],
                'keywords': ['remember', 'save', 'store', 'merke', 'speichere', 'wichtig'],
                'description': 'Store information in memory'
            },
            'ba_recall': {
                'patterns': [
                    r'\b(recall|retrieve|find|what did|was haben wir)\b',
                    r'\b(discussed|gesprochen|mentioned|erwähnt)\b',
                    r'\b(do you remember|erinnerst du dich)\b'
                ],
                'keywords': ['recall', 'remember', 'erinnern', 'discussed', 'mentioned'],
                'description': 'Retrieve stored information'
            },
            
            # Code & Development
            'code_execution': {
                'patterns': [
                    r'\b(run|execute|test|führe aus)\b.*\b(code|script|program)\b',
                    r'```[\w]*\n.*\n```',  # Code blocks
                    r'\b(python|javascript|bash|shell)\b.*\b(script|code)\b'
                ],
                'keywords': ['execute', 'run', 'code', 'script', 'python'],
                'description': 'Execute code or scripts'
            }
        }
    
    def analyze_query(self, query: str) -> Dict[str, any]:
        """
        Analyze query and suggest relevant features.
        
        Returns:
            {
                'suggestions': [list of suggested tools],
                'confidence': float (0-1),
                'reasoning': str
            }
        """
        query_lower = query.lower()
        suggestions = []
        
        # Track context
        self.context_history.append({
            'query': query,
            'timestamp': datetime.now().isoformat()
        })
        if len(self.context_history) > self.max_history:
            self.context_history.pop(0)
        
        # Pattern matching for each feature
        feature_scores = {}
        
        for feature_name, feature_config in self.feature_patterns.items():
            score = 0
            matches = []
            
            # Check patterns
            for pattern in feature_config['patterns']:
                if re.search(pattern, query_lower):
                    score += 0.4
                    matches.append(f"pattern: {pattern[:50]}")
            
            # Check keywords
            for keyword in feature_config['keywords']:
                if keyword in query_lower:
                    score += 0.2
                    matches.append(f"keyword: {keyword}")
            
            # Only suggest if score > threshold
            if score > 0.3:
                feature_scores[feature_name] = {
                    'score': min(score, 1.0),
                    'matches': matches,
                    'description': feature_config['description']
                }
        
        # Sort by score
        sorted_features = sorted(
            feature_scores.items(),
            key=lambda x: x[1]['score'],
            reverse=True
        )
        
        # Build suggestions
        for feature_name, data in sorted_features[:3]:  # Top 3
            # Check if tool is actually available
            is_available = feature_name in self.available_tools
            
            suggestions.append({
                'tool': feature_name,
                'confidence': data['score'],
                'description': data['description'],
                'available': is_available,
                'reasoning': ', '.join(data['matches'][:2])  # Top 2 matches
            })
        
        # Overall confidence
        overall_confidence = suggestions[0]['confidence'] if suggestions else 0.0
        
        return {
            'suggestions': suggestions,
            'confidence': overall_confidence,
            'reasoning': self._generate_reasoning(suggestions)
        }
    
    def _generate_reasoning(self, suggestions: List[Dict]) -> str:
        """Generate human-readable reasoning for suggestions."""
        if not suggestions:
            return "No specific tools detected for this query."
        
        top = suggestions[0]
        reasoning = f"Detected need for '{top['tool']}' "
        reasoning += f"(confidence: {top['confidence']:.0%})"
        
        if len(suggestions) > 1:
            others = [s['tool'] for s in suggestions[1:]]
            reasoning += f". Alternatives: {', '.join(others)}"
        
        return reasoning
    
    def track_usage(self, tool_name: str, success: bool = True):
        """Track tool usage for learning."""
        if tool_name not in self.usage_stats:
            self.usage_stats[tool_name] = {
                'total_uses': 0,
                'successful': 0,
                'failed': 0
            }
        
        self.usage_stats[tool_name]['total_uses'] += 1
        if success:
            self.usage_stats[tool_name]['successful'] += 1
        else:
            self.usage_stats[tool_name]['failed'] += 1
    
    def get_popular_tools(self, limit: int = 5) -> List[Tuple[str, int]]:
        """Get most-used tools."""
        sorted_tools = sorted(
            self.usage_stats.items(),
            key=lambda x: x[1]['total_uses'],
            reverse=True
        )
        return [(name, stats['total_uses']) for name, stats in sorted_tools[:limit]]
    
    def suggest_proactive(self, context: str = "") -> List[Dict]:
        """
        Proactively suggest tools based on context.
        
        Args:
            context: Current context (e.g., "working on Python project")
        
        Returns:
            List of tool suggestions
        """
        suggestions = []
        
        # Context-based suggestions
        if 'python' in context.lower() or 'code' in context.lower():
            suggestions.append({
                'tool': 'code_execution',
                'reason': 'Detected Python/coding context',
                'priority': 'high'
            })
            suggestions.append({
                'tool': 'read_file',
                'reason': 'Useful for examining code files',
                'priority': 'medium'
            })
        
        if 'web' in context.lower() or 'research' in context.lower():
            suggestions.append({
                'tool': 'web_search',
                'reason': 'Research tasks benefit from web search',
                'priority': 'high'
            })
            suggestions.append({
                'tool': 'fetch_url',
                'reason': 'Fetch specific URLs for analysis',
                'priority': 'medium'
            })
        
        # Add popular tools
        popular = self.get_popular_tools(limit=2)
        for tool_name, usage_count in popular:
            if tool_name not in [s['tool'] for s in suggestions]:
                suggestions.append({
                    'tool': tool_name,
                    'reason': f'Frequently used ({usage_count} times)',
                    'priority': 'low'
                })
        
        return suggestions
    
    def get_statistics(self) -> Dict:
        """Get intelligence statistics."""
        total_queries = len(self.context_history)
        total_tool_uses = sum(
            stats['total_uses'] 
            for stats in self.usage_stats.values()
        )
        
        return {
            'total_queries_analyzed': total_queries,
            'total_tool_uses': total_tool_uses,
            'tools_tracked': len(self.usage_stats),
            'popular_tools': self.get_popular_tools(limit=5),
            'context_history_size': len(self.context_history)
        }
