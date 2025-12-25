"""
Quick Test Script for BA API - FIXED VERSION
Tests basic endpoints with proper error handling
"""

import requests
import json
import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

# Load .env from ba_api directory
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

API_KEY = os.getenv("BA_API_KEY", "")
BASE_URL = "http://127.0.0.1:8000"  # IPv4 direct - avoids 2s localhost DNS delay

# Colors for output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def print_header(text):
    """Print colored header"""
    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BLUE}{text}{RESET}")
    print(f"{BLUE}{'='*80}{RESET}")


def print_test(text):
    """Print test name"""
    print(f"\n{YELLOW}[TEST] {text}{RESET}")


def print_success(text):
    """Print success message"""
    print(f"{GREEN}✓ {text}{RESET}")


def print_error(text):
    """Print error message"""
    print(f"{RED}✗ {text}{RESET}")


def test_health():
    """Test health endpoint (no auth needed)"""
    print_test("Health Check (no auth)")
    try:
        response = requests.get(f"{BASE_URL}/api/health", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Status: {response.status_code}")
            print(f"  Response: {json.dumps(data, indent=2)}")
            return True
        else:
            print_error(f"Status: {response.status_code}")
            print(f"  Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API. Is it running?")
        print(f"  Try: cd E:\\Building_Agent\\ba_api && .\\START_BA_API.bat")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_status():
    """Test status endpoint (needs auth)"""
    print_test("Status Check (with auth)")
    
    if not API_KEY:
        print_error("BA_API_KEY not set in .env")
        return False
    
    try:
        headers = {"X-API-Key": API_KEY}
        response = requests.get(f"{BASE_URL}/api/status", headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Status: {response.status_code}")
            print(f"  BA Status: {data.get('ba_status', 'N/A')}")
            print(f"  Tool Count: {data.get('tool_count', 0)}")
            print(f"  Uptime: {data.get('uptime', 0):.1f}s")
            print(f"  API Version: {data.get('api_version', 'N/A')}")
            return True
        elif response.status_code == 401:
            print_error("Unauthorized - API Key invalid")
            print(f"  Your key: {API_KEY[:20]}...")
            return False
        else:
            print_error(f"Status: {response.status_code}")
            print(f"  Response: {response.text}")
            return False
            
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_tools_list():
    """Test tools list endpoint"""
    print_test("List Tools")
    
    if not API_KEY:
        print_error("BA_API_KEY not set")
        return False
    
    try:
        headers = {"X-API-Key": API_KEY}
        response = requests.get(f"{BASE_URL}/api/tools", headers=headers, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            tools = data.get('tools', [])
            count = data.get('count', 0)
            
            print_success(f"Status: {response.status_code}")
            print(f"  Available Tools: {count}")
            
            if count > 0:
                print(f"  Tool List:")
                for tool in tools[:10]:  # Show first 10
                    name = tool.get('name', 'N/A')
                    desc = tool.get('description', 'No description')[:50]
                    print(f"    - {name}: {desc}...")
                    
                if count > 10:
                    print(f"    ... and {count - 10} more")
            else:
                print_error("  No tools loaded - BA might not be initialized")
            
            return True
        else:
            print_error(f"Status: {response.status_code}")
            print(f"  Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_chat():
    """Test chat endpoint"""
    print_test("Chat Endpoint")
    
    if not API_KEY:
        print_error("BA_API_KEY not set")
        return False
    
    try:
        headers = {
            "X-API-Key": API_KEY,
            "Content-Type": "application/json"
        }
        
        payload = {
            "message": "Hallo BA! Kannst du mich hören? Antworte kurz.",
            "history": [],
            "stream": False
        }
        
        print(f"  Sending message: '{payload['message']}'")
        print(f"  Waiting for response (this may take 5-10 seconds)...")
        
        start_time = time.time()
        response = requests.post(
            f"{BASE_URL}/api/chat",
            headers=headers,
            json=payload,
            timeout=60  # BA can take time to respond
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            ba_response = data.get('response', 'N/A')
            
            print_success(f"Status: {response.status_code}")
            print(f"  Response Time: {elapsed:.1f}s")
            print(f"  BA Response: {ba_response[:200]}")
            
            if len(ba_response) > 200:
                print(f"    ... (truncated, total {len(ba_response)} chars)")
            
            # Check if response is in German
            if any(word in ba_response.lower() for word in ['hallo', 'ja', 'kann', 'ich']):
                print_success("  ✓ Response is in German")
            
            return True
        elif response.status_code == 503:
            print_error("BA system unavailable")
            print("  BA might still be initializing...")
            return False
        else:
            print_error(f"Status: {response.status_code}")
            print(f"  Response: {response.text[:200]}")
            return False
            
    except requests.exceptions.Timeout:
        print_error("Request timed out (>60s)")
        print("  BA might be stuck or very slow")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def main():
    """Run all tests"""
    print_header("BA API QUICK TEST")
    print(f"\nBase URL: {BASE_URL}")
    
    if API_KEY:
        print(f"API Key: {API_KEY[:20]}...{API_KEY[-10:]}")
    else:
        print(f"{RED}API Key: NOT SET{RESET}")
        print(f"{YELLOW}Warning: Most tests will fail without API key{RESET}")
    
    print(f"\nStarting tests...")
    
    results = []
    
    # Run tests
    results.append(("Health Check", test_health()))
    
    # Only continue if health check passed
    if results[0][1]:
        results.append(("Status Check", test_status()))
        results.append(("List Tools", test_tools_list()))
        results.append(("Chat Endpoint", test_chat()))
    else:
        print_error("\nAPI not reachable - skipping remaining tests")
    
    # Summary
    print_header("TEST SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = f"{GREEN}✓ PASS{RESET}" if result else f"{RED}✗ FAIL{RESET}"
        print(f"  {status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print(f"\n{GREEN}🎉 ALL TESTS PASSED! BA API is working correctly!{RESET}")
        return 0
    else:
        print(f"\n{YELLOW}⚠️ Some tests failed. Check the output above for details.{RESET}")
        
        if not API_KEY:
            print(f"\n{YELLOW}Tip: Set BA_API_KEY in .env file to run all tests{RESET}")
        
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}Tests interrupted by user{RESET}")
        sys.exit(130)
