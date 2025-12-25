"""
BA Modules - Coder

The Coder module is responsible for code generation and refactoring.
It handles:
- Code generation from specifications
- Code refactoring and improvement
- File creation with proper structure
- Template-based generation
- Quality validation of generated code

Design:
- Uses Analyzer for quality checks
- Integrates with Foundation services (Config, Logging, Cache)
- Supports multiple output formats
- Validates generated code before returning

Usage:
    from ba_components.modules import CoderModul
    
    coder = CoderModul(config, logger, analyzer)
    result = coder.generate_code(
        specification="Create a function that calculates fibonacci",
        language='python'
    )
    print(result.code)
    print(result.quality_score)
"""

from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import re
import textwrap

from ba_components.core import (
    Config,
    BALogger,
    MemoryCache,
    PerformanceTracker,
)


# ═════════════════════════════════════════════════════════════
# GENERATION TYPES
# ═════════════════════════════════════════════════════════════

class GenerationType(Enum):
    """Type of code generation."""
    FUNCTION = "function"
    CLASS = "class"
    MODULE = "module"
    SCRIPT = "script"
    TEST = "test"
    REFACTOR = "refactor"


class CodeStyle(Enum):
    """Code style preferences."""
    MINIMAL = "minimal"          # Bare minimum, no comments
    DOCUMENTED = "documented"    # With docstrings
    VERBOSE = "verbose"          # Full documentation + type hints


@dataclass
class GenerationRequest:
    """Request for code generation."""
    specification: str
    language: str = 'python'
    generation_type: GenerationType = GenerationType.FUNCTION
    style: CodeStyle = CodeStyle.DOCUMENTED
    context: Optional[str] = None  # Existing code context
    constraints: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'specification': self.specification,
            'language': self.language,
            'generation_type': self.generation_type.value,
            'style': self.style.value,
            'context': self.context,
            'constraints': self.constraints,
        }


@dataclass
class GenerationResult:
    """Result of code generation."""
    success: bool
    code: str
    language: str
    generation_type: GenerationType
    quality_score: float = 0.0
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'success': self.success,
            'code': self.code,
            'language': self.language,
            'generation_type': self.generation_type.value,
            'quality_score': round(self.quality_score, 2),
            'warnings': self.warnings,
            'metadata': self.metadata,
            'timestamp': self.timestamp.isoformat(),
        }


# ═════════════════════════════════════════════════════════════
# CODE TEMPLATES
# ═════════════════════════════════════════════════════════════

class PythonTemplates:
    """Templates for Python code generation."""
    
    FUNCTION_TEMPLATE = '''
def {name}({params}){return_type}:
    """
    {docstring}
    
    Args:
{args_doc}
    
    Returns:
        {returns_doc}
    """
{body}
'''

    CLASS_TEMPLATE = '''
class {name}{inheritance}:
    """
    {docstring}
    
    Attributes:
{attrs_doc}
    """
    
    def __init__(self{init_params}):
        """Initialize {name}."""
{init_body}
{methods}
'''

    TEST_TEMPLATE = '''
import pytest
{imports}

class Test{name}:
    """Tests for {name}."""
    
    def test_{test_name}_basic(self):
        """Test basic functionality."""
{test_body}
    
    def test_{test_name}_edge_cases(self):
        """Test edge cases."""
        # TODO: Add edge case tests
        pass
'''

    MODULE_TEMPLATE = '''"""
{module_name}

{description}

Usage:
    {usage_example}
"""

from typing import {typing_imports}
{imports}


# ═══════════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════════

{constants}


# ═══════════════════════════════════════════════════════════════
# MAIN IMPLEMENTATION
# ═══════════════════════════════════════════════════════════════

{implementation}


# ═══════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═══════════════════════════════════════════════════════════════

__all__ = [
{exports}
]
'''


# ═════════════════════════════════════════════════════════════
# PYTHON CODE GENERATOR
# ═════════════════════════════════════════════════════════════

class PythonGenerator:
    """
    Generator for Python code.
    
    Generates syntactically correct Python code from specifications.
    Uses templates and patterns for consistent output.
    """
    
    def __init__(self, logger: BALogger):
        self._logger = logger
        self._templates = PythonTemplates()
    
    def generate(self, request: GenerationRequest) -> GenerationResult:
        """
        Generate Python code from request.
        
        Args:
            request: Generation request with specification
            
        Returns:
            Generated code result
        """
        try:
            if request.generation_type == GenerationType.FUNCTION:
                code = self._generate_function(request)
            elif request.generation_type == GenerationType.CLASS:
                code = self._generate_class(request)
            elif request.generation_type == GenerationType.TEST:
                code = self._generate_test(request)
            elif request.generation_type == GenerationType.MODULE:
                code = self._generate_module(request)
            elif request.generation_type == GenerationType.REFACTOR:
                code = self._refactor_code(request)
            else:
                code = self._generate_script(request)
            
            # Validate syntax
            warnings = self._validate_syntax(code)
            
            return GenerationResult(
                success=True,
                code=code,
                language='python',
                generation_type=request.generation_type,
                quality_score=100.0 if not warnings else 80.0,
                warnings=warnings,
                metadata={
                    'lines': len(code.split('\n')),
                    'style': request.style.value,
                }
            )
            
        except Exception as e:
            self._logger.error(f"Code generation failed: {e}")
            return GenerationResult(
                success=False,
                code='',
                language='python',
                generation_type=request.generation_type,
                warnings=[str(e)]
            )
    
    def _generate_function(self, request: GenerationRequest) -> str:
        """Generate a function from specification."""
        spec = request.specification.lower()
        
        # Parse specification for function details
        name = self._extract_function_name(spec)
        params, param_docs = self._extract_parameters(spec)
        return_type, return_doc = self._extract_return_type(spec)
        body = self._generate_function_body(spec, name, params)
        
        # Build docstring
        docstring = self._create_docstring(spec)
        
        # Format args documentation
        args_doc = '\n'.join([f'        {p}: {d}' for p, d in param_docs.items()]) or '        None'
        
        if request.style == CodeStyle.MINIMAL:
            # Minimal style - no docstring
            code = f"def {name}({', '.join(params)}):\n{body}"
        else:
            # Full style with docstring
            return_hint = f" -> {return_type}" if return_type else ""
            code = f'''def {name}({', '.join(params)}){return_hint}:
    """
    {docstring}
    
    Args:
{args_doc}
    
    Returns:
        {return_doc}
    """
{body}'''
        
        return code.strip()
    
    def _generate_class(self, request: GenerationRequest) -> str:
        """Generate a class from specification."""
        spec = request.specification.lower()
        
        # Extract class name
        name = self._extract_class_name(spec)
        
        # Generate basic class structure
        code = f'''class {name}:
    """
    {self._create_docstring(spec)}
    """
    
    def __init__(self):
        """Initialize {name}."""
        pass
    
    def __repr__(self) -> str:
        """Return string representation."""
        return f"{name}()"
'''
        return code.strip()
    
    def _generate_test(self, request: GenerationRequest) -> str:
        """Generate test code from specification."""
        spec = request.specification
        
        # Extract what we're testing
        test_target = self._extract_test_target(spec)
        
        code = f'''import pytest


class Test{test_target.title().replace(" ", "")}:
    """Tests for {test_target}."""
    
    def test_basic_functionality(self):
        """Test basic functionality."""
        # Arrange
        # TODO: Set up test data
        
        # Act
        # TODO: Call the function/method
        
        # Assert
        # TODO: Verify results
        assert True  # Placeholder
    
    def test_edge_cases(self):
        """Test edge cases."""
        # TODO: Add edge case tests
        pass
    
    def test_error_handling(self):
        """Test error handling."""
        # TODO: Test exception cases
        pass
'''
        return code.strip()
    
    def _generate_module(self, request: GenerationRequest) -> str:
        """Generate a module from specification."""
        spec = request.specification
        
        # Extract module name
        module_name = self._extract_module_name(spec)
        
        code = f'''"""
{module_name}

{self._create_docstring(spec)}

Usage:
    from {module_name.lower().replace(" ", "_")} import main
    result = main()
"""

from typing import Any, Optional


# ═══════════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════════

VERSION = "1.0.0"


# ═══════════════════════════════════════════════════════════════
# MAIN IMPLEMENTATION
# ═══════════════════════════════════════════════════════════════

def main() -> None:
    """Main entry point."""
    # TODO: Implement main functionality
    pass


# ═══════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═══════════════════════════════════════════════════════════════

__all__ = [
    'VERSION',
    'main',
]


if __name__ == "__main__":
    main()
'''
        return code.strip()
    
    def _generate_script(self, request: GenerationRequest) -> str:
        """Generate a script from specification."""
        spec = request.specification
        
        code = f'''#!/usr/bin/env python3
"""
Script: {self._create_docstring(spec)[:50]}...

Generated script based on specification.
"""

import sys


def main():
    """Main function."""
    # TODO: Implement based on specification:
    # {spec}
    print("Script executed successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''
        return code.strip()
    
    def _refactor_code(self, request: GenerationRequest) -> str:
        """Refactor existing code."""
        if not request.context:
            return "# Error: No code context provided for refactoring"
        
        code = request.context
        
        # Apply refactoring patterns
        code = self._add_type_hints(code)
        code = self._improve_naming(code)
        code = self._add_docstrings(code)
        code = self._format_code(code)
        
        return code
    
    def _extract_function_name(self, spec: str) -> str:
        """Extract function name from specification."""
        # Look for patterns like "function that calculates", "create a X function"
        patterns = [
            r'function\s+(?:that\s+)?(?:called\s+)?(\w+)',
            r'create\s+(?:a\s+)?(\w+)\s+function',
            r'(\w+)\s+function',
            r'function\s+to\s+(\w+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, spec)
            if match:
                name = match.group(1)
                # Convert to snake_case
                return self._to_snake_case(name)
        
        # Default name
        return 'generated_function'
    
    def _extract_class_name(self, spec: str) -> str:
        """Extract class name from specification."""
        patterns = [
            r'class\s+(?:called\s+)?(\w+)',
            r'create\s+(?:a\s+)?(\w+)\s+class',
            r'(\w+)\s+class',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, spec)
            if match:
                name = match.group(1)
                # Convert to PascalCase
                return self._to_pascal_case(name)
        
        return 'GeneratedClass'
    
    def _extract_test_target(self, spec: str) -> str:
        """Extract what we're testing from specification."""
        patterns = [
            r'test\s+(?:for\s+)?(\w+)',
            r'tests?\s+(?:the\s+)?(\w+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, spec.lower())
            if match:
                return match.group(1)
        
        return 'Component'
    
    def _extract_module_name(self, spec: str) -> str:
        """Extract module name from specification."""
        patterns = [
            r'module\s+(?:called\s+)?(\w+)',
            r'create\s+(?:a\s+)?(\w+)\s+module',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, spec.lower())
            if match:
                return match.group(1).title()
        
        return 'GeneratedModule'
    
    def _extract_parameters(self, spec: str) -> tuple:
        """Extract parameters from specification."""
        params = []
        param_docs = {}
        
        # Look for parameter patterns
        param_patterns = [
            r'takes?\s+(\w+)',
            r'with\s+(\w+)',
            r'given\s+(\w+)',
            r'parameter\s+(\w+)',
        ]
        
        for pattern in param_patterns:
            matches = re.findall(pattern, spec)
            for match in matches:
                if match not in ['a', 'an', 'the', 'and', 'or']:
                    param_name = self._to_snake_case(match)
                    if param_name not in params:
                        params.append(param_name)
                        param_docs[param_name] = f"The {match} parameter"
        
        return params, param_docs
    
    def _extract_return_type(self, spec: str) -> tuple:
        """Extract return type from specification."""
        if 'return' in spec.lower():
            if 'list' in spec.lower():
                return 'List', 'List of results'
            elif 'dict' in spec.lower():
                return 'Dict', 'Dictionary result'
            elif 'bool' in spec.lower():
                return 'bool', 'Boolean result'
            elif 'int' in spec.lower() or 'number' in spec.lower():
                return 'int', 'Integer result'
            elif 'str' in spec.lower() or 'string' in spec.lower():
                return 'str', 'String result'
        return 'Any', 'Result value'
    
    def _generate_function_body(self, spec: str, name: str, params: List[str]) -> str:
        """Generate function body based on specification."""
        indent = "    "
        
        # Generate placeholder implementation
        if 'fibonacci' in spec.lower():
            return f'''{indent}if n <= 1:
{indent}    return n
{indent}return {name}(n - 1) + {name}(n - 2)'''
        
        elif 'factorial' in spec.lower():
            return f'''{indent}if n <= 1:
{indent}    return 1
{indent}return n * {name}(n - 1)'''
        
        elif 'sum' in spec.lower():
            return f'''{indent}return sum(values)'''
        
        elif 'sort' in spec.lower():
            return f'''{indent}return sorted(items)'''
        
        elif 'filter' in spec.lower():
            return f'''{indent}return [item for item in items if condition(item)]'''
        
        else:
            # Generic placeholder
            param_str = ', '.join(params) if params else ''
            return f'''{indent}# TODO: Implement {name}
{indent}# Specification: {spec[:50]}...
{indent}raise NotImplementedError("Implementation pending")'''
    
    def _create_docstring(self, spec: str) -> str:
        """Create a docstring from specification."""
        # Clean up the specification
        doc = spec.strip()
        doc = doc[0].upper() + doc[1:] if doc else "Generated code"
        
        # Ensure it ends with a period
        if not doc.endswith('.'):
            doc += '.'
        
        return doc
    
    def _to_snake_case(self, name: str) -> str:
        """Convert name to snake_case."""
        # Insert underscore before uppercase letters
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()
    
    def _to_pascal_case(self, name: str) -> str:
        """Convert name to PascalCase."""
        words = re.split(r'[_\s]+', name)
        return ''.join(word.capitalize() for word in words)
    
    def _validate_syntax(self, code: str) -> List[str]:
        """Validate Python syntax."""
        warnings = []
        try:
            compile(code, '<string>', 'exec')
        except SyntaxError as e:
            warnings.append(f"Syntax error at line {e.lineno}: {e.msg}")
        return warnings
    
    def _add_type_hints(self, code: str) -> str:
        """Add type hints to code (placeholder)."""
        return code
    
    def _improve_naming(self, code: str) -> str:
        """Improve variable naming (placeholder)."""
        return code
    
    def _add_docstrings(self, code: str) -> str:
        """Add docstrings where missing (placeholder)."""
        return code
    
    def _format_code(self, code: str) -> str:
        """Format code (placeholder)."""
        return code


# ═════════════════════════════════════════════════════════════
# CODER MODULE
# ═════════════════════════════════════════════════════════════

class CoderModul:
    """
    Code generation module.
    
    Provides code generation and refactoring capabilities.
    Integrates with Analyzer for quality validation.
    
    Example:
        >>> coder = CoderModul(config, logger)
        >>> result = coder.generate_code("Create a fibonacci function")
        >>> print(result.code)
        >>> print(f"Quality: {result.quality_score}")
    """
    
    def __init__(
        self,
        config: Config,
        logger: BALogger,
        analyzer: Optional[Any] = None,  # AnalyzerModul
        cache: Optional[MemoryCache] = None,
        performance_tracker: Optional[PerformanceTracker] = None
    ):
        """
        Initialize Coder module.
        
        Args:
            config: Configuration
            logger: Logger instance
            analyzer: Optional Analyzer for quality checks
            cache: Optional cache
            performance_tracker: Optional performance tracker
        """
        self._config = config
        self._logger = logger.with_context(module='coder')
        self._analyzer = analyzer
        self._cache = cache or MemoryCache(max_size=50, default_ttl=600)
        self._perf = performance_tracker or PerformanceTracker()
        
        # Language generators
        self._generators = {
            'python': PythonGenerator(self._logger)
        }
        
        # Statistics
        self._stats = {
            'total_generations': 0,
            'successful_generations': 0,
            'failed_generations': 0,
            'by_type': {},
            'by_language': {},
        }
        
        self._logger.info("Coder module initialized")
    
    def generate_code(
        self,
        specification: str,
        language: str = 'python',
        generation_type: GenerationType = GenerationType.FUNCTION,
        style: CodeStyle = CodeStyle.DOCUMENTED,
        context: Optional[str] = None,
        constraints: Optional[List[str]] = None,
        validate: bool = True
    ) -> GenerationResult:
        """
        Generate code from specification.
        
        Args:
            specification: What to generate
            language: Target language
            generation_type: Type of code to generate
            style: Code style preference
            context: Existing code context
            constraints: Additional constraints
            validate: Whether to validate with Analyzer
            
        Returns:
            Generation result with code
        """
        self._stats['total_generations'] += 1
        
        # Create request
        request = GenerationRequest(
            specification=specification,
            language=language,
            generation_type=generation_type,
            style=style,
            context=context,
            constraints=constraints or []
        )
        
        # Get generator
        if language not in self._generators:
            self._stats['failed_generations'] += 1
            return GenerationResult(
                success=False,
                code='',
                language=language,
                generation_type=generation_type,
                warnings=[f"Unsupported language: {language}"]
            )
        
        generator = self._generators[language]
        
        # Generate code
        with self._perf.measure(f"generate_{language}_{generation_type.value}"):
            result = generator.generate(request)
        
        # Update statistics
        if result.success:
            self._stats['successful_generations'] += 1
        else:
            self._stats['failed_generations'] += 1
        
        self._stats['by_type'][generation_type.value] = \
            self._stats['by_type'].get(generation_type.value, 0) + 1
        self._stats['by_language'][language] = \
            self._stats['by_language'].get(language, 0) + 1
        
        # Validate with Analyzer if available
        if validate and result.success and self._analyzer:
            try:
                analysis = self._analyzer.analyze_code(result.code, language)
                result.quality_score = analysis.quality_score
                result.warnings.extend([i.message for i in analysis.issues])
            except Exception as e:
                self._logger.warning(f"Analysis failed: {e}")
        
        self._logger.info(
            f"Code generated",
            extra={
                'language': language,
                'type': generation_type.value,
                'success': result.success,
                'quality': result.quality_score,
                'lines': result.metadata.get('lines', 0)
            }
        )
        
        return result
    
    def generate_function(
        self,
        specification: str,
        language: str = 'python',
        style: CodeStyle = CodeStyle.DOCUMENTED,
        validate: bool = True
    ) -> GenerationResult:
        """Convenience method to generate a function."""
        return self.generate_code(
            specification=specification,
            language=language,
            generation_type=GenerationType.FUNCTION,
            style=style,
            validate=validate
        )
    
    def generate_class(
        self,
        specification: str,
        language: str = 'python',
        style: CodeStyle = CodeStyle.DOCUMENTED
    ) -> GenerationResult:
        """Convenience method to generate a class."""
        return self.generate_code(
            specification=specification,
            language=language,
            generation_type=GenerationType.CLASS,
            style=style
        )
    
    def generate_test(
        self,
        specification: str,
        language: str = 'python'
    ) -> GenerationResult:
        """Convenience method to generate tests."""
        return self.generate_code(
            specification=specification,
            language=language,
            generation_type=GenerationType.TEST,
            style=CodeStyle.DOCUMENTED
        )
    
    def refactor(
        self,
        code: str,
        specification: str = "Improve code quality",
        language: str = 'python'
    ) -> GenerationResult:
        """Refactor existing code."""
        return self.generate_code(
            specification=specification,
            language=language,
            generation_type=GenerationType.REFACTOR,
            context=code
        )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get coder statistics."""
        return {
            **self._stats,
            'success_rate': (
                self._stats['successful_generations'] / self._stats['total_generations']
                if self._stats['total_generations'] > 0 else 0
            ),
            'supported_languages': list(self._generators.keys()),
            'supported_types': [t.value for t in GenerationType],
        }


# ═════════════════════════════════════════════════════════════
# MODULE EXPORTS
# ═════════════════════════════════════════════════════════════

__all__ = [
    'GenerationType',
    'CodeStyle',
    'GenerationRequest',
    'GenerationResult',
    'PythonTemplates',
    'PythonGenerator',
    'CoderModul',
]
