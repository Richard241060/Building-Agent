"""
P2.7 CORRECTED TEST SUITE - BA API Validation
==============================================

Tests actual BA API endpoints:
1. Chat & Feature Creation via Chat
2. Error Handling
3. Performance Baseline

Based on actual API structure from routes.py
"""

import requests
import json
import time
import os
from datetime import datetime
from typing import Dict, Any, List

# Configuration
BASE_URL = "https://192.168.178.99:8443/ba-api"  # NAS Reverse Proxy
LOCAL_URL = "http://127.0.0.1:8000"  # Direct to BA API (IPv4 - avoids 2s DNS delay)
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

def test_chat_feature_creation(name: str, use_nas: bool = False):
    """Test 1: Feature Creation via Chat"""
    url = f"{BASE_URL if use_nas else LOCAL_URL}/api/chat"
    
    payload = {
        "message": "Create a simple test feature called 'test_addition' that adds two numbers. Keep it minimal.",
        "history": []
    }
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    start = time.time()
    
    try:
        headers = {"X-API-Key": API_KEY, "Content-Type": "application/json"}
        response = requests.post(url, json=payload, headers=headers, verify=False, timeout=120)
        duration = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            if "response" in data and len(data["response"]) > 10:
                print(f"  {Colors.GREEN}✓ PASS{Colors.END} ({duration:.2f}s)")
                print(f"    Response length: {len(data['response'])} chars")
                results.add_test(name, True, duration, f"Chat response received")
                return True
            else:
                print(f"  {Colors.RED}✗ FAIL{Colors.END} - Empty or invalid response")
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

def test_tools_list(name: str, use_nas: bool = False):
    """Test: List available tools"""
    url = f"{BASE_URL if use_nas else LOCAL_URL}/api/tools"
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    start = time.time()
    
    try:
        headers = {"X-API-Key": API_KEY}
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        duration = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            if "tools" in data and "count" in data:
                print(f"  {Colors.GREEN}✓ PASS{Colors.END} ({duration:.2f}s)")
                print(f"    Available tools: {data['count']}")
                results.add_test(name, True, duration, f"{data['count']} tools found")
                return True
            else:
                print(f"  {Colors.RED}✗ FAIL{Colors.END} - Invalid response structure")
                results.add_test(name, False, duration, "Response missing tools/count")
                return False
        else:
            print(f"  {Colors.RED}✗ FAIL{Colors.END} - Status {response.status_code}")
            results.add_test(name, False, duration, f"HTTP {response.status_code}")
            return False
            
    except Exception as e:
        duration = time.time() - start
        print(f"  {Colors.RED}✗ FAIL{Colors.END} - {str(e)}")
        results.add_test(name, False, duration, str(e))
        return False

def test_ba_status(name: str, use_nas: bool = False):
    """Test: BA Status endpoint"""
    url = f"{BASE_URL if use_nas else LOCAL_URL}/api/status"
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    start = time.time()
    
    try:
        headers = {"X-API-Key": API_KEY}
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        duration = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            if "ba_status" in data and "api_version" in data:
                print(f"  {Colors.GREEN}✓ PASS{Colors.END} ({duration:.2f}s)")
                print(f"    BA Status: {data['ba_status']}, Tools: {data.get('tool_count', 'N/A')}")
                results.add_test(name, True, duration, f"BA Status: {data['ba_status']}")
                return True
            else:
                print(f"  {Colors.RED}✗ FAIL{Colors.END} - Invalid response structure")
                results.add_test(name, False, duration, "Response missing required fields")
                return False
        else:
            print(f"  {Colors.RED}✗ FAIL{Colors.END} - Status {response.status_code}")
            results.add_test(name, False, duration, f"HTTP {response.status_code}")
            return False
            
    except Exception as e:
        duration = time.time() - start
        print(f"  {Colors.RED}✗ FAIL{Colors.END} - {str(e)}")
        results.add_test(name, False, duration, str(e))
        return False

def test_auth_error(name: str, endpoint: str, use_nas: bool = False):
    """Test 2: Authentication Error Handling"""
    url = f"{BASE_URL if use_nas else LOCAL_URL}{endpoint}"
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    start = time.time()
    
    try:
        # No API key or wrong key
        headers = {"X-API-Key": "wrong_key_12345"}
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        duration = time.time() - start
        
        if response.status_code == 401:
            print(f"  {Colors.GREEN}✓ PASS{Colors.END} ({duration:.2f}s) - Correctly rejected")
            results.add_test(name, True, duration, "Unauthorized access blocked")
            return True
        else:
            print(f"  {Colors.RED}✗ FAIL{Colors.END} - Expected 401, got {response.status_code}")
            results.add_test(name, False, duration, f"Wrong status: {response.status_code}")
            return False
            
    except Exception as e:
        duration = time.time() - start
        print(f"  {Colors.RED}✗ FAIL{Colors.END} - {str(e)}")
        results.add_test(name, False, duration, str(e))
        return False

def test_chat_validation_error(name: str, use_nas: bool = False):
    """Test: Chat endpoint validation"""
    url = f"{BASE_URL if use_nas else LOCAL_URL}/api/chat"
    
    payload = {
        # Missing 'message' field
        "history": []
    }
    
    print(f"\n{Colors.BLUE}►{Colors.END} {name}")
    start = time.time()
    
    try:
        headers = {"X-API-Key": API_KEY, "Content-Type": "application/json"}
        response = requests.post(url, json=payload, headers=headers, verify=False, timeout=10)
        duration = time.time() - start
        
        if response.status_code == 422:
            print(f"  {Colors.GREEN}✓ PASS{Colors.END} ({duration:.2f}s) - Validation error caught")
            results.add_test(name, True, duration, "Validation working")
            return True
        else:
            print(f"  {Colors.RED}✗ FAIL{Colors.END} - Expected 422, got {response.status_code}")
            results.add_test(name, False, duration, f"Wrong status: {response.status_code}")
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
            if response.status_code == 200:
                times.append(duration)
        
        if not times:
            print(f"  {Colors.RED}✗ FAIL{Colors.END} - No successful requests")
            results.add_test(name, False, 0, "All requests failed")
            return False
        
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
            results.add_test(name, True, avg_time, f"Functional but slower")
            return True
            
    except Exception as e:
        print(f"  {Colors.RED}✗ FAIL{Colors.END} - {str(e)}")
        results.add_test(name, False, 0, str(e))
        return False

def main():
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}P2.7 CORRECTED TEST SUITE{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target: Actual BA API Endpoints")
    
    if not API_KEY:
        print(f"\n{Colors.RED}ERROR: BA_API_KEY not set!{Colors.END}")
        print("Set environment variable: BA_API_KEY=your_key_here")
        return False
    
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
    # TEST CATEGORY 1: BASIC ENDPOINTS
    # =======================================================================
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}CATEGORY 1: BASIC ENDPOINTS{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    
    test_ba_status("1.1 BA Status (Local)", use_nas=False)
    test_ba_status("1.2 BA Status (via NAS)", use_nas=True)
    test_tools_list("1.3 Tools List (Local)", use_nas=False)
    test_tools_list("1.4 Tools List (via NAS)", use_nas=True)
    
    # =======================================================================
    # TEST CATEGORY 2: ERROR HANDLING
    # =======================================================================
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}CATEGORY 2: ERROR HANDLING{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    
    test_auth_error("2.1 Auth Error (Status)", "/api/status", use_nas=False)
    test_auth_error("2.2 Auth Error (Tools)", "/api/tools", use_nas=False)
    test_chat_validation_error("2.3 Chat Validation Error", use_nas=False)
    
    # =======================================================================
    # TEST CATEGORY 3: PERFORMANCE
    # =======================================================================
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}CATEGORY 3: PERFORMANCE BASELINE{Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    
    test_performance("3.1 Health Check (Local)", "/api/health", "GET", use_nas=False)
    test_performance("3.2 Health Check (via NAS)", "/api/health", "GET", use_nas=True)
    test_performance("3.3 Status (Local)", "/api/status", "GET", use_nas=False)
    
    # =======================================================================
    # TEST CATEGORY 4: CHAT/FEATURE CREATION (OPTIONAL - SLOW)
    # =======================================================================
    print(f"\n{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.BLUE}CATEGORY 4: CHAT ENDPOINT (OPTIONAL){Colors.END}")
    print(f"{Colors.BLUE}{'='*70}{Colors.END}")
    print(f"{Colors.YELLOW}Note: Chat test can take 60-120 seconds{Colors.END}")
    
    user_input = input(f"\n{Colors.YELLOW}Run chat test? (y/N): {Colors.END}").lower()
    if user_input == 'y':
        test_chat_feature_creation("4.1 Feature via Chat (Local)", use_nas=False)
    else:
        print(f"  {Colors.YELLOW}⊘ SKIPPED{Colors.END} - Chat test skipped by user")
    
    # Print summary
    results.print_summary()
    
    # Save results
    report = {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total": results.passed + results.failed,
            "passed": results.passed,
            "failed": results.failed,
            "success_rate": f"{(results.passed/(results.passed+results.failed)*100):.1f}%" if results.passed + results.failed > 0 else "0%"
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
