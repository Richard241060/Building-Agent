"""Helper functions for integrating V4 with V3."""

from typing import Dict
from .models import Architecture


def validate_phase1_components() -> None:
    """
    Validate that Phase 1 components exist.

    Raises:
        ImportError: If Phase 1 components are missing
    """
    missing = []

    # Try importing each required component
    try:
        from . import multi_architecture_selector
    except ImportError:
        missing.append('multi_architecture_selector')

    try:
        from . import architecture_scorer
    except ImportError:
        missing.append('architecture_scorer')

    try:
        from . import scoring_criteria
    except ImportError:
        missing.append('scoring_criteria')

    try:
        from . import selection_strategies
    except ImportError:
        missing.append('selection_strategies')

    try:
        from . import models
    except ImportError:
        missing.append('models')

    if missing:
        raise ImportError(
            f"Phase 1 components not found: {', '.join(missing)}\n"
            f"Please ensure Phase 1 was built successfully."
        )


def format_architecture_for_code_gen(arch: Architecture) -> str:
    """
    Format architecture for code generation prompt.

    Args:
        arch: Selected architecture object

    Returns:
        Formatted architecture text ready for code generation
    """
    # Build file structure visualization
    file_structure_text = _format_file_structure(arch.file_structure)

    formatted = f"""SELECTED ARCHITECTURE:

{arch.description}

FILE STRUCTURE:
{file_structure_text}

COMPONENTS:
{_format_list(arch.components)}

DEPENDENCIES:
{_format_list(arch.dependencies)}

ESTIMATED COMPLEXITY: {arch.estimated_complexity}

IMPLEMENTATION NOTES:
- Follow the file structure exactly as specified
- Implement all components listed above
- Use the specified dependencies
- Maintain clean separation of concerns
"""
    return formatted


def merge_architecture_comparison_to_result(
    result: Dict,
    comparison_data: Dict
) -> Dict:
    """
    Add architecture comparison data to build result.

    Args:
        result: Build result dictionary
        comparison_data: Comparison data from multi-arch selection

    Returns:
        Updated result dictionary with comparison data
    """
    result['architecture_comparison'] = comparison_data

    # Add summary statistics
    result['architecture_summary'] = {
        'total_variants': comparison_data['n_architectures'],
        'selected_variant': comparison_data['selected_index'] + 1,
        'selection_strategy': comparison_data['selection_strategy'],
        'selected_score': comparison_data['architectures'][
            comparison_data['selected_index']
        ]['score']
    }

    return result


def _format_file_structure(file_structure: Dict[str, list]) -> str:
    """
    Format file structure dictionary as tree.

    Args:
        file_structure: Dictionary of directory -> files

    Returns:
        Formatted tree string
    """
    lines = []
    for directory, files in file_structure.items():
        lines.append(f"{directory}/")
        for file in files:
            lines.append(f"  ├── {file}")
    return "\n".join(lines)


def _format_list(items: list) -> str:
    """
    Format list items with bullet points.

    Args:
        items: List of strings

    Returns:
        Formatted string with bullet points
    """
    if not items:
        return "- None"
    return "\n".join(f"- {item}" for item in items)


def extract_architecture_metadata(arch: Architecture) -> Dict:
    """
    Extract metadata from architecture for reporting.

    Args:
        arch: Architecture object

    Returns:
        Dictionary with metadata
    """
    return {
        'total_files': sum(len(files) for files in arch.file_structure.values()),
        'total_components': len(arch.components),
        'total_dependencies': len(arch.dependencies),
        'complexity': arch.estimated_complexity,
        'tokens': arch.tokens,
        'timestamp': arch.timestamp.isoformat()
    }


def compare_architectures_summary(
    comparison_data: Dict
) -> str:
    """
    Generate human-readable summary of architecture comparison.

    Args:
        comparison_data: Comparison data from multi-arch selection

    Returns:
        Formatted summary string
    """
    lines = [
        f"Architecture Comparison Summary",
        f"{'='*50}",
        f"Total Variants: {comparison_data['n_architectures']}",
        f"Selection Strategy: {comparison_data['selection_strategy']}",
        f"Selected: Architecture #{comparison_data['selected_index'] + 1}",
        f"",
        f"Score Breakdown:"
    ]

    for arch in comparison_data['architectures']:
        selected_marker = "✓" if arch['selected'] else " "
        lines.append(
            f"  [{selected_marker}] Architecture #{arch['index']}: "
            f"{arch['score']:.1f}/100"
        )

    return "\n".join(lines)


def validate_architecture_format(arch: Architecture) -> bool:
    """
    Validate that architecture has required fields.

    Args:
        arch: Architecture to validate

    Returns:
        True if valid, False otherwise
    """
    required_fields = [
        'description',
        'components',
        'file_structure',
        'dependencies',
        'estimated_complexity'
    ]

    for field in required_fields:
        if not hasattr(arch, field):
            return False

        value = getattr(arch, field)
        if value is None:
            return False

    return True
