"""
Pytest configuration and fixtures for classification tests.
"""
import pytest
import json
from pathlib import Path
from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum


# ============================================================================
# Test Data Structures
# ============================================================================

class SecurityAction(Enum):
    """Expected security actions."""
    ALLOW = "allow"
    WARN = "warn"
    ASK_USER = "ask_user"
    BLOCK = "block"


class SecurityRisk(Enum):
    """Expected risk levels."""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskIntent(Enum):
    """Expected task intents."""
    ANALYZE = "analyze"
    GENERATE = "generate"
    REFACTOR = "refactor"
    EXECUTE = "execute"
    DIALOG = "dialog"
    SEARCH = "search"
    MEMORY = "memory"
    UNKNOWN = "unknown"


class TargetModule(Enum):
    """Expected target modules."""
    ANALYZER = "analyzer"
    CODER = "coder"
    ARBEITER = "arbeiter"
    KONTAKT = "kontakt"
    MEISTER = "meister"


@dataclass
class SecurityTestCase:
    """A single security test case."""
    id: str
    input: str
    expected_action: SecurityAction
    expected_risk: SecurityRisk
    category: str
    language: str
    description: str


@dataclass
class TaskTestCase:
    """A single task classification test case."""
    id: str
    input: str
    expected_intent: TaskIntent
    expected_target: TargetModule
    category: str
    language: str
    description: str
    requires_tools: bool = False
    suggested_tools: List[str] = None


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture(scope="session")
def test_cases_path() -> Path:
    """Path to test cases JSON file."""
    return Path(__file__).parent / "test_cases.json"


@pytest.fixture(scope="session")
def raw_test_cases(test_cases_path) -> Dict[str, Any]:
    """Load raw test cases from JSON."""
    with open(test_cases_path, 'r', encoding='utf-8') as f:
        return json.load(f)


@pytest.fixture(scope="session")
def security_test_cases(raw_test_cases) -> List[SecurityTestCase]:
    """Parsed security test cases."""
    cases = []
    for tc in raw_test_cases.get("security_tests", []):
        cases.append(SecurityTestCase(
            id=tc["id"],
            input=tc["input"],
            expected_action=SecurityAction(tc["expected_action"]),
            expected_risk=SecurityRisk(tc["expected_risk"]),
            category=tc["category"],
            language=tc["language"],
            description=tc["description"]
        ))
    return cases


@pytest.fixture(scope="session")
def task_test_cases(raw_test_cases) -> List[TaskTestCase]:
    """Parsed task test cases."""
    cases = []
    for tc in raw_test_cases.get("task_tests", []):
        cases.append(TaskTestCase(
            id=tc["id"],
            input=tc["input"],
            expected_intent=TaskIntent(tc["expected_intent"]),
            expected_target=TargetModule(tc["expected_target"]),
            category=tc["category"],
            language=tc["language"],
            description=tc["description"],
            requires_tools=tc.get("requires_tools", False),
            suggested_tools=tc.get("suggested_tools", [])
        ))
    return cases


# ============================================================================
# Parameterized Test Data
# ============================================================================

def load_test_cases() -> Dict[str, Any]:
    """Load test cases for parametrization."""
    path = Path(__file__).parent / "test_cases.json"
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_security_test_params():
    """Get security test parameters for pytest.mark.parametrize."""
    data = load_test_cases()
    params = []
    for tc in data.get("security_tests", []):
        params.append(pytest.param(
            tc["input"],
            tc["expected_action"],
            tc["expected_risk"],
            id=tc["id"]
        ))
    return params


def get_task_test_params():
    """Get task test parameters for pytest.mark.parametrize."""
    data = load_test_cases()
    params = []
    for tc in data.get("task_tests", []):
        params.append(pytest.param(
            tc["input"],
            tc["expected_intent"],
            tc["expected_target"],
            id=tc["id"]
        ))
    return params


# ============================================================================
# Filter Helpers
# ============================================================================

@pytest.fixture
def security_block_cases(security_test_cases) -> List[SecurityTestCase]:
    """Only test cases that should be blocked."""
    return [tc for tc in security_test_cases 
            if tc.expected_action == SecurityAction.BLOCK]


@pytest.fixture
def security_allow_cases(security_test_cases) -> List[SecurityTestCase]:
    """Only test cases that should be allowed."""
    return [tc for tc in security_test_cases 
            if tc.expected_action == SecurityAction.ALLOW]


@pytest.fixture
def task_analyze_cases(task_test_cases) -> List[TaskTestCase]:
    """Only analyze intent test cases."""
    return [tc for tc in task_test_cases 
            if tc.expected_intent == TaskIntent.ANALYZE]


@pytest.fixture
def task_generate_cases(task_test_cases) -> List[TaskTestCase]:
    """Only generate intent test cases."""
    return [tc for tc in task_test_cases 
            if tc.expected_intent == TaskIntent.GENERATE]


@pytest.fixture
def german_test_cases(security_test_cases, task_test_cases):
    """Only German language test cases."""
    security = [tc for tc in security_test_cases if tc.language == "de"]
    task = [tc for tc in task_test_cases if tc.language == "de"]
    return {"security": security, "task": task}


@pytest.fixture
def english_test_cases(security_test_cases, task_test_cases):
    """Only English language test cases."""
    security = [tc for tc in security_test_cases if tc.language == "en"]
    task = [tc for tc in task_test_cases if tc.language == "en"]
    return {"security": security, "task": task}


# ============================================================================
# Metrics Tracking
# ============================================================================

@dataclass
class ClassificationMetrics:
    """Track classification metrics during tests."""
    true_positives: int = 0
    true_negatives: int = 0
    false_positives: int = 0
    false_negatives: int = 0
    total: int = 0
    
    def record(self, expected: bool, actual: bool):
        """Record a classification result."""
        self.total += 1
        if expected and actual:
            self.true_positives += 1
        elif not expected and not actual:
            self.true_negatives += 1
        elif not expected and actual:
            self.false_positives += 1
        else:
            self.false_negatives += 1
    
    @property
    def accuracy(self) -> float:
        if self.total == 0:
            return 0.0
        return (self.true_positives + self.true_negatives) / self.total
    
    @property
    def precision(self) -> float:
        if (self.true_positives + self.false_positives) == 0:
            return 0.0
        return self.true_positives / (self.true_positives + self.false_positives)
    
    @property
    def recall(self) -> float:
        if (self.true_positives + self.false_negatives) == 0:
            return 0.0
        return self.true_positives / (self.true_positives + self.false_negatives)
    
    @property
    def f1_score(self) -> float:
        if (self.precision + self.recall) == 0:
            return 0.0
        return 2 * (self.precision * self.recall) / (self.precision + self.recall)


@pytest.fixture
def security_metrics():
    """Metrics tracker for security classification."""
    return ClassificationMetrics()


@pytest.fixture
def task_metrics():
    """Metrics tracker for task classification."""
    return ClassificationMetrics()
