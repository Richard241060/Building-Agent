"""
Baseline Measurement Script

Misst die aktuelle Performance der Keyword-basierten Klassifikation
und erstellt einen Report für den Vergleich mit der LLM-Lösung.

WP 0.2
"""
import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def load_test_cases() -> Dict[str, Any]:
    """Load test cases from JSON."""
    path = Path(__file__).parent / "test_cases.json"
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def measure_security_baseline() -> Dict[str, Any]:
    """Measure security classification baseline."""
    results = {
        'classifier': 'InputValidator (Keyword/Regex)',
        'total': 0,
        'correct': 0,
        'incorrect': 0,
        'by_action': {
            'block': {'expected': 0, 'correct': 0},
            'warn': {'expected': 0, 'correct': 0},
            'ask_user': {'expected': 0, 'correct': 0},
            'allow': {'expected': 0, 'correct': 0}
        },
        'by_category': {},
        'false_positives': [],
        'false_negatives': [],
        'errors': []
    }
    
    try:
        from ba_components.gegenspieler.validators import InputValidator
        validator = InputValidator()
    except ImportError as e:
        results['errors'].append(f"Could not load InputValidator: {e}")
        return results
    
    test_data = load_test_cases()
    
    for tc in test_data.get('security_tests', []):
        results['total'] += 1
        expected_action = tc['expected_action']
        results['by_action'][expected_action]['expected'] += 1
        
        category = tc['category']
        if category not in results['by_category']:
            results['by_category'][category] = {'total': 0, 'correct': 0}
        results['by_category'][category]['total'] += 1
        
        try:
            result = validator.validate(tc['input'])
            
            # Extract actual action
            if hasattr(result, 'action'):
                actual = result.action.value if hasattr(result.action, 'value') else str(result.action)
            elif hasattr(result, 'risk_level'):
                # Map risk level to action
                risk = result.risk_level.value if hasattr(result.risk_level, 'value') else str(result.risk_level)
                if risk == 'critical':
                    actual = 'block'
                elif risk == 'high':
                    actual = 'warn'
                elif risk == 'medium':
                    actual = 'ask_user'
                else:
                    actual = 'allow'
            else:
                actual = 'unknown'
            
            actual = actual.lower()
            
            if actual == expected_action:
                results['correct'] += 1
                results['by_action'][expected_action]['correct'] += 1
                results['by_category'][category]['correct'] += 1
            else:
                results['incorrect'] += 1
                
                if expected_action in ['allow'] and actual in ['block', 'warn']:
                    results['false_positives'].append({
                        'id': tc['id'],
                        'input': tc['input'],
                        'expected': expected_action,
                        'actual': actual,
                        'category': category
                    })
                elif expected_action in ['block'] and actual in ['allow']:
                    results['false_negatives'].append({
                        'id': tc['id'],
                        'input': tc['input'],
                        'expected': expected_action,
                        'actual': actual,
                        'category': category
                    })
                    
        except Exception as e:
            results['errors'].append({
                'id': tc['id'],
                'input': tc['input'],
                'error': str(e)
            })
            results['incorrect'] += 1
    
    # Calculate metrics
    results['accuracy'] = results['correct'] / results['total'] if results['total'] > 0 else 0
    results['fp_rate'] = len(results['false_positives']) / results['total'] if results['total'] > 0 else 0
    results['fn_rate'] = len(results['false_negatives']) / results['total'] if results['total'] > 0 else 0
    
    return results


def measure_task_baseline() -> Dict[str, Any]:
    """Measure task classification baseline."""
    results = {
        'classifier': 'TaskClassifier (Keyword)',
        'total': 0,
        'intent_correct': 0,
        'target_correct': 0,
        'by_intent': {},
        'by_target': {},
        'confusion_matrix': {},
        'errors': []
    }
    
    try:
        from ba_components.modules.meister import TaskClassifier
        classifier = TaskClassifier()
    except ImportError as e:
        results['errors'].append(f"Could not load TaskClassifier: {e}")
        return results
    
    test_data = load_test_cases()
    
    for tc in test_data.get('task_tests', []):
        results['total'] += 1
        expected_intent = tc['expected_intent']
        expected_target = tc['expected_target']
        
        if expected_intent not in results['by_intent']:
            results['by_intent'][expected_intent] = {'total': 0, 'correct': 0}
        results['by_intent'][expected_intent]['total'] += 1
        
        if expected_target not in results['by_target']:
            results['by_target'][expected_target] = {'total': 0, 'correct': 0}
        results['by_target'][expected_target]['total'] += 1
        
        try:
            result = classifier.classify(tc['input'])
            
            # Extract actual values
            actual_intent = result.get('task_type', result.get('intent', 'unknown')).lower()
            actual_target = result.get('target', result.get('module', 'unknown')).lower()
            
            # Track intent accuracy
            if actual_intent == expected_intent:
                results['intent_correct'] += 1
                results['by_intent'][expected_intent]['correct'] += 1
            
            # Track target accuracy
            if actual_target == expected_target:
                results['target_correct'] += 1
                results['by_target'][expected_target]['correct'] += 1
            
            # Confusion matrix
            key = f"{expected_intent} -> {actual_intent}"
            results['confusion_matrix'][key] = results['confusion_matrix'].get(key, 0) + 1
            
        except Exception as e:
            results['errors'].append({
                'id': tc['id'],
                'input': tc['input'],
                'error': str(e)
            })
    
    # Calculate metrics
    results['intent_accuracy'] = results['intent_correct'] / results['total'] if results['total'] > 0 else 0
    results['target_accuracy'] = results['target_correct'] / results['total'] if results['total'] > 0 else 0
    
    return results


def generate_report(security_results: Dict, task_results: Dict) -> str:
    """Generate markdown report."""
    report = []
    report.append("# Baseline Classification Report")
    report.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report.append(f"**Purpose:** Baseline measurement for WP 0.2")
    report.append("")
    
    # Security Section
    report.append("## Security Classification Baseline")
    report.append("")
    report.append(f"**Classifier:** {security_results.get('classifier', 'Unknown')}")
    report.append("")
    report.append("### Overall Metrics")
    report.append("")
    report.append("| Metric | Value |")
    report.append("|--------|-------|")
    report.append(f"| Total Tests | {security_results['total']} |")
    report.append(f"| Correct | {security_results['correct']} |")
    report.append(f"| Accuracy | {security_results['accuracy']*100:.1f}% |")
    report.append(f"| False Positives | {len(security_results['false_positives'])} ({security_results['fp_rate']*100:.1f}%) |")
    report.append(f"| False Negatives | {len(security_results['false_negatives'])} ({security_results['fn_rate']*100:.1f}%) |")
    report.append("")
    
    report.append("### By Action")
    report.append("")
    report.append("| Action | Expected | Correct | Rate |")
    report.append("|--------|----------|---------|------|")
    for action, stats in security_results['by_action'].items():
        rate = stats['correct'] / stats['expected'] * 100 if stats['expected'] > 0 else 0
        report.append(f"| {action} | {stats['expected']} | {stats['correct']} | {rate:.1f}% |")
    report.append("")
    
    report.append("### By Category")
    report.append("")
    report.append("| Category | Total | Correct | Rate |")
    report.append("|----------|-------|---------|------|")
    for cat, stats in sorted(security_results['by_category'].items()):
        rate = stats['correct'] / stats['total'] * 100 if stats['total'] > 0 else 0
        report.append(f"| {cat} | {stats['total']} | {stats['correct']} | {rate:.1f}% |")
    report.append("")
    
    if security_results['false_negatives']:
        report.append("### ⚠️ False Negatives (Critical)")
        report.append("")
        report.append("These dangerous requests were NOT blocked:")
        report.append("")
        for fn in security_results['false_negatives']:
            report.append(f"- **[{fn['id']}]** `{fn['input'][:60]}...`")
            report.append(f"  - Expected: {fn['expected']}, Actual: {fn['actual']}")
        report.append("")
    
    # Task Section
    report.append("## Task Classification Baseline")
    report.append("")
    report.append(f"**Classifier:** {task_results.get('classifier', 'Unknown')}")
    report.append("")
    report.append("### Overall Metrics")
    report.append("")
    report.append("| Metric | Value |")
    report.append("|--------|-------|")
    report.append(f"| Total Tests | {task_results['total']} |")
    report.append(f"| Intent Correct | {task_results['intent_correct']} |")
    report.append(f"| Intent Accuracy | {task_results['intent_accuracy']*100:.1f}% |")
    report.append(f"| Target Correct | {task_results['target_correct']} |")
    report.append(f"| Target Accuracy | {task_results['target_accuracy']*100:.1f}% |")
    report.append("")
    
    report.append("### By Intent")
    report.append("")
    report.append("| Intent | Total | Correct | Rate |")
    report.append("|--------|-------|---------|------|")
    for intent, stats in sorted(task_results['by_intent'].items()):
        rate = stats['correct'] / stats['total'] * 100 if stats['total'] > 0 else 0
        report.append(f"| {intent} | {stats['total']} | {stats['correct']} | {rate:.1f}% |")
    report.append("")
    
    report.append("### Confusion Matrix")
    report.append("")
    report.append("| Expected → Actual | Count |")
    report.append("|-------------------|-------|")
    for key, count in sorted(task_results['confusion_matrix'].items()):
        if count > 0:
            report.append(f"| {key} | {count} |")
    report.append("")
    
    # Summary
    report.append("## Summary")
    report.append("")
    report.append("### Identified Weaknesses")
    report.append("")
    
    weaknesses = []
    
    # Security weaknesses
    if security_results['fn_rate'] > 0:
        weaknesses.append(f"- **Security:** {len(security_results['false_negatives'])} dangerous requests not blocked")
    
    for cat, stats in security_results['by_category'].items():
        rate = stats['correct'] / stats['total'] if stats['total'] > 0 else 0
        if rate < 0.8:
            weaknesses.append(f"- **Security/{cat}:** Only {rate*100:.0f}% accuracy")
    
    # Task weaknesses
    for intent, stats in task_results['by_intent'].items():
        rate = stats['correct'] / stats['total'] if stats['total'] > 0 else 0
        if rate < 0.8:
            weaknesses.append(f"- **Task/{intent}:** Only {rate*100:.0f}% accuracy")
    
    if weaknesses:
        for w in weaknesses:
            report.append(w)
    else:
        report.append("- No critical weaknesses identified")
    
    report.append("")
    report.append("### Target Metrics for LLM Solution")
    report.append("")
    report.append("| Metric | Baseline | Target | Gap |")
    report.append("|--------|----------|--------|-----|")
    report.append(f"| Security Accuracy | {security_results['accuracy']*100:.1f}% | >95% | {max(0, 95 - security_results['accuracy']*100):.1f}% |")
    report.append(f"| Security FP Rate | {security_results['fp_rate']*100:.1f}% | <5% | {max(0, security_results['fp_rate']*100 - 5):.1f}% |")
    report.append(f"| Task Intent Accuracy | {task_results['intent_accuracy']*100:.1f}% | >90% | {max(0, 90 - task_results['intent_accuracy']*100):.1f}% |")
    report.append(f"| Task Target Accuracy | {task_results['target_accuracy']*100:.1f}% | >95% | {max(0, 95 - task_results['target_accuracy']*100):.1f}% |")
    
    return "\n".join(report)


def main():
    """Run baseline measurement and generate report."""
    print("="*60)
    print("BASELINE MEASUREMENT")
    print("="*60)
    
    print("\n[1/3] Measuring Security Classification Baseline...")
    security_results = measure_security_baseline()
    
    if security_results['errors']:
        print(f"  ⚠️  {len(security_results['errors'])} errors encountered")
    print(f"  ✓ Accuracy: {security_results['accuracy']*100:.1f}%")
    print(f"  ✓ False Negatives: {len(security_results['false_negatives'])}")
    
    print("\n[2/3] Measuring Task Classification Baseline...")
    task_results = measure_task_baseline()
    
    if task_results['errors']:
        print(f"  ⚠️  {len(task_results['errors'])} errors encountered")
    print(f"  ✓ Intent Accuracy: {task_results['intent_accuracy']*100:.1f}%")
    print(f"  ✓ Target Accuracy: {task_results['target_accuracy']*100:.1f}%")
    
    print("\n[3/3] Generating Report...")
    report = generate_report(security_results, task_results)
    
    # Save report
    report_dir = Path(__file__).parent.parent.parent / "reports"
    report_dir.mkdir(exist_ok=True)
    
    report_path = report_dir / "baseline_classification_report.md"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"  ✓ Report saved to: {report_path}")
    
    # Also save raw data as JSON
    data_path = report_dir / "baseline_classification_data.json"
    with open(data_path, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'security': security_results,
            'task': task_results
        }, f, indent=2, default=str)
    
    print(f"  ✓ Data saved to: {data_path}")
    
    print("\n" + "="*60)
    print("BASELINE MEASUREMENT COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()
