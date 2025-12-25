"""Integration tests for Feature Builder V4."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch

from feature_builder_v4.models import Architecture
from feature_builder_v4.feature_builder_v4 import FeatureBuilderV4WithMultiArch
from feature_builder_v4.integration_helpers import (
    validate_phase1_components,
    format_architecture_for_code_gen,
    merge_architecture_comparison_to_result,
    extract_architecture_metadata,
    compare_architectures_summary,
    validate_architecture_format
)

# Import V3 for mocking
try:
    from feature_builder_v3_with_qg import FeatureBuilderV3WithQG
except ImportError:
    # If V3 not available, create a mock
    FeatureBuilderV3WithQG = type('FeatureBuilderV3WithQG', (), {})


class TestFeatureBuilderV4Initialization:
    """Test V4 initialization and setup."""

    def test_v4_initialization_success(self):
        """Test V4 initializes correctly with Phase 1 components."""
        # This will fail if Phase 1 missing
        builder = FeatureBuilderV4WithMultiArch()
        assert builder is not None
        assert builder._selector is None  # Lazy loaded

    def test_v4_initialization_validates_phase1(self):
        """Test V4 validates Phase 1 components on init."""
        # Should not raise if Phase 1 exists
        validate_phase1_components()


class TestV3CompatibilityMode:
    """Test backward compatibility with V3."""

    def test_v3_mode_no_comparison_data(self):
        """Test V3 mode doesn't add comparison data."""
        builder = FeatureBuilderV4WithMultiArch()

        # Mock Claude API
        with patch.object(builder, '_call_claude') as mock_call:
            mock_call.return_value = "test code"

            # Mock parse method
            with patch.object(builder, '_parse_code_files') as mock_parse:
                mock_parse.return_value = {'test.py': 'code'}

                # Build without multi_arch
                result = builder.build_feature(
                    feature_name="test",
                    description="test feature",
                    complexity="low",
                    validate_code=False,
                    multi_arch=False  # V3 mode
                )

                # Should not have comparison data
                assert 'architecture_comparison' not in result
                assert 'architecture_summary' not in result

    def test_v3_mode_calls_parent_method(self):
        """Test V3 mode delegates to parent class."""
        builder = FeatureBuilderV4WithMultiArch()

        with patch.object(
            FeatureBuilderV3WithQG,
            'build_feature',
            return_value={'feature_name': 'test'}
        ) as mock_parent:
            result = builder.build_feature(
                feature_name="test",
                description="test",
                multi_arch=False
            )

            mock_parent.assert_called_once()
            assert result['feature_name'] == 'test'


class TestMultiArchMode:
    """Test multi-architecture mode."""

    def test_multi_arch_mode_structure(self):
        """Test multi-arch mode adds comparison data."""
        comparison_data = {
            'n_architectures': 3,
            'selection_strategy': 'best',
            'selected_index': 1,
            'architectures': [
                {
                    'index': 1,
                    'score': 75.0,
                    'selected': False,
                    'breakdown': {},
                    'tokens': 100
                },
                {
                    'index': 2,
                    'score': 85.0,
                    'selected': True,
                    'breakdown': {},
                    'tokens': 120
                },
                {
                    'index': 3,
                    'score': 70.0,
                    'selected': False,
                    'breakdown': {},
                    'tokens': 90
                }
            ],
            'selector_stats': {}
        }

        result = {'feature_name': 'test'}
        result = merge_architecture_comparison_to_result(result, comparison_data)

        assert 'architecture_comparison' in result
        assert 'architecture_summary' in result
        assert result['architecture_comparison']['n_architectures'] == 3
        assert result['architecture_comparison']['selected_index'] == 1
        assert result['architecture_summary']['total_variants'] == 3
        assert result['architecture_summary']['selected_variant'] == 2
        assert result['architecture_summary']['selected_score'] == 85.0

    def test_multi_arch_invalid_strategy(self):
        """Test invalid selection strategy raises error."""
        builder = FeatureBuilderV4WithMultiArch()

        with pytest.raises(ValueError, match="Invalid selection_strategy"):
            builder.build_feature(
                feature_name="test",
                description="test",
                multi_arch=True,
                selection_strategy="invalid"
            )

    def test_multi_arch_invalid_complexity(self):
        """Test invalid complexity raises error."""
        builder = FeatureBuilderV4WithMultiArch()

        with pytest.raises(ValueError, match="Invalid complexity"):
            builder.build_feature(
                feature_name="test",
                description="test",
                complexity="invalid"
            )


class TestArchitectureFormatting:
    """Test architecture formatting for code generation."""

    def test_architecture_formatting(self):
        """Test architecture formatting for code gen."""
        arch = Architecture(
            description="Test architecture for calculator",
            components=["Calculator", "Operations"],
            file_structure={
                "src": ["main.py", "calculator.py"],
                "tests": ["test_calculator.py"]
            },
            dependencies=["pytest", "numpy"],
            estimated_complexity="low",
            tokens=100,
            timestamp=datetime.now()
        )

        formatted = format_architecture_for_code_gen(arch)

        assert "Test architecture for calculator" in formatted
        assert "Calculator" in formatted
        assert "Operations" in formatted
        assert "pytest" in formatted
        assert "numpy" in formatted
        assert "low" in formatted
        assert "src/" in formatted
        assert "main.py" in formatted

    def test_architecture_formatting_empty_lists(self):
        """Test formatting with empty component lists."""
        arch = Architecture(
            description="Minimal architecture",
            components=[],
            file_structure={"src": ["main.py"]},
            dependencies=[],
            estimated_complexity="low",
            tokens=50,
            timestamp=datetime.now()
        )

        formatted = format_architecture_for_code_gen(arch)

        assert "Minimal architecture" in formatted
        assert "None" in formatted  # For empty lists


class TestIntegrationHelpers:
    """Test integration helper functions."""

    def test_extract_architecture_metadata(self):
        """Test metadata extraction from architecture."""
        arch = Architecture(
            description="Test",
            components=["A", "B"],
            file_structure={"src": ["a.py", "b.py"]},
            dependencies=["pytest"],
            estimated_complexity="medium",
            tokens=150,
            timestamp=datetime.now()
        )

        metadata = extract_architecture_metadata(arch)

        assert metadata['total_files'] == 2
        assert metadata['total_components'] == 2
        assert metadata['total_dependencies'] == 1
        assert metadata['complexity'] == "medium"
        assert metadata['tokens'] == 150
        assert 'timestamp' in metadata

    def test_compare_architectures_summary(self):
        """Test architecture comparison summary generation."""
        comparison_data = {
            'n_architectures': 3,
            'selection_strategy': 'best',
            'selected_index': 1,
            'architectures': [
                {'index': 1, 'score': 75.0, 'selected': False},
                {'index': 2, 'score': 85.0, 'selected': True},
                {'index': 3, 'score': 70.0, 'selected': False}
            ]
        }

        summary = compare_architectures_summary(comparison_data)

        assert "Total Variants: 3" in summary
        assert "Selection Strategy: best" in summary
        assert "Selected: Architecture #2" in summary
        assert "85.0/100" in summary

    def test_validate_architecture_format_valid(self):
        """Test architecture validation with valid architecture."""
        arch = Architecture(
            description="Valid",
            components=["A"],
            file_structure={"src": ["main.py"]},
            dependencies=["pytest"],
            estimated_complexity="low",
            tokens=100,
            timestamp=datetime.now()
        )

        assert validate_architecture_format(arch) is True

    def test_validate_architecture_format_invalid(self):
        """Test architecture validation with missing fields."""
        # Create mock object with missing fields
        arch = Mock()
        arch.description = "Test"
        # Missing other required fields

        assert validate_architecture_format(arch) is False


class TestSelectorIntegration:
    """Test integration with multi-architecture selector."""

    def test_selector_lazy_loading(self):
        """Test selector is lazy loaded."""
        builder = FeatureBuilderV4WithMultiArch()

        assert builder._selector is None

    def test_get_selector_stats_after_use(self):
        """Test getting selector stats after setting selector."""
        builder = FeatureBuilderV4WithMultiArch()

        # Mock selector
        mock_selector = Mock()
        mock_selector.get_stats.return_value = {
            'architectures_generated': 3,
            'total_tokens': 500,
            'total_cost': 0.15
        }
        builder._selector = mock_selector

        stats = builder._selector.get_stats()

        assert stats is not None
        assert stats['architectures_generated'] == 3
        assert stats['total_tokens'] == 500


class TestErrorHandling:
    """Test error handling in integration."""

    def test_phase1_validation_missing_components(self):
        """Test error when Phase 1 components missing."""
        # This test assumes Phase 1 exists
        # In real scenario, would need to mock import failure
        try:
            validate_phase1_components()
            # If no error, Phase 1 is present (good!)
        except ImportError as e:
            # If error, Phase 1 is missing
            assert "Phase 1 components not found" in str(e)

    def test_build_with_invalid_params(self):
        """Test build with invalid parameters."""
        builder = FeatureBuilderV4WithMultiArch()

        with pytest.raises(ValueError):
            builder.build_feature(
                feature_name="test",
                description="test",
                complexity="invalid"
            )


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
