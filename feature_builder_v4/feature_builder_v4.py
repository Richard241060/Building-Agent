"""
Feature Builder V4 with Multi-Architecture Selection.

Extends FeatureBuilderV3WithQG with multi-architecture capabilities.
"""

import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Add parent directory to path to import V3
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from feature_builder_v3_with_qg import FeatureBuilderV3WithQG
except ImportError:
    print("[ERROR] FeatureBuilderV3WithQG not found at expected location")
    print(r"        Expected: E:\Building_Agent\feature_builder_v3_with_qg.py")
    raise

from .multi_architecture_selector import MultiArchitectureSelector
from .models import Architecture, ArchitectureScore
from .integration_helpers import (
    format_architecture_for_code_gen,
    merge_architecture_comparison_to_result,
    validate_phase1_components
)


class FeatureBuilderV4WithMultiArch(FeatureBuilderV3WithQG):
    """
    Feature Builder V4 with Multi-Architecture Selection.

    Extends V3 with ability to:
    - Generate multiple architectures
    - Score and compare them
    - Select best before code generation

    Usage (multi-arch mode):
        >>> builder = FeatureBuilderV4WithMultiArch()
        >>> result = builder.build_feature(
        ...     feature_name="my_feature",
        ...     description="Build a calculator",
        ...     multi_arch=True,
        ...     n_architectures=3
        ... )

    Usage (V3 compatibility mode):
        >>> builder = FeatureBuilderV4WithMultiArch()
        >>> result = builder.build_feature(
        ...     feature_name="my_feature",
        ...     description="Build a calculator",
        ...     multi_arch=False  # Behaves exactly like V3
        ... )
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        enable_quality_gates: bool = True
    ) -> None:
        """
        Initialize Feature Builder V4.

        Args:
            api_key: Anthropic API key (uses env var if None)
            enable_quality_gates: Enable Quality Gates validation

        Raises:
            ImportError: If Phase 1 components are missing
        """
        # Validate Phase 1 components exist before initialization
        validate_phase1_components()

        # Initialize parent (V3)
        super().__init__(api_key, enable_quality_gates)

        # Initialize multi-arch selector (lazy loaded on first use)
        self._selector: Optional[MultiArchitectureSelector] = None

        print("[OK] Feature Builder V4 WITH MULTI-ARCHITECTURE")
        print("     Multi-Arch: Available")
        print("     V3 Compatible: Yes\n")

    def build_feature(
        self,
        feature_name: str,
        description: str,
        complexity: str = "medium",
        validate_code: bool = True,
        apply_fixes: bool = True,
        multi_arch: bool = False,
        n_architectures: int = 3,
        selection_strategy: str = "best"
    ) -> Dict:
        """
        Build feature with optional multi-architecture selection.

        Args:
            feature_name: Name of the feature (e.g., "calculator")
            description: Feature description/prompt
            complexity: "low", "medium", or "high"
            validate_code: Run Quality Gates validation
            apply_fixes: Apply auto-fixes from Quality Gates
            multi_arch: Enable multi-architecture mode (NEW in V4)
            n_architectures: Number of architectures to generate (NEW in V4)
            selection_strategy: "best", "balanced", or "weighted" (NEW in V4)

        Returns:
            Dict containing:
                - feature_name: str
                - architecture: str
                - code: Dict[str, str] (filename -> code)
                - tests: str
                - docs: str
                - total_cost: float
                - calls: List[Dict]
                - quality_report: Dict (if validation enabled)
                - architecture_comparison: Dict (if multi_arch=True)

        Raises:
            ValueError: If invalid complexity or strategy
        """
        # Validate inputs
        if complexity not in ["low", "medium", "high"]:
            raise ValueError(f"Invalid complexity: {complexity}")

        if selection_strategy not in ["best", "balanced", "weighted"]:
            raise ValueError(f"Invalid selection_strategy: {selection_strategy}")

        # V3 compatibility mode
        if not multi_arch:
            print("[Mode] V3 COMPATIBILITY (single architecture)\n")
            return super().build_feature(
                feature_name=feature_name,
                description=description,
                complexity=complexity,
                validate_code=validate_code,
                apply_fixes=apply_fixes
            )

        # V4 multi-architecture mode
        print(f"[Mode] V4 MULTI-ARCHITECTURE ({n_architectures} variants)\n")

        # Phase 0: Multi-Architecture Selection
        architecture_text, comparison_data = self._generate_multi_architecture(
            description=description,
            n=n_architectures,
            strategy=selection_strategy
        )

        # Continue with V3 flow, but inject selected architecture
        print(f"\n{'='*70}")
        print(f"[BUILD] {feature_name} ({complexity})")
        print(f"{'='*70}\n")

        model = self.sonnet if complexity in ["medium", "high"] else self.haiku
        print(f"[MODEL] {model}\n")

        # Phase 1: Architecture (SKIP - already done in Phase 0)
        print("[Phase 1] Architecture (using selected from Phase 0)...")
        print(f"     [SELECTED] Best architecture: {len(architecture_text)} chars\n")

        # Phase 2: Code generation (use selected architecture)
        code_max_tokens = 8000 if "haiku" in model else 32000
        print(f"[Phase 2] Code (Streaming, max {code_max_tokens} tokens)...")

        code_prompt = self._build_code_generation_prompt(
            feature_name=feature_name,
            description=description,
            architecture_text=architecture_text
        )

        code = self._call_claude_streaming(
            prompt=code_prompt,
            model=model,
            max_tokens=code_max_tokens
        )

        code_files = self._parse_code_files_v3(code)
        print(f"     [PARSED] {len(code_files)} file(s)\n")

        # Quality Gates (unchanged from V3)
        if self.enable_quality_gates and validate_code:
            quality_report = self.qg_integrator.validate_generated_code(
                code_dict=code_files,
                apply_fixes=apply_fixes,
                max_iterations=3
            )

        # Phase 3: Tests (unchanged from V3)
        print("\n[Phase 3] Tests...")
        tests = self._generate_tests(feature_name, code_files)

        # Phase 4: Docs (unchanged from V3)
        print("\n[Phase 4] Doku...")
        docs = self._generate_documentation(feature_name, description, code_files)

        # Build result
        result = {
            "feature_name": feature_name,
            "architecture": architecture_text,
            "code": code_files,
            "tests": tests,
            "docs": docs,
            "total_cost": self.total_cost,
            "calls": self.calls.copy()
        }

        # Add Quality Gates report
        if self.enable_quality_gates and validate_code:
            result["quality_report"] = quality_report

        # Add architecture comparison data
        result = merge_architecture_comparison_to_result(result, comparison_data)

        # Print summary
        self._print_build_summary(result)

        return result

    def _generate_multi_architecture(
        self,
        description: str,
        n: int = 3,
        strategy: str = "best"
    ) -> Tuple[str, Dict]:
        """
        Generate and select best architecture.

        Args:
            description: Feature description
            n: Number of architectures to generate
            strategy: Selection strategy

        Returns:
            Tuple of (architecture_text, comparison_data)
        """
        print(f"{'='*70}")
        print(f"[PHASE 0] MULTI-ARCHITECTURE SELECTION ({n} variants)")
        print(f"{'='*70}\n")

        # Initialize selector (lazy loading)
        if self._selector is None:
            self._selector = MultiArchitectureSelector(
                client=self.client,
                model=self.haiku  # Use Haiku for cost efficiency
            )

        # Generate N architectures
        print(f"[Step 1] Generating {n} architectures...\n")
        architectures = self._selector.generate_architectures(
            prompt=description,
            n=n
        )

        # Score all
        print(f"\n[Step 2] Scoring architectures...\n")
        scored_architectures = self._selector.score_architectures(architectures)

        # Select best
        print(f"\n[Step 3] Selecting best (strategy: {strategy})...\n")
        best_arch, best_score = self._selector.select_best(
            scored_architectures,
            strategy=strategy
        )

        # Find index of best
        best_idx = next(
            i for i, arch in enumerate(architectures)
            if arch == best_arch
        )

        # Print selection details
        self._print_selection_details(best_idx, best_score)

        # Format for code generation
        architecture_text = format_architecture_for_code_gen(best_arch)

        # Build comparison data
        comparison_data = {
            "n_architectures": n,
            "selection_strategy": strategy,
            "selected_index": best_idx,
            "architectures": [
                {
                    "index": i + 1,
                    "score": score.weighted_total,
                    "breakdown": score.get_score_dict(),
                    "selected": arch == best_arch,
                    "tokens": arch.tokens
                }
                for i, (arch, score) in enumerate(scored_architectures)
            ],
            "selector_stats": self._selector.get_stats()
        }

        return architecture_text, comparison_data

    def _build_code_generation_prompt(
        self,
        feature_name: str,
        description: str,
        architecture_text: str
    ) -> str:
        """
        Build prompt for code generation phase.

        Args:
            feature_name: Name of feature
            description: Feature description
            architecture_text: Selected architecture

        Returns:
            Formatted prompt string
        """
        return f"""Generate COMPLETE Python code for {feature_name}:

{description}

Architecture (SELECTED BEST):
{architecture_text}

CRITICAL FORMAT REQUIREMENTS:
1. For EACH file, use EXACTLY this format:

   FILENAME: path/to/file.py
```python
   <file content>
```

2. Include ALL files mentioned in architecture
3. Use ```python code blocks
4. Start each file with FILENAME: exactly
"""

    def _generate_tests(self, feature_name: str, code_files: Dict[str, str]) -> str:
        """Generate tests using V3 method."""
        test_prompt = f"Write pytest tests for {feature_name}"
        return self._call_claude(
            prompt=test_prompt,
            model=self.haiku,
            max_tokens=2048
        )

    def _generate_documentation(
        self,
        feature_name: str,
        description: str,
        code_files: Dict[str, str]
    ) -> str:
        """Generate documentation using V3 method."""
        doc_prompt = f"Write README for {feature_name}: {description}"
        return self._call_claude(
            prompt=doc_prompt,
            model=self.haiku,
            max_tokens=2048
        )

    def _print_selection_details(self, best_idx: int, best_score) -> None:
        """Print architecture selection details."""
        print(f"[SELECTED] Architecture #{best_idx + 1}")
        print(f"           Score: {best_score.weighted_total:.1f}/100")
        print(f"           Completeness: {best_score.completeness:.1f}")
        print(f"           Clarity: {best_score.clarity:.1f}")
        print(f"           Modularity: {best_score.modularity:.1f}\n")

    def _print_build_summary(self, result: Dict) -> None:
        """Print build summary."""
        print(f"\n{'='*70}")
        print(f"[DONE] Calls: {len(self.calls)} | ${self.total_cost:.4f}")
        if result.get("quality_report"):
            qr = result["quality_report"]
            clean = "Clean" if qr["all_passed"] else "Issues"
            print(f"[QG]   Issues: {qr['total_issues']} | Fixes: {qr['total_fixes']} | {clean}")
        print(f"{'='*70}\n")
