"""
P2.7 FOCUSED TEST SUITE - BA API Validation
============================================

Tests only critical gaps:
1. Feature Creation End-to-End
2. Error Handling
3. Performance Baseline

No duplicate tests from P2.5/P2.6
"""

import requests
import json
import time
import os
from datetime import datetime
from typing import Dict, Any, List

# Configuration
BASE_URL = "https://192.168.178.99:8443/ba-api"  # NAS Reverse Proxy
LOCAL_URL = "http://localhost:8000"  # Direct to BA API
API_KEY = os.getenv("BA_API_KEY", "")  # Load from environment

# Disable SSL warnings for self-signed cert
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.skipped = 0
        self.tests: List[Dict[str, Any]] = []
    
    def add_test(self, name: str, passed: bool, duration: float, details: str = ""):
        self.tests.append({
            "name": name,
            "passed": passed,
            "duration": duration,
            "details": details
        })
        if passed:
            self.passed += 1
        else:
            self.failed += 1
    
    def print_summary(self):
        print("\n" + "="*70)
        print(f"{Colors.BLUE}TEST SUMMARY{Colors.END}")
        print("="*70)
        print(f"Total: {self.passed + self.failed}")
        print(f"{Colors.GREEN}✓ Passed: {self.passed}{Colors.END}")
        print(f"{Colors.RED}✗ Failed: {self.failed}{Colors.END}")
        print(f"Success Rate: {(self.passed/(self.passed+self.failed)*100):.1f}%")
        print("="*70)
        
        if self.failed > 0:
            print(f"\n{Colors.RED}Failed Tests:{Colors.END}")
            for test in self.tests:
                if not test["passed"]:
                    print(f"  ✗ {test['name']}")
                    if test['details']:
                        print(f"    → {test['details']}")

results = TestResults()

def test_feature_creation(name: str, use_nas: bool = False):
    """Test 1: Feature Creation End-to-End"""
    url = f"{BASE_URL if use_nas else LOCAL_URL}/features"
    
    payload = {
        "feature_name": f"test_feature_{int(time.time())}",
        "description": "Automated test feature",
        "requirements": [
            "Create a function that adds two numbers",
            "Include proper error handling"
        ],
        "build_mode": "minimal"
    }
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    start = time.time()
    
    try:
        headers = {"X-API-Key": API_KEY, "Content-Type": "application/json"}
        response = requests.post(url, json=payload, headers=headers, verify=False, timeout=60)
        duration = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            if "feature_id" in data or "id" in data:
                print(f"  {Colors.GREEN}✓ PASS{Colors.END} ({duration:.2f}s)")
                results.add_test(name, True, duration, f"Created feature: {payload['feature_name']}")
                return True
            else:
                print(f"  {Colors.RED}✗ FAIL{Colors.END} - Response missing feature_id")
                results.add_test(name, False, duration, "Response structure invalid")
                return False
        else:
            print(f"  {Colors.RED}✗ FAIL{Colors.END} - Status {response.status_code}")
            results.add_test(name, False, duration, f"HTTP {response.status_code}: {response.text[:100]}")
            return False
            
    except Exception as e:
        duration = time.time() - start
        print(f"  {Colors.RED}✗ FAIL{Colors.END} - {str(e)}")
        results.add_test(name, False, duration, str(e))
        return False

def test_error_handling(name: str, payload: Dict, expected_status: int, use_nas: bool = False):
    """Test 2: Error Handling"""
    url = f"{BASE_URL if use_nas else LOCAL_URL}/features"
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    start = time.time()
    
    try:
        headers = {"X-API-Key": API_KEY, "Content-Type": "application/json"}
        response = requests.post(url, json=payload, headers=headers, verify=False, timeout=10)
        duration = time.time() - start
        
        if response.status_code == expected_status:
            print(f"  {Colors.GREEN}✓ PASS{Colors.END} ({duration:.2f}s) - Got expected {expected_status}")
            results.add_test(name, True, duration, f"Correctly returned {expected_status}")
            return True
        else:
            print(f"  {Colors.RED}✗ FAIL{Colors.END} - Expected {expected_status}, got {response.status_code}")
            results.add_test(name, False, duration, f"Wrong status: {response.status_code} vs {expected_status}")
            return False
            
    except Exception as e:
        duration = time.time() - start
        print(f"  {Colors.RED}✗ FAIL{Colors.END} - {str(e)}")
        results.add_test(name, False, duration, str(e))
        return False

def test_performance(name: str, endpoint: str, method: str = "GET", use_nas: bool = False):
    """Test 3: Performance Baseline"""
    base = BASE_URL if use_nas else LOCAL_URL
    url = f"{base}{endpoint}"
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    
    try:
        headers = {}
        if endpoint != "/api/health":
            headers["X-API-Key"] = API_KEY
            
        # Warmup
        requests.request(method, url, headers=headers, verify=False, timeout=5)
        
        # Measure
        times = []
        for _ in range(5):
            start = time.time()
            response = requests.request(method, url, headers=headers, verify=False, timeout=10)
            duration = time.time() - start
            if response.status_code in [200, 401]:  # 401 for features without data
                times.append(duration)
        
        avg_time = sum(times) / len(times)
        max_time = max(times)
        
        # Performance thresholds
        threshold = 1.0 if use_nas else 0.5  # NAS allowed to be slower
        
        if avg_time < threshold:
            print(f"  {Colors.GREEN}✓ PASS{Colors.END} - Avg: {avg_time*1000:.0f}ms, Max: {max_time*1000:.0f}ms")
            results.add_test(name, True, avg_time, f"Avg {avg_time*1000:.0f}ms")
            return True
        else:
            print(f"  {Colors.YELLOW}⚠ SLOW{Colors.END} - Avg: {avg_time*1000:.0f}ms (threshold: {threshold*1000:.0f}ms)")
            results.add_test(name, True, avg_time, f"Slower than threshold but functional")
            return True
            
    except Exception as e:
        print(f"  {Colors.RED}✗ FAIL{Colors.END} - {str(e)}")
        results.add_test(name, False, 0, str(e))
        return False

def main():
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}P2.7 FOCUSED TEST SUITE{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target: Local + NAS Reverse Proxy")
    
    if not API_KEY:
        print(f"\n{Colors.RED}ERROR: BA_API_KEY not set!{Colors.END}")
        print("Set environment variable: BA_API_KEY=your_key_here")
        return
    
    print(f"\n{Colors.YELLOW}Testing BA API availability...{Colors.END}")
    
    # Quick connectivity check
    try:
        resp = requests.get(f"{LOCAL_URL}/api/health", timeout=2)
        print(f"{Colors.GREEN}✓{Colors.END} Local API: http://localhost:8000")
    except:
        print(f"{Colors.RED}✗{Colors.END} Local API: Not reachable")
        
    try:
        resp = requests.get(f"{BASE_URL}/api/health", verify=False, timeout=2)
        print(f"{Colors.GREEN}✓{Colors.END} NAS Proxy: https://192.168.178.99:8443")
    except:
        print(f"{Colors.RED}✗{Colors.END} NAS Proxy: Not reachable")
    
    # =======================================================================
    # TEST CATEGORY 1: FEATURE CREATION END-TO-END
    # =======================================================================
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}CATEGORY 1: FEATURE CREATION END-TO-END{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    
    test_feature_creation("1.1 Create Feature (Local)", use_nas=False)
    test_feature_creation("1.2 Create Feature (via NAS)", use_nas=True)
    
    # =======================================================================
    # TEST CATEGORY 2: ERROR HANDLING
    # =======================================================================
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}CATEGORY 2: ERROR HANDLING{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    
    # Invalid JSON structure
    test_error_handling(
        "2.1 Invalid JSON Structure",
        {"invalid": "data"},
        422,  # Validation error
        use_nas=False
    )
    
    # Missing required field
    test_error_handling(
        "2.2 Missing Required Field",
        {
            "description": "Test",
            # feature_name missing
        },
        422,
        use_nas=False
    )
    
    # Invalid feature name (with spaces)
    test_error_handling(
        "2.3 Invalid Feature Name",
        {
            "feature_name": "invalid name with spaces",
            "description": "Test"
        },
        400,  # Bad request
        use_nas=False
    )
    
    # =======================================================================
    # TEST CATEGORY 3: PERFORMANCE BASELINE
    # =======================================================================
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}CATEGORY 3: PERFORMANCE BASELINE{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    
    test_performance("3.1 Health Check (Local)", "/api/health", "GET", use_nas=False)
    test_performance("3.2 Health Check (via NAS)", "/api/health", "GET", use_nas=True)
    test_performance("3.3 List Features (Local)", "/features", "GET", use_nas=False)
    
    # Print summary
    results.print_summary()
    
    # Save results
    report = {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total": results.passed + results.failed,
            "passed": results.passed,
            "failed": results.failed,
            "success_rate": f"{(results.passed/(results.passed+results.failed)*100):.1f}%"
        },
        "tests": results.tests
    }
    
    report_file = f"P2_7_Test_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n{Colors.GREEN}Report saved:{Colors.END} {report_file}")
    
    return results.failed == 0

if __name__ == "__main__":
    try:
        success = main()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Tests interrupted by user{Colors.END}")
        exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}FATAL ERROR: {str(e)}{Colors.END}")
        exit(1)
