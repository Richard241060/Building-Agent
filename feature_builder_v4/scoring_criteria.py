"""Scoring criteria implementations."""

from .models import Architecture


def score_completeness(arch: Architecture) -> float:
    """
    Score architecture completeness (0-100).

    Criteria:
    - Components mentioned (+20)
    - Dependencies listed (+20)
    - File structure present (+20)
    - Error handling mentioned (+20)
    - Testing approach mentioned (+20)

    Args:
        arch: Architecture to score

    Returns:
        Completeness score (0-100)
    """
    score = 0.0
    text = arch.description.lower()

    # Components
    if arch.components and len(arch.components) > 0:
        score += 20

    # Dependencies
    if arch.dependencies and len(arch.dependencies) > 0:
        score += 20
    elif "depend" in text or "require" in text:
        score += 10

    # File structure
    if arch.file_structure and len(arch.file_structure) > 0:
        score += 20
    elif "file" in text or "structure" in text:
        score += 10

    # Error handling
    if "error" in text or "exception" in text or "handling" in text:
        score += 20

    # Testing
    if "test" in text or "testing" in text:
        score += 20

    return min(score, 100.0)


def score_clarity(arch: Architecture) -> float:
    """
    Score architecture clarity (0-100).

    Criteria:
    - Concrete file names (+30)
    - Clear descriptions (+25)
    - Unambiguous dependencies (+25)
    - Consistent terminology (+20)

    Args:
        arch: Architecture to score

    Returns:
        Clarity score (0-100)
    """
    score = 0.0
    text = arch.description

    # Concrete file names (look for .py, .yaml, etc)
    if ".py" in text or ".yaml" in text or ".json" in text:
        score += 30

    # Clear descriptions (length and structure)
    if len(text) > 200:  # Reasonable detail
        score += 15
    if len(arch.components) >= 3:  # Multiple components
        score += 10

    # Unambiguous dependencies
    if arch.dependencies:
        score += 25

    # Consistent terminology (no excessive variation)
    words = text.lower().split()
    if words:
        unique_ratio = len(set(words)) / len(words)
        if unique_ratio < 0.7:  # Good repetition = consistency
            score += 20

    return min(score, 100.0)


def score_modularity(arch: Architecture) -> float:
    """
    Score architecture modularity (0-100).

    Criteria:
    - Separation of concerns (+30)
    - Minimal coupling (+25)
    - Single responsibility (+25)
    - Reusable components (+20)

    Args:
        arch: Architecture to score

    Returns:
        Modularity score (0-100)
    """
    score = 0.0
    text = arch.description.lower()

    # Separation of concerns
    if len(arch.components) >= 3:
        score += 30
    elif len(arch.components) >= 2:
        score += 15

    # Minimal coupling
    if "interface" in text or "abstraction" in text:
        score += 25
    elif "decouple" in text or "separate" in text:
        score += 15

    # Single responsibility
    if len(arch.components) >= 4:  # Multiple focused components
        score += 25
    elif len(arch.components) >= 2:
        score += 12

    # Reusable components
    if "reusable" in text or "utility" in text or "helper" in text:
        score += 20
    elif "shared" in text or "common" in text:
        score += 10

    return min(score, 100.0)


def score_testability(arch: Architecture) -> float:
    """
    Score architecture testability (0-100).

    Criteria:
    - Isolated components (+30)
    - Mockable dependencies (+25)
    - Test strategy mentioned (+25)
    - Clear interfaces (+20)

    Args:
        arch: Architecture to score

    Returns:
        Testability score (0-100)
    """
    score = 0.0
    text = arch.description.lower()

    # Isolated components
    if len(arch.components) >= 2:
        score += 30

    # Mockable dependencies
    if "interface" in text or "dependency injection" in text:
        score += 25
    elif "mock" in text or "stub" in text:
        score += 15

    # Test strategy
    if "test" in text:
        score += 25

    # Clear interfaces
    if "api" in text or "interface" in text or "method" in text:
        score += 20
    elif "function" in text or "class" in text:
        score += 10

    return min(score, 100.0)


def score_security(arch: Architecture) -> float:
    """
    Score security considerations (0-100).

    Criteria:
    - Error handling (+30)
    - Input validation (+25)
    - Security mentioned (+25)
    - Logging/monitoring (+20)

    Args:
        arch: Architecture to score

    Returns:
        Security score (0-100)
    """
    score = 0.0
    text = arch.description.lower()

    # Error handling
    if "error" in text or "exception" in text:
        score += 30
    elif "handle" in text or "catch" in text:
        score += 15

    # Input validation
    if "validat" in text or "sanitiz" in text or "check" in text:
        score += 25
    elif "verify" in text or "ensure" in text:
        score += 12

    # Security
    if "security" in text or "auth" in text or "encrypt" in text:
        score += 25
    elif "safe" in text or "secure" in text:
        score += 12

    # Logging
    if "log" in text or "monitor" in text or "track" in text:
        score += 20
    elif "audit" in text or "record" in text:
        score += 10

    return min(score, 100.0)


def score_maintainability(arch: Architecture) -> float:
    """
    Score maintainability (0-100).

    Criteria:
    - Configuration management (+25)
    - Documentation approach (+25)
    - Code organization (+25)
    - Extensibility (+25)

    Args:
        arch: Architecture to score

    Returns:
        Maintainability score (0-100)
    """
    score = 0.0
    text = arch.description.lower()

    # Configuration
    if "config" in text or "settings" in text:
        score += 25
    elif "option" in text or "parameter" in text:
        score += 12

    # Documentation
    if "doc" in text or "comment" in text or "readme" in text:
        score += 25
    elif "describe" in text or "explain" in text:
        score += 12

    # Organization
    if arch.file_structure and len(arch.file_structure) >= 2:  # Multiple directories
        score += 25
    elif arch.file_structure:
        score += 12

    # Extensibility
    if "extend" in text or "plugin" in text or "modular" in text:
        score += 25
    elif "flexible" in text or "adapt" in text:
        score += 12

    return min(score, 100.0)