"""
BA Modules - Analyzer

The Analyzer module is responsible for code analysis and quality assessment.
It handles:
- Code parsing and AST analysis
- Pattern recognition (best practices, anti-patterns)
- Complexity metrics (cyclomatic complexity, maintainability index)
- Quality scoring
- Improvement suggestions

Design:
- Supports multiple languages (Python primary, extensible)
- Uses Foundation services (Config, Logging, Cache)
- Provides actionable feedback
- Integrates with Memory for learning patterns

Usage:
    from ba_components.modules import AnalyzerModul
    
    analyzer = AnalyzerModul(config, logger, cache)
    result = analyzer.analyze_code(code, language='python')
    print(result.quality_score, result.suggestions)
"""

from typing import Dict, Any, Optional, List, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import ast
import re

from ba_components.core import (
    Config,
    BALogger,
    MemoryCache,
    PerformanceTracker,
)


# ═════════════════════════════════════════════════════════════
# ANALYSIS TYPES
# ═════════════════════════════════════════════════════════════

class SeverityLevel(Enum):
    """Severity level for issues."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class IssueCategory(Enum):
    """Category of code issue."""
    COMPLEXITY = "complexity"
    STYLE = "style"
    PERFORMANCE = "performance"
    SECURITY = "security"
    MAINTAINABILITY = "maintainability"
    BEST_PRACTICE = "best_practice"


@dataclass
class CodeIssue:
    """Represents a code issue found during analysis."""
    category: IssueCategory
    severity: SeverityLevel
    message: str
    line: Optional[int] = None
    column: Optional[int] = None
    suggestion: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'category': self.category.value,
            'severity': self.severity.value,
            'message': self.message,
            'line': self.line,
            'column': self.column,
            'suggestion': self.suggestion,
        }


@dataclass
class QualityMetrics:
    """Code quality metrics."""
    lines_of_code: int = 0
    complexity_score: float = 0.0
    maintainability_index: float = 100.0
    comment_ratio: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'lines_of_code': self.lines_of_code,
            'complexity_score': round(self.complexity_score, 2),
            'maintainability_index': round(self.maintainability_index, 2),
            'comment_ratio': round(self.comment_ratio, 2),
        }


@dataclass
class AnalysisResult:
    """Result of code analysis."""
    language: str
    quality_score: float  # 0-100
    metrics: QualityMetrics
    issues: List[CodeIssue] = field(default_factory=list)
    patterns_found: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def get_issues_by_severity(self, severity: SeverityLevel) -> List[CodeIssue]:
        """Get issues of a specific severity."""
        return [i for i in self.issues if i.severity == severity]
    
    def get_issues_by_category(self, category: IssueCategory) -> List[CodeIssue]:
        """Get issues of a specific category."""
        return [i for i in self.issues if i.category == category]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'language': self.language,
            'quality_score': round(self.quality_score, 2),
            'metrics': self.metrics.to_dict(),
            'issues': [i.to_dict() for i in self.issues],
            'patterns_found': self.patterns_found,
            'suggestions': self.suggestions,
            'timestamp': self.timestamp.isoformat(),
            'summary': {
                'total_issues': len(self.issues),
                'critical': len(self.get_issues_by_severity(SeverityLevel.CRITICAL)),
                'errors': len(self.get_issues_by_severity(SeverityLevel.ERROR)),
                'warnings': len(self.get_issues_by_severity(SeverityLevel.WARNING)),
            }
        }


# ═════════════════════════════════════════════════════════════
# PYTHON CODE ANALYZER
# ═════════════════════════════════════════════════════════════

class PythonAnalyzer:
    """
    Analyzer for Python code.
    
    Performs:
    - AST-based analysis
    - Complexity calculations
    - Style checking
    - Pattern detection
    """
    
    def __init__(self, logger: BALogger):
        """
        Initialize Python analyzer.
        
        Args:
            logger: Logger instance
        """
        self._logger = logger
    
    def analyze(self, code: str) -> AnalysisResult:
        """
        Analyze Python code.
        
        Args:
            code: Python source code
            
        Returns:
            Analysis result
        """
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return AnalysisResult(
                language='python',
                quality_score=0.0,
                metrics=QualityMetrics(),
                issues=[CodeIssue(
                    category=IssueCategory.STYLE,
                    severity=SeverityLevel.CRITICAL,
                    message=f"Syntax error: {e}",
                    line=e.lineno,
                )]
            )
        
        # Calculate metrics
        metrics = self._calculate_metrics(code, tree)
        
        # Find issues
        issues = []
        issues.extend(self._check_complexity(tree))
        issues.extend(self._check_style(code))
        issues.extend(self._check_best_practices(tree))
        
        # Find patterns
        patterns = self._detect_patterns(tree)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(issues, metrics)
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(metrics, issues)
        
        return AnalysisResult(
            language='python',
            quality_score=quality_score,
            metrics=metrics,
            issues=issues,
            patterns_found=patterns,
            suggestions=suggestions
        )
    
    def _calculate_metrics(self, code: str, tree: ast.AST) -> QualityMetrics:
        """Calculate code metrics."""
        lines = code.split('\n')
        loc = len([l for l in lines if l.strip() and not l.strip().startswith('#')])
        
        # Comment ratio
        comment_lines = len([l for l in lines if l.strip().startswith('#')])
        comment_ratio = comment_lines / max(loc, 1)
        
        # Complexity (simplified McCabe)
        complexity = self._calculate_complexity(tree)
        
        # Maintainability index (simplified)
        mi = max(0, 100 - (complexity * 2) - (loc / 10))
        
        return QualityMetrics(
            lines_of_code=loc,
            complexity_score=complexity,
            maintainability_index=mi,
            comment_ratio=comment_ratio
        )
    
    def _calculate_complexity(self, tree: ast.AST) -> float:
        """Calculate cyclomatic complexity."""
        complexity = 1.0  # Base complexity
        
        for node in ast.walk(tree):
            # Count decision points
            if isinstance(node, (ast.If, ast.While, ast.For, ast.ExceptHandler)):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
        
        return complexity
    
    def _check_complexity(self, tree: ast.AST) -> List[CodeIssue]:
        """Check for complexity issues."""
        issues = []
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_complexity = self._function_complexity(node)
                if func_complexity > 10:
                    issues.append(CodeIssue(
                        category=IssueCategory.COMPLEXITY,
                        severity=SeverityLevel.WARNING,
                        message=f"Function '{node.name}' has high complexity ({func_complexity})",
                        line=node.lineno,
                        suggestion="Consider breaking into smaller functions"
                    ))
        
        return issues
    
    def _function_complexity(self, func_node: ast.FunctionDef) -> int:
        """Calculate complexity of a function."""
        complexity = 1
        for node in ast.walk(func_node):
            if isinstance(node, (ast.If, ast.While, ast.For)):
                complexity += 1
        return complexity
    
    def _check_style(self, code: str) -> List[CodeIssue]:
        """Check style issues."""
        issues = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines, 1):
            # Line length
            if len(line) > 120:
                issues.append(CodeIssue(
                    category=IssueCategory.STYLE,
                    severity=SeverityLevel.INFO,
                    message="Line exceeds 120 characters",
                    line=i,
                    suggestion="Break into multiple lines"
                ))
            
            # Trailing whitespace
            if line.rstrip() != line:
                issues.append(CodeIssue(
                    category=IssueCategory.STYLE,
                    severity=SeverityLevel.INFO,
                    message="Trailing whitespace",
                    line=i
                ))
        
        return issues
    
    def _check_best_practices(self, tree: ast.AST) -> List[CodeIssue]:
        """Check for best practice violations."""
        issues = []
        
        for node in ast.walk(tree):
            # Bare except
            if isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    issues.append(CodeIssue(
                        category=IssueCategory.BEST_PRACTICE,
                        severity=SeverityLevel.WARNING,
                        message="Bare 'except' clause",
                        line=node.lineno,
                        suggestion="Catch specific exceptions"
                    ))
            
            # Unused variables (simplified check)
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        if target.id.startswith('_') and not target.id.startswith('__'):
                            # Likely intentionally unused
                            pass
        
        return issues
    
    def _detect_patterns(self, tree: ast.AST) -> List[str]:
        """Detect code patterns."""
        patterns = []
        
        has_classes = any(isinstance(n, ast.ClassDef) for n in ast.walk(tree))
        has_async = any(isinstance(n, (ast.AsyncFunctionDef, ast.AsyncWith, ast.AsyncFor)) 
                       for n in ast.walk(tree))
        has_decorators = any(isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.decorator_list 
                           for n in ast.walk(tree))
        
        if has_classes:
            patterns.append("object_oriented")
        if has_async:
            patterns.append("async_programming")
        if has_decorators:
            patterns.append("decorator_pattern")
        
        return patterns
    
    def _generate_suggestions(
        self,
        issues: List[CodeIssue],
        metrics: QualityMetrics
    ) -> List[str]:
        """Generate improvement suggestions."""
        suggestions = []
        
        # High complexity
        if metrics.complexity_score > 15:
            suggestions.append("Consider refactoring to reduce complexity")
        
        # Low comment ratio
        if metrics.comment_ratio < 0.1:
            suggestions.append("Add more comments to improve code documentation")
        
        # Many issues
        critical_count = len([i for i in issues if i.severity == SeverityLevel.CRITICAL])
        if critical_count > 0:
            suggestions.append(f"Fix {critical_count} critical issues first")
        
        return suggestions
    
    def _calculate_quality_score(
        self,
        metrics: QualityMetrics,
        issues: List[CodeIssue]
    ) -> float:
        """Calculate overall quality score (0-100)."""
        score = 100.0
        
        # Deduct for issues
        for issue in issues:
            if issue.severity == SeverityLevel.CRITICAL:
                score -= 20
            elif issue.severity == SeverityLevel.ERROR:
                score -= 10
            elif issue.severity == SeverityLevel.WARNING:
                score -= 5
            elif issue.severity == SeverityLevel.INFO:
                score -= 1
        
        # Deduct for complexity
        if metrics.complexity_score > 20:
            score -= (metrics.complexity_score - 20) * 2
        
        # Bonus for comments
        if metrics.comment_ratio > 0.2:
            score += 5
        
        return max(0, min(100, score))


# ═════════════════════════════════════════════════════════════
# ANALYZER MODULE
# ═════════════════════════════════════════════════════════════

class AnalyzerModul:
    """
    Code analyzer module.
    
    Provides code analysis across multiple languages.
    Currently supports Python with extensibility for other languages.
    
    Example:
        >>> analyzer = AnalyzerModul(config, logger)
        >>> result = analyzer.analyze_code(code, language='python')
        >>> print(f"Quality: {result.quality_score}")
        >>> for issue in result.issues:
        ...     print(f"  - {issue.message}")
    """
    
    def __init__(
        self,
        config: Config,
        logger: BALogger,
        cache: Optional[MemoryCache] = None,
        performance_tracker: Optional[PerformanceTracker] = None
    ):
        """
        Initialize Analyzer module.
        
        Args:
            config: Configuration
            logger: Logger instance
            cache: Optional cache for analysis results
            performance_tracker: Optional performance tracker
        """
        self._config = config
        self._logger = logger.with_context(module='analyzer')
        self._cache = cache or MemoryCache(max_size=50, default_ttl=600)
        self._perf = performance_tracker or PerformanceTracker()
        
        # Language analyzers
        self._analyzers = {
            'python': PythonAnalyzer(self._logger)
        }
        
        # Statistics
        self._stats = {
            'total_analyses': 0,
            'cache_hits': 0,
            'by_language': {},
        }
        
        self._logger.info("Analyzer module initialized")
    
    def analyze_code(
        self,
        code: str,
        language: str = 'python',
        use_cache: bool = True
    ) -> AnalysisResult:
        """
        Analyze code.
        
        Args:
            code: Source code to analyze
            language: Programming language
            use_cache: Whether to use cached results
            
        Returns:
            Analysis result
        """
        self._stats['total_analyses'] += 1
        self._stats['by_language'][language] = \
            self._stats['by_language'].get(language, 0) + 1
        
        # Check cache
        if use_cache:
            cache_key = self._make_cache_key(code, language)
            cached = self._cache.get(cache_key)
            if cached:
                self._stats['cache_hits'] += 1
                self._logger.info(
                    f"Cache hit for code analysis",
                    extra={'language': language, 'cached': True}
                )
                return cached
        
        # Get analyzer
        if language not in self._analyzers:
            self._logger.error(f"Unsupported language: {language}")
            return AnalysisResult(
                language=language,
                quality_score=0.0,
                metrics=QualityMetrics(),
                issues=[CodeIssue(
                    category=IssueCategory.STYLE,
                    severity=SeverityLevel.ERROR,
                    message=f"Unsupported language: {language}"
                )]
            )
        
        analyzer = self._analyzers[language]
        
        # Analyze
        with self._perf.measure(f"analyze_{language}"):
            result = analyzer.analyze(code)
        
        # Cache result
        if use_cache:
            cache_key = self._make_cache_key(code, language)
            self._cache.set(cache_key, result)
        
        self._logger.info(
            f"Code analyzed",
            extra={
                'language': language,
                'quality_score': round(result.quality_score, 2),
                'issues': len(result.issues)
            }
        )
        
        return result
    
    def _make_cache_key(self, code: str, language: str) -> str:
        """Generate cache key."""
        import hashlib
        code_hash = hashlib.md5(code.encode()).hexdigest()
        return f"analysis:{language}:{code_hash}"
    
    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics."""
        cache_stats = self._cache.get_stats()
        
        return {
            **self._stats,
            'cache_hit_rate': (
                self._stats['cache_hits'] / self._stats['total_analyses']
                if self._stats['total_analyses'] > 0 else 0
            ),
            'cache_stats': cache_stats,
            'supported_languages': list(self._analyzers.keys()),
        }


# ============================================================
# MODULE EXPORTS
# ============================================================

__all__ = [
    'SeverityLevel',
    'IssueCategory',
    'CodeIssue',
    'QualityMetrics',
    'AnalysisResult',
    'PythonAnalyzer',
    'AnalyzerModul',
]
