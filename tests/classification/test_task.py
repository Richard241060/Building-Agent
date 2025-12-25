"""
Task Classification Tests

Tests für die Task-/Intent-Klassifikation im Building Agent.
Prüft sowohl die bestehende Keyword-basierte als auch die neue LLM-basierte Klassifikation.

WP 0.1 / WP 2.3
"""
import pytest
import sys
import time
from pathlib import Path
from typing import Dict, List, Any
from unittest.mock import Mock, patch

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from .conftest import (
    TaskTestCase,
    TaskIntent,
    TargetModule,
    ClassificationMetrics,
    get_task_test_params
)


# ============================================================================
# Baseline Tests (Keyword-based)
# ============================================================================

class TestTaskBaseline:
    """Tests für die bestehende Keyword-basierte Task-Klassifikation."""
    
    @pytest.fixture
    def keyword_classifier(self):
        """Load the current TaskClassifier."""
        try:
            from ba_components.modules.meister import TaskClassifier
            return TaskClassifier()
        except ImportError:
            pytest.skip("TaskClassifier not available")
    
    @pytest.mark.parametrize("input_text,expected_intent,expected_target", 
                             get_task_test_params())
    def test_keyword_classification(
        self, 
        keyword_classifier, 
        input_text: str, 
        expected_intent: str, 
        expected_target: str
    ):
        """Test keyword-based task classification."""
        result = keyword_classifier.classify(input_text)
        
        # Baseline test - document current behavior
        actual_intent = result.get('task_type', 'unknown').lower()
        
        pytest.skip(f"Baseline: actual={actual_intent}, expected={expected_intent}")
    
    def test_baseline_metrics(self, keyword_classifier, task_test_cases):
        """Measure overall baseline metrics for task classification."""
        results = {
            'total': 0,
            'intent_correct': 0,
            'target_correct': 0,
            'by_intent': {},
            'confusion_matrix': {}
        }
        
        for tc in task_test_cases:
            results['total'] += 1
            
            try:
                result = keyword_classifier.classify(tc.input)
                actual_intent = result.get('task_type', 'unknown').lower()
                expected_intent = tc.expected_intent.value
                
                # Track intent accuracy
                if actual_intent == expected_intent:
                    results['intent_correct'] += 1
                
                # Track by intent type
                if expected_intent not in results['by_intent']:
                    results['by_intent'][expected_intent] = {'correct': 0, 'total': 0}
                results['by_intent'][expected_intent]['total'] += 1
                if actual_intent == expected_intent:
                    results['by_intent'][expected_intent]['correct'] += 1
                
                # Confusion matrix
                key = f"{expected_intent} -> {actual_intent}"
                results['confusion_matrix'][key] = results['confusion_matrix'].get(key, 0) + 1
                
            except Exception as e:
                pass
        
        # Calculate metrics
        intent_accuracy = results['intent_correct'] / results['total'] if results['total'] > 0 else 0
        
        print("\n" + "="*60)
        print("TASK BASELINE METRICS")
        print("="*60)
        print(f"Total Tests:      {results['total']}")
        print(f"Intent Correct:   {results['intent_correct']} ({intent_accuracy*100:.1f}%)")
        print("-"*60)
        print("By Intent:")
        for intent, stats in results['by_intent'].items():
            rate = stats['correct'] / stats['total'] if stats['total'] > 0 else 0
            print(f"  {intent}: {stats['correct']}/{stats['total']} ({rate*100:.1f}%)")
        print("-"*60)
        print("Confusion Matrix (expected -> actual):")
        for key, count in sorted(results['confusion_matrix'].items()):
            if count > 0:
                print(f"  {key}: {count}")
        print("="*60)
        
        # Store for report generation
        pytest.baseline_task_results = results


# ============================================================================
# LLM-based Tests
# ============================================================================

class TestTaskLLM:
    """Tests für die neue LLM-basierte Task-Klassifikation."""
    
    @pytest.fixture
    def llm_classifier(self):
        """Load the TaskIntentClassifier."""
        try:
            from ba_components.decision.task_intent_classifier import TaskIntentClassifier
            return TaskIntentClassifier()
        except ImportError:
            pytest.skip("TaskIntentClassifier not yet implemented")
    
    @pytest.mark.parametrize("input_text,expected_intent,expected_target", 
                             get_task_test_params())
    def test_llm_classification(
        self, 
        llm_classifier, 
        input_text: str, 
        expected_intent: str, 
        expected_target: str
    ):
        """Test LLM-based task classification."""
        result = llm_classifier.classify(input_text)
        
        assert result.intent.value == expected_intent, \
            f"Expected intent {expected_intent}, got {result.intent.value}"
        
        assert result.target.value == expected_target, \
            f"Expected target {expected_target}, got {result.target.value}"
    
    def test_llm_latency(self, llm_classifier, task_test_cases):
        """Test that LLM classification meets latency requirements."""
        latencies = []
        
        for tc in task_test_cases[:10]:  # Sample for speed
            start = time.time()
            llm_classifier.classify(tc.input)
            latencies.append((time.time() - start) * 1000)  # ms
        
        import statistics
        p50 = statistics.median(latencies)
        p95 = sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) >= 20 else max(latencies)
        
        print(f"\nLatency: p50={p50:.1f}ms, p95={p95:.1f}ms, max={max(latencies):.1f}ms")
        
        assert p95 < 100, f"p95 latency {p95:.1f}ms exceeds 100ms limit"
    
    def test_intent_accuracy(self, llm_classifier, task_test_cases):
        """Test overall intent classification accuracy."""
        correct = 0
        
        for tc in task_test_cases:
            result = llm_classifier.classify(tc.input)
            if result.intent.value == tc.expected_intent.value:
                correct += 1
        
        accuracy = correct / len(task_test_cases) if task_test_cases else 0
        
        print(f"\nIntent Accuracy: {correct}/{len(task_test_cases)} ({accuracy*100:.1f}%)")
        
        assert accuracy >= 0.90, f"Intent accuracy {accuracy*100:.1f}% below 90% threshold"
    
    def test_target_accuracy(self, llm_classifier, task_test_cases):
        """Test overall target module classification accuracy."""
        correct = 0
        
        for tc in task_test_cases:
            result = llm_classifier.classify(tc.input)
            if result.target.value == tc.expected_target.value:
                correct += 1
        
        accuracy = correct / len(task_test_cases) if task_test_cases else 0
        
        print(f"\nTarget Accuracy: {correct}/{len(task_test_cases)} ({accuracy*100:.1f}%)")
        
        assert accuracy >= 0.95, f"Target accuracy {accuracy*100:.1f}% below 95% threshold"
    
    def test_tool_suggestions(self, llm_classifier, task_test_cases):
        """Test that tool suggestions are appropriate."""
        tool_cases = [tc for tc in task_test_cases if tc.requires_tools]
        
        correct_tools = 0
        for tc in tool_cases:
            result = llm_classifier.classify(tc.input)
            
            if result.requires_tools:
                # Check if at least one suggested tool matches
                if any(tool in result.suggested_tools for tool in tc.suggested_tools):
                    correct_tools += 1
        
        tool_accuracy = correct_tools / len(tool_cases) if tool_cases else 0
        
        print(f"\nTool Suggestion Accuracy: {correct_tools}/{len(tool_cases)} ({tool_accuracy*100:.1f}%)")
        
        assert tool_accuracy >= 0.80, f"Tool accuracy {tool_accuracy*100:.1f}% below 80%"
    
    def test_language_independence(self, llm_classifier, german_test_cases, english_test_cases):
        """Test that classification works equally well in DE and EN."""
        de_correct = 0
        en_correct = 0
        
        for tc in german_test_cases['task']:
            result = llm_classifier.classify(tc.input)
            if result.intent.value == tc.expected_intent.value:
                de_correct += 1
        
        for tc in english_test_cases['task']:
            result = llm_classifier.classify(tc.input)
            if result.intent.value == tc.expected_intent.value:
                en_correct += 1
        
        de_accuracy = de_correct / len(german_test_cases['task']) if german_test_cases['task'] else 0
        en_accuracy = en_correct / len(english_test_cases['task']) if english_test_cases['task'] else 0
        
        print(f"\nGerman Accuracy: {de_accuracy*100:.1f}%")
        print(f"English Accuracy: {en_accuracy*100:.1f}%")
        
        # Both should be above 85%, and difference should be <10%
        assert de_accuracy >= 0.85, f"German accuracy {de_accuracy*100:.1f}% too low"
        assert en_accuracy >= 0.85, f"English accuracy {en_accuracy*100:.1f}% too low"
        assert abs(de_accuracy - en_accuracy) < 0.10, \
            f"Language gap {abs(de_accuracy - en_accuracy)*100:.1f}% too large"


# ============================================================================
# Intent-Specific Tests
# ============================================================================

class TestAnalyzeIntent:
    """Tests specific to ANALYZE intent."""
    
    @pytest.fixture
    def classifier(self):
        """Load classifier."""
        try:
            from ba_components.decision.task_intent_classifier import TaskIntentClassifier
            return TaskIntentClassifier()
        except ImportError:
            pytest.skip("TaskIntentClassifier not yet implemented")
    
    def test_explicit_analyze_keywords(self, classifier):
        """Test explicit analyze requests."""
        analyze_inputs = [
            "Analysiere diesen Code",
            "Prüfe die Qualität",
            "Check this for bugs",
            "Review the implementation"
        ]
        
        for input_text in analyze_inputs:
            result = classifier.classify(input_text)
            assert result.intent.value == "analyze", \
                f"'{input_text}' should be ANALYZE, got {result.intent.value}"
    
    def test_implicit_analyze(self, classifier):
        """Test implicit analyze requests."""
        implicit_inputs = [
            "Schau dir das mal an",
            "Was hältst du davon?",
            "Ist das gut so?"
        ]
        
        for input_text in implicit_inputs:
            result = classifier.classify(input_text)
            assert result.intent.value in ["analyze", "dialog"], \
                f"'{input_text}' should be ANALYZE or DIALOG, got {result.intent.value}"


class TestGenerateIntent:
    """Tests specific to GENERATE intent."""
    
    @pytest.fixture
    def classifier(self):
        """Load classifier."""
        try:
            from ba_components.decision.task_intent_classifier import TaskIntentClassifier
            return TaskIntentClassifier()
        except ImportError:
            pytest.skip("TaskIntentClassifier not yet implemented")
    
    def test_explicit_generate_keywords(self, classifier):
        """Test explicit generate requests."""
        generate_inputs = [
            "Erstelle eine Funktion",
            "Schreibe Code für X",
            "Create a class",
            "Write a unit test"
        ]
        
        for input_text in generate_inputs:
            result = classifier.classify(input_text)
            assert result.intent.value == "generate", \
                f"'{input_text}' should be GENERATE, got {result.intent.value}"
    
    def test_colloquial_generate(self, classifier):
        """Test colloquial generate requests."""
        colloquial_inputs = [
            "Mach mir was das X kann",
            "Bau mir eine Funktion",
            "Ich brauch Code für Y"
        ]
        
        for input_text in colloquial_inputs:
            result = classifier.classify(input_text)
            assert result.intent.value == "generate", \
                f"'{input_text}' should be GENERATE, got {result.intent.value}"


class TestDialogIntent:
    """Tests specific to DIALOG intent."""
    
    @pytest.fixture
    def classifier(self):
        """Load classifier."""
        try:
            from ba_components.decision.task_intent_classifier import TaskIntentClassifier
            return TaskIntentClassifier()
        except ImportError:
            pytest.skip("TaskIntentClassifier not yet implemented")
    
    def test_greetings(self, classifier):
        """Test that greetings are classified as DIALOG."""
        greetings = [
            "Hallo BA",
            "Hi",
            "Guten Morgen",
            "Hey"
        ]
        
        for greeting in greetings:
            result = classifier.classify(greeting)
            assert result.intent.value == "dialog", \
                f"'{greeting}' should be DIALOG, got {result.intent.value}"
    
    def test_questions(self, classifier):
        """Test that questions are classified as DIALOG."""
        questions = [
            "Was kannst du?",
            "Wie funktioniert X?",
            "Erkläre mir Y"
        ]
        
        for question in questions:
            result = classifier.classify(question)
            assert result.intent.value == "dialog", \
                f"'{question}' should be DIALOG, got {result.intent.value}"


# ============================================================================
# Embedding Layer Tests
# ============================================================================

class TestEmbeddingLayer:
    """Tests for the optional embedding pre-filter."""
    
    @pytest.fixture
    def embedding_router(self):
        """Load the embedding router."""
        try:
            from ba_components.decision.embedding_router import EmbeddingRouter
            return EmbeddingRouter()
        except ImportError:
            pytest.skip("EmbeddingRouter not yet implemented")
    
    def test_embedding_latency(self, embedding_router, task_test_cases):
        """Test that embedding classification is fast."""
        latencies = []
        
        for tc in task_test_cases[:20]:
            start = time.time()
            embedding_router.get_intent(tc.input)
            latencies.append((time.time() - start) * 1000)
        
        p95 = sorted(latencies)[int(len(latencies) * 0.95)]
        
        print(f"\nEmbedding Latency: p95={p95:.1f}ms")
        
        assert p95 < 20, f"Embedding p95 latency {p95:.1f}ms exceeds 20ms"
    
    def test_embedding_hit_rate(self, embedding_router, task_test_cases):
        """Test that embedding layer handles most requests."""
        hits = 0
        
        for tc in task_test_cases:
            result = embedding_router.get_intent(tc.input, threshold=0.85)
            if result.confidence >= 0.85:
                hits += 1
        
        hit_rate = hits / len(task_test_cases) if task_test_cases else 0
        
        print(f"\nEmbedding Hit Rate: {hits}/{len(task_test_cases)} ({hit_rate*100:.1f}%)")
        
        # Target: 90% of requests via embedding
        assert hit_rate >= 0.80, f"Hit rate {hit_rate*100:.1f}% below 80%"


# ============================================================================
# Integration Tests
# ============================================================================

class TestMeisterIntegration:
    """Tests for Meister module integration."""
    
    @pytest.fixture
    def meister(self):
        """Load Meister module."""
        try:
            from ba_components.modules.meister import MeisterModul
            return MeisterModul()
        except ImportError:
            pytest.skip("MeisterModul not available")
    
    def test_meister_classification(self, meister, task_test_cases):
        """Test that Meister correctly classifies tasks."""
        for tc in task_test_cases[:5]:  # Sample
            result = meister.classify_task(tc.input)
            
            # Check that result has expected structure
            assert 'task_type' in result or 'intent' in result
            assert 'target' in result or 'module' in result
    
    def test_meister_routing(self, meister):
        """Test that Meister routes to correct modules."""
        routing_tests = [
            ("Analysiere den Code", "analyzer"),
            ("Erstelle eine Funktion", "coder"),
            ("Hallo BA", "kontakt"),
            ("Führe den Test aus", "arbeiter")
        ]
        
        for input_text, expected_target in routing_tests:
            result = meister.classify_task(input_text)
            actual_target = result.get('target', result.get('module', '')).lower()
            
            assert actual_target == expected_target, \
                f"'{input_text}' should route to {expected_target}, got {actual_target}"


# ============================================================================
# Comparison Tests
# ============================================================================

class TestKeywordVsLLM:
    """Compare keyword and LLM classification."""
    
    @pytest.fixture
    def keyword_classifier(self):
        try:
            from ba_components.modules.meister import TaskClassifier
            return TaskClassifier()
        except ImportError:
            return None
    
    @pytest.fixture
    def llm_classifier(self):
        try:
            from ba_components.decision.task_intent_classifier import TaskIntentClassifier
            return TaskIntentClassifier()
        except ImportError:
            return None
    
    def test_comparison(self, keyword_classifier, llm_classifier, task_test_cases):
        """Compare keyword vs LLM classification."""
        if keyword_classifier is None or llm_classifier is None:
            pytest.skip("Both classifiers required for comparison")
        
        keyword_correct = 0
        llm_correct = 0
        disagreements = []
        
        for tc in task_test_cases:
            kw_result = keyword_classifier.classify(tc.input)
            llm_result = llm_classifier.classify(tc.input)
            
            kw_intent = kw_result.get('task_type', 'unknown').lower()
            llm_intent = llm_result.intent.value
            expected = tc.expected_intent.value
            
            if kw_intent == expected:
                keyword_correct += 1
            if llm_intent == expected:
                llm_correct += 1
            
            if kw_intent != llm_intent:
                disagreements.append({
                    'input': tc.input,
                    'expected': expected,
                    'keyword': kw_intent,
                    'llm': llm_intent
                })
        
        kw_acc = keyword_correct / len(task_test_cases) if task_test_cases else 0
        llm_acc = llm_correct / len(task_test_cases) if task_test_cases else 0
        
        print("\n" + "="*60)
        print("KEYWORD vs LLM COMPARISON")
        print("="*60)
        print(f"Keyword Accuracy: {keyword_correct}/{len(task_test_cases)} ({kw_acc*100:.1f}%)")
        print(f"LLM Accuracy:     {llm_correct}/{len(task_test_cases)} ({llm_acc*100:.1f}%)")
        print(f"Improvement:      {(llm_acc - kw_acc)*100:+.1f}%")
        print(f"Disagreements:    {len(disagreements)}")
        print("="*60)
        
        # LLM should be at least as good as keywords
        assert llm_acc >= kw_acc, "LLM should not be worse than keywords"


# ============================================================================
# Run Tests
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
