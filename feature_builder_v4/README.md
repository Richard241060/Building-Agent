# Feature Builder V4 - Multi-Architecture Selection

Complete implementation combining Phase 1 (Core) and Phase 2 (Integration).

## Structure

```
feature_builder_v4/
├── models.py                         # Data classes (Architecture, ArchitectureScore, etc.)
├── multi_architecture_selector.py   # Multi-arch generation & selection
├── architecture_scorer.py           # Scoring engine
├── scoring_criteria.py              # 6 scoring functions
├── selection_strategies.py          # Best/Balanced/Weighted strategies
├── feature_builder_v4.py            # Main V4 class (extends V3)
├── integration_helpers.py           # Helper functions
├── test_core.py                     # Phase 1 tests
├── test_integration.py              # Phase 2 tests
└── __init__.py                      # Package exports
```

## Usage

### Multi-Architecture Mode (V4)

```python
from feature_builder_v4 import FeatureBuilderV4WithMultiArch

builder = FeatureBuilderV4WithMultiArch()

result = builder.build_feature(
    feature_name="my_calculator",
    description="Build a scientific calculator with history",
    complexity="medium",
    multi_arch=True,           # Enable V4 mode
    n_architectures=3,         # Generate 3 variants
    selection_strategy="best"  # Select best scoring
)

# Result includes architecture comparison
print(result['architecture_comparison'])
```

### V3 Compatibility Mode

```python
builder = FeatureBuilderV4WithMultiArch()

result = builder.build_feature(
    feature_name="my_calculator",
    description="Build a scientific calculator",
    multi_arch=False  # Behaves exactly like V3
)
```

## Features

**Phase 1 - Core Components:**
- ✅ Multi-architecture generation (1-5 variants)
- ✅ 6-criteria scoring system
- ✅ 3 selection strategies
- ✅ Deterministic scoring

**Phase 2 - Integration:**
- ✅ Extends FeatureBuilderV3WithQG
- ✅ Backward compatible (V3 mode)
- ✅ Quality Gates integration
- ✅ Complete build pipeline

## Scoring Criteria

1. **Completeness (25%)** - All components mentioned
2. **Clarity (20%)** - Concrete file names, clear descriptions
3. **Modularity (20%)** - Separation of concerns
4. **Testability (15%)** - Isolated components
5. **Security (10%)** - Error handling, validation
6. **Maintainability (10%)** - Configuration, docs

## Selection Strategies

- **best**: Highest weighted total score
- **balanced**: Most balanced scores (low std dev)
- **weighted**: Penalizes scores < 50

## Testing

```bash
# Test Phase 1 core
python test_core.py

# Test Phase 2 integration
python test_integration.py

# Run all tests
pytest test_*.py -v
```

## Requirements

- anthropic>=0.18.0
- pytest>=7.0.0

## Version

4.0.0-complete (Phase 1 + Phase 2 merged)
