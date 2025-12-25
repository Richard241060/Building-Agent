"""
P3.3: Test BA API Tools Endpoint
Quick test script for PowerShell users
"""

import requests
import json

API_KEY = "Z1rrX1qgD8wa|QT8SXvp3!f3A~k3QGrm2}f7Xk4S@me7AR.fk"
BASE_URL = "http://127.0.0.1:8000"

headers = {"X-API-Key": API_KEY}

print("="*60)
print("P3.3: BA API TOOLS TEST")
print("="*60)
print()

# Test 1: Tools Endpoint
print("1. Testing /api/tools...")
try:
    response = requests.get(f"{BASE_URL}/api/tools", headers=headers, timeout=5)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        tool_count = len(data.get('tools', []))
        print(f"   ✅ Tools loaded: {tool_count}")
        
        if tool_count > 0:
            print(f"\n   Available tools:")
            for i, tool in enumerate(data['tools'][:10], 1):  # First 10
                name = tool.get('name', 'unknown')
                desc = tool.get('description', 'No description')[:60]
                print(f"      {i}. {name}: {desc}...")
            
            if tool_count > 10:
                print(f"      ... and {tool_count - 10} more")
    else:
        print(f"   ❌ Error: {response.text}")
except Exception as e:
    print(f"   ❌ Exception: {e}")

print()

# Test 2: Status Endpoint
print("2. Testing /api/status...")
try:
    response = requests.get(f"{BASE_URL}/api/status", headers=headers, timeout=5)
    print(f"   Status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        ba_status = data.get('ba_status', 'unknown')
        tool_count = data.get('tool_count', 0)
        uptime = data.get('uptime', 0)
        
        print(f"   ✅ BA Status: {ba_status}")
        print(f"   ✅ Tool Count: {tool_count}")
        print(f"   ✅ Uptime: {uptime:.1f}s")
    else:
        print(f"   ❌ Error: {response.text}")
except Exception as e:
    print(f"   ❌ Exception: {e}")

print()
print("="*60)
print("TEST COMPLETE")
print("="*60)
