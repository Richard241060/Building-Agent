"""
Quick Validation: 127.0.0.1 Fix
Tests that using 127.0.0.1 resolves the 2s performance issue
"""
import requests
import time

print("="*60)
print("VALIDATION: 127.0.0.1 Fix")
print("="*60)

url = "http://127.0.0.1:8000/api/health"
samples = 5

print(f"\nTesting: {url}")
print(f"Samples: {samples}")
print()

times = []
for i in range(samples):
    start = time.time()
    try:
        r = requests.get(url, timeout=5)
        elapsed = (time.time() - start) * 1000
        times.append(elapsed)
        status = "✓" if r.status_code == 200 else "✗"
        print(f"  {status} Sample {i+1}: {elapsed:.0f}ms")
    except Exception as e:
        print(f"  ✗ Sample {i+1}: FAILED - {e}")

if times:
    avg = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)
    
    print()
    print("="*60)
    print(f"Average: {avg:.0f}ms")
    print(f"Min:     {min_time:.0f}ms")
    print(f"Max:     {max_time:.0f}ms")
    print("="*60)
    
    if avg < 100:
        print("\n✅ SUCCESS: Performance is now <100ms!")
        print("   Fix confirmed - use 127.0.0.1 instead of localhost")
    elif avg < 500:
        print("\n✅ GOOD: Performance is <500ms")
        print("   Target achieved!")
    else:
        print(f"\n⚠️  SLOW: Average {avg:.0f}ms still above target")
        print("   Further investigation needed")
else:
    print("\n❌ FAILED: No successful requests")
