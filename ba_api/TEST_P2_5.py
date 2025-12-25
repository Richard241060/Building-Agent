"""
Quick Test Script for P2.5 Features
Tests new key management and usage tracking endpoints
"""

import requests
import json
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

BASE_URL = "http://localhost:8000"
ADMIN_KEY = os.getenv("BA_ADMIN_KEY", "")
USER_KEY = os.getenv("BA_API_KEY", "")

# Colors
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def print_header(text):
    print(f"\n{BLUE}{'='*80}{RESET}")
    print(f"{BLUE}{text}{RESET}")
    print(f"{BLUE}{'='*80}{RESET}")


def print_test(text):
    print(f"\n{YELLOW}[TEST] {text}{RESET}")


def print_success(text):
    print(f"{GREEN}✓ {text}{RESET}")


def print_error(text):
    print(f"{RED}✗ {text}{RESET}")


def test_health():
    """Test that API is running"""
    print_test("Health Check")
    try:
        response = requests.get(f"{BASE_URL}/api/health", timeout=5)
        if response.status_code == 200:
            print_success(f"API is running: {response.json()}")
            return True
        else:
            print_error(f"Status: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API. Is it running?")
        print(f"  Try: cd E:\\Building_Agent\\ba_api && .\\START_BA_API.bat")
        return False
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_create_key():
    """Test creating a new API key"""
    print_test("Create New API Key (Admin only)")
    
    if not ADMIN_KEY:
        print_error("BA_ADMIN_KEY not set in .env")
        return False
    
    try:
        headers = {
            "X-API-Key": ADMIN_KEY,
            "Content-Type": "application/json"
        }
        
        payload = {
            "name": "Test Key via Script",
            "rate_limit": 200
        }
        
        response = requests.post(
            f"{BASE_URL}/api/keys",
            headers=headers,
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Created key: {data['key_id']}")
            print(f"  Name: {data['name']}")
            print(f"  Rate Limit: {data['rate_limit']}/hour")
            print(f"  API Key: {data['api_key'][:20]}...")
            print(f"\n  {YELLOW}⚠️ Save this key - it won't be shown again!{RESET}")
            return data['api_key']
        elif response.status_code == 401:
            print_error("Unauthorized - Admin key invalid")
            return False
        elif response.status_code == 404:
            print_error("Endpoint not found - P2.5 may not be integrated yet")
            return False
        else:
            print_error(f"Status: {response.status_code}")
            print(f"  Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_list_keys():
    """Test listing all API keys"""
    print_test("List All API Keys (Admin only)")
    
    if not ADMIN_KEY:
        print_error("BA_ADMIN_KEY not set")
        return False
    
    try:
        headers = {"X-API-Key": ADMIN_KEY}
        response = requests.get(
            f"{BASE_URL}/api/keys",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            keys = data.get('keys', [])
            count = data.get('count', 0)
            
            print_success(f"Found {count} keys")
            
            if count > 0:
                print(f"\n  Keys:")
                for key in keys:
                    status = "🟢 ACTIVE" if key.get('is_active') else "🔴 INACTIVE"
                    print(f"    {status} {key['key_id']}: {key['name']} ({key['rate_limit']}/h)")
                    print(f"       Total Requests: {key.get('total_requests', 0)}")
            
            return True
        else:
            print_error(f"Status: {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_usage_stats():
    """Test getting usage statistics"""
    print_test("Get Usage Statistics")
    
    if not USER_KEY:
        print_error("BA_API_KEY not set")
        return False
    
    try:
        headers = {"X-API-Key": USER_KEY}
        response = requests.get(
            f"{BASE_URL}/api/usage",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            stats = data.get('stats', {})
            
            print_success("Usage statistics retrieved")
            print(f"  Total Requests: {stats.get('total_requests', 0)}")
            print(f"  Period: {data.get('period', 'N/A')}")
            
            keys_stats = stats.get('keys', [])
            if keys_stats:
                print(f"\n  Per-Key Breakdown:")
                for key_stat in keys_stats[:5]:  # Show first 5
                    print(f"    {key_stat.get('key_name', 'Unknown')}: {key_stat.get('requests', 0)} requests")
            
            return True
        elif response.status_code == 404:
            print_error("Endpoint not found - P2.5 may not be integrated yet")
            return False
        else:
            print_error(f"Status: {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def test_chat_with_new_key(api_key):
    """Test chat endpoint with newly created key"""
    print_test("Test Chat with New Key")
    
    if not api_key:
        print_error("No API key provided")
        return False
    
    try:
        headers = {
            "X-API-Key": api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "message": "Hello! Test message with new key.",
            "history": []
        }
        
        print(f"  Sending message with new key...")
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Chat successful with new key")
            response_text = data.get('response', '')[:100]
            print(f"  Response: {response_text}...")
            return True
        else:
            print_error(f"Status: {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Error: {e}")
        return False


def main():
    """Run all P2.5 tests"""
    print_header("P2.5 KEY MANAGEMENT TESTS")
    print(f"\nBase URL: {BASE_URL}")
    
    if ADMIN_KEY:
        print(f"Admin Key: {ADMIN_KEY[:20]}...{ADMIN_KEY[-10:]}")
    else:
        print(f"{RED}Admin Key: NOT SET{RESET}")
    
    if USER_KEY:
        print(f"User Key: {USER_KEY[:20]}...{USER_KEY[-10:]}")
    else:
        print(f"{YELLOW}User Key: NOT SET{RESET}")
    
    print(f"\nStarting tests...")
    
    results = []
    
    # Test 1: Health Check
    if not test_health():
        print_error("\nAPI not reachable - stopping tests")
        return 1
    results.append(("Health Check", True))
    
    # Test 2: List existing keys
    results.append(("List Keys", test_list_keys()))
    
    # Test 3: Create new key
    new_key = test_create_key()
    results.append(("Create Key", bool(new_key)))
    
    # Test 4: List keys again (should show new key)
    if new_key:
        results.append(("List Keys (Updated)", test_list_keys()))
    
    # Test 5: Usage stats
    results.append(("Usage Stats", test_usage_stats()))
    
    # Test 6: Chat with new key
    if new_key:
        results.append(("Chat with New Key", test_chat_with_new_key(new_key)))
    
    # Summary
    print_header("TEST SUMMARY")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = f"{GREEN}✓ PASS{RESET}" if result else f"{RED}✗ FAIL{RESET}"
        print(f"  {status} - {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print(f"\n{GREEN}🎉 ALL P2.5 TESTS PASSED!{RESET}")
        return 0
    else:
        print(f"\n{YELLOW}⚠️ Some tests failed. Check output above.{RESET}")
        return 1


if __name__ == "__main__":
    import sys
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}Tests interrupted by user{RESET}")
        sys.exit(130)
