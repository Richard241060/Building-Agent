"""
Quality Gates - Validierung für generierte Features.
"""

from typing import List, Dict, Any, Optional, Set
import ast
import subprocess
from pathlib import Path
import re
import sys
import importlib.util


class QualityGates:
    """Quality Gates für Feature-Validierung."""
    
    @staticmethod
    def validate_python_syntax(file_path: str) -> Dict[str, Any]:
        """
        Validiert Python Syntax.
        
        Args:
            file_path: Pfad zur Python-Datei
            
        Returns:
            Dict mit Validierungsergebnis
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
            
            # Parse AST
            ast.parse(source_code)
            
            return {
                'valid': True,
                'file': file_path,
                'errors': []
            }
            
        except SyntaxError as e:
            return {
                'valid': False,
                'file': file_path,
                'errors': [f"Syntax error at line {e.lineno}: {e.msg}"]
            }
        except Exception as e:
            return {
                'valid': False,
                'file': file_path,
                'errors': [f"Error reading file: {str(e)}"]
            }
    
    @staticmethod
    def check_imports(file_path: str) -> Dict[str, Any]:
        """
        Prüft ob alle Imports verfügbar sind.
        
        Args:
            file_path: Pfad zur Python-Datei
            
        Returns:
            Dict mit Import-Status
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
            
            tree = ast.parse(source_code)
        except Exception as e:
            return {
                'valid': False,
                'file': file_path,
                'error': str(e),
                'imports': {}
            }
        
        imports = {}
        
        # Alle Imports sammeln
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name.split('.')[0]
                    imports[module_name] = QualityGates._test_import(module_name)
                    
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    module_name = node.module.split('.')[0]
                    imports[module_name] = QualityGates._test_import(module_name)
        
        all_valid = all(imports.values())
        missing_imports = [name for name, valid in imports.items() if not valid]
        
        return {
            'valid': all_valid,
            'file': file_path,
            'imports': imports,
            'missing': missing_imports,
            'total_imports': len(imports)
        }
    
    @staticmethod
    def _test_import(module_name: str) -> bool:
        """
        Testet ob ein Modul importiert werden kann.
        
        Args:
            module_name: Name des Moduls
            
        Returns:
            True wenn Import erfolgreich
        """
        try:
            spec = importlib.util.find_spec(module_name)
            return spec is not None
        except (ImportError, ModuleNotFoundError, ValueError):
            return False
    
    @staticmethod
    def check_type_hints(file_path: str) -> Dict[str, Any]:
        """
        Prüft Type Hints Coverage.
        
        Args:
            file_path: Pfad zur Python-Datei
            
        Returns:
            Dict mit Type Hints Analyse
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
            
            tree = ast.parse(source_code)
        except Exception as e:
            return {
                'valid': False,
                'file': file_path,
                'error': str(e)
            }
        
        functions = []
        methods = []
        
        # Alle Funktionen und Methoden sammeln
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_info = {
                    'name': node.name,
                    'line': node.lineno,
                    'has_return_hint': node.returns is not None,
                    'args_with_hints': 0,
                    'total_args': 0
                }
                
                # Arguments prüfen
                for arg in node.args.args:
                    func_info['total_args'] += 1
                    if arg.annotation is not None:
                        func_info['args_with_hints'] += 1
                
                # Skip self parameter for methods
                if func_info['total_args'] > 0 and node.args.args[0].arg == 'self':
                    func_info['total_args'] -= 1
                    if node.args.args[0].annotation is not None:
                        func_info['args_with_hints'] -= 1
                    methods.append(func_info)
                else:
                    functions.append(func_info)
        
        all_funcs = functions + methods
        
        # Coverage berechnen
        total_functions = len(all_funcs)
        functions_with_return_hints = sum(1 for f in all_funcs if f['has_return_hint'])
        
        total_args = sum(f['total_args'] for f in all_funcs)
        args_with_hints = sum(f['args_with_hints'] for f in all_funcs)
        
        return_coverage = (functions_with_return_hints / total_functions * 100) if total_functions > 0 else 100
        args_coverage = (args_with_hints / total_args * 100) if total_args > 0 else 100
        
        return {
            'valid': return_coverage > 80 and args_coverage > 80,
            'file': file_path,
            'return_coverage': return_coverage,
            'args_coverage': args_coverage,
            'total_functions': total_functions,
            'functions_with_return_hints': functions_with_return_hints,
            'total_args': total_args,
            'args_with_hints': args_with_hints,
            'functions': all_funcs
        }
    
    @staticmethod
    def check_docstrings(file_path: str) -> Dict[str, Any]:
        """
        Prüft Docstring Coverage.
        
        Args:
            file_path: Pfad zur Python-Datei
            
        Returns:
            Dict mit Docstring Analyse
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
            
            tree = ast.parse(source_code)
        except Exception as e:
            return {
                'valid': False,
                'file': file_path,
                'error': str(e)
            }
        
        functions_and_methods = []
        classes = []
        
        # Alle Funktionen, Methoden und Klassen sammeln
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                has_docstring = (
                    len(node.body) > 0 and
                    isinstance(node.body[0], ast.Expr) and
                    isinstance(node.body[0].value, ast.Constant) and
                    isinstance(node.body[0].value.value, str)
                )
                
                functions_and_methods.append({
                    'name': node.name,
                    'line': node.lineno,
                    'has_docstring': has_docstring,
                    'is_private': node.name.startswith('_')
                })
                
            elif isinstance(node, ast.ClassDef):
                has_docstring = (
                    len(node.body) > 0 and
                    isinstance(node.body[0], ast.Expr) and
                    isinstance(node.body[0].value, ast.Constant) and
                    isinstance(node.body[0].value.value, str)
                )
                
                classes.append({
                    'name': node.name,
                    'line': node.lineno,
                    'has_docstring': has_docstring
                })
        
        # Coverage berechnen (private Funktionen weniger wichtig)
        public_functions = [f for f in functions_and_methods if not f['is_private']]
        public_with_docs = [f for f in public_functions if f['has_docstring']]
        classes_with_docs = [c for c in classes if c['has_docstring']]
        
        func_coverage = (len(public_with_docs) / len(public_functions) * 100) if public_functions else 100
        class_coverage = (len(classes_with_docs) / len(classes) * 100) if classes else 100
        
        overall_coverage = (func_coverage + class_coverage) / 2 if classes else func_coverage
        
        return {
            'valid': overall_coverage > 70,
            'file': file_path,
            'function_coverage': func_coverage,
            'class_coverage': class_coverage,
            'overall_coverage': overall_coverage,
            'total_functions': len(public_functions),
            'functions_with_docs': len(public_with_docs),
            'total_classes': len(classes),
            'classes_with_docs': len(classes_with_docs),
            'missing_docs': {
                'functions': [f['name'] for f in public_functions if not f['has_docstring']],
                'classes': [c['name'] for c in classes if not c['has_docstring']]
            }
        }
    
    @staticmethod
    def run_tests(test_files: List[str]) -> Dict[str, Any]:
        """
        Führt Tests aus.
        
        Args:
            test_files: Liste von Test-Dateien
            
        Returns:
            Dict mit Test-Ergebnissen
        """
        if not test_files:
            return {
                'valid': True,
                'message': 'No test files to run',
                'results': {}
            }
        
        results = {}
        all_passed = True
        
        for test_file in test_files:
            try:
                # pytest ausführen
                result = subprocess.run(
                    [sys.executable, '-m', 'pytest', test_file, '-v', '--tb=short'],
                    capture_output=True,
                    text=True,
                    cwd=Path(test_file).parent
                )
                
                passed = result.returncode == 0
                all_passed = all_passed and passed
                
                results[test_file] = {
                    'passed': passed,
                    'returncode': result.returncode,
                    'stdout': result.stdout,
                    'stderr': result.stderr
                }
                
            except Exception as e:
                all_passed = False
                results[test_file] = {
                    'passed': False,
                    'error': str(e)
                }
        
        return {
            'valid': all_passed,
            'total_files': len(test_files),
            'passed_files': sum(1 for r in results.values() if r.get('passed', False)),
            'results': results
        }
    
    @staticmethod
    def check_error_handling(file_path: str) -> Dict[str, Any]:
        """
        Prüft Error Handling Coverage.
        
        Args:
            file_path: Pfad zur Python-Datei
            
        Returns:
            Dict mit Error Handling Analyse
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                source_code = f.read()
            
            tree = ast.parse(source_code)
        except Exception as e:
            return {
                'valid': False,
                'file': file_path,
                'error': str(e)
            }
        
        functions = []
        try_blocks = 0
        
        # Funktionen und Try-Blocks sammeln
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                has_try_block = any(isinstance(child, ast.Try) for child in ast.walk(node))
                functions.append({
                    'name': node.name,
                    'line': node.lineno,
                    'has_error_handling': has_try_block,
                    'is_private': node.name.startswith('_')
                })
                
            elif isinstance(node, ast.Try):
                try_blocks += 1
        
        # Coverage berechnen (nur public functions)
        public_functions = [f for f in functions if not f['is_private']]
        functions_with_error_handling = [f for f in public_functions if f['has_error_handling']]
        
        coverage = (len(functions_with_error_handling) / len(public_functions) * 100) if public_functions else 100
        
        return {
            'valid': coverage > 60,  # 60% threshold für error handling
            'file': file_path,
            'coverage': coverage,
            'total_functions': len(public_functions),
            'functions_with_error_handling': len(functions_with_error_handling),
            'total_try_blocks': try_blocks,
            'missing_error_handling': [f['name'] for f in public_functions if not f['has_error_handling']]
        }
    
    @staticmethod
    def validate_feature(feature_path: str) -> Dict[str, Any]:
        """
        Vollständige Feature-Validierung.
        
        Args:
            feature_path: Pfad zum Feature
            
        Returns:
            Dict mit Validierungs-Ergebnissen
        """
        feature_dir = Path(feature_path)
        
        if not feature_dir.exists():
            return {
                'valid': False,
                'error': f'Feature path does not exist: {feature_path}',
                'details': {}
            }
        
        results = {
            'syntax_valid': True,
            'imports_ok': True,
            'tests_passed': True,
            'type_hints_ok': True,
            'docstrings_ok': True,
            'error_handling_ok': True,
            'overall_valid': False,
            'details': {},
            'summary': {}
        }
        
        # Alle Python Files sammeln
        python_files = list(feature_dir.rglob('*.py'))
        test_files = [str(f) for f in python_files if 'test_' in f.name]
        code_files = [str(f) for f in python_files if 'test_' not in f.name]
        
        print(f"[VALIDATION] Validating {len(python_files)} Python files in {feature_path}")
        
        # Code Files validieren
        for py_file in code_files:
            file_str = str(py_file)
            file_name = Path(py_file).name
            
            # Syntax Check
            syntax_result = QualityGates.validate_python_syntax(file_str)
            if not syntax_result['valid']:
                results['syntax_valid'] = False
                results['details'][f'{file_name}_syntax'] = syntax_result
            
            # Imports Check
            imports_result = QualityGates.check_imports(file_str)
            if not imports_result['valid']:
                results['imports_ok'] = False
                results['details'][f'{file_name}_imports'] = imports_result
            
            # Type Hints Check
            type_hints_result = QualityGates.check_type_hints(file_str)
            if not type_hints_result['valid']:
                results['type_hints_ok'] = False
                results['details'][f'{file_name}_type_hints'] = type_hints_result
            
            # Docstrings Check
            docstrings_result = QualityGates.check_docstrings(file_str)
            if not docstrings_result['valid']:
                results['docstrings_ok'] = False
                results['details'][f'{file_name}_docstrings'] = docstrings_result
            
            # Error Handling Check
            error_handling_result = QualityGates.check_error_handling(file_str)
            if not error_handling_result['valid']:
                results['error_handling_ok'] = False
                results['details'][f'{file_name}_error_handling'] = error_handling_result
        
        # Tests ausführen
        if test_files:
            test_result = QualityGates.run_tests(test_files)
            if not test_result['valid']:
                results['tests_passed'] = False
                results['details']['tests'] = test_result
        
        # Overall validation
        results['overall_valid'] = all([
            results['syntax_valid'],
            results['imports_ok'],
            results['tests_passed']
            # Type hints, docstrings und error handling sind warnings, nicht critical
        ])
        
        # Summary erstellen
        results['summary'] = {
            'total_files': len(python_files),
            'code_files': len(code_files),
            'test_files': len(test_files),
            'critical_issues': not results['overall_valid'],
            'warnings': not all([
                results['type_hints_ok'],
                results['docstrings_ok'],
                results['error_handling_ok']
            ])
        }
        
        return results
    
    @staticmethod
    def generate_quality_report(validation_result: Dict[str, Any]) -> str:
        """
        Generiert Quality Report aus Validierungsergebnis.
        
        Args:
            validation_result: Ergebnis von validate_feature()
            
        Returns:
            Formatierter Quality Report
        """
        report = []
        report.append("=" * 70)
        report.append("QUALITY GATES REPORT")
        report.append("=" * 70)
        
        if 'error' in validation_result:
            report.append(f"ERROR: {validation_result['error']}")
            return "\n".join(report)
        
        summary = validation_result.get('summary', {})
        report.append(f"Total Files: {summary.get('total_files', 0)}")
        report.append(f"Code Files: {summary.get('code_files', 0)}")
        report.append(f"Test Files: {summary.get('test_files', 0)}")
        report.append("")
        
        # Status indicators
        def status_icon(is_ok: bool) -> str:
            return "✅" if is_ok else "❌"
        
        report.append("VALIDATION RESULTS:")
        report.append(f"{status_icon(validation_result['syntax_valid'])} Syntax Valid")
        report.append(f"{status_icon(validation_result['imports_ok'])} Imports OK")
        report.append(f"{status_icon(validation_result['tests_passed'])} Tests Passed")
        report.append(f"{'⚠️' if not validation_result['type_hints_ok'] else '✅'} Type Hints (Warning)")
        report.append(f"{'⚠️' if not validation_result['docstrings_ok'] else '✅'} Docstrings (Warning)")
        report.append(f"{'⚠️' if not validation_result['error_handling_ok'] else '✅'} Error Handling (Warning)")
        report.append("")
        
        # Overall result
        overall_status = "PASSED" if validation_result['overall_valid'] else "FAILED"
        report.append(f"OVERALL: {overall_status}")
        
        if summary.get('warnings', False):
            report.append("NOTE: Some warnings detected (not critical)")
        
        # Details für Fehler
        if not validation_result['overall_valid']:
            report.append("\nDETAILS:")
            report.append("-" * 50)
            
            for key, details in validation_result.get('details', {}).items():
                if not details.get('valid', True):
                    report.append(f"\n{key.upper()}:")
                    if 'errors' in details:
                        for error in details['errors']:
                            report.append(f"  - {error}")
                    elif 'missing' in details:
                        for missing in details['missing']:
                            report.append(f"  - Missing: {missing}")
        
        report.append("=" * 70)
        
        return "\n".join(report)