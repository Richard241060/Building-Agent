"""
P3.1: Performance Investigation Script
Goal: Identify and fix performance anomaly (Local API 2037ms -> <500ms)
"""

import time
import requests
import cProfile
import pstats
import io
from datetime import datetime
import json

BASE_URL = "http://127.0.0.1:8000"  # IPv4 direct - avoids 2s localhost DNS delay
API_KEY = None  # Will be loaded from env

class PerformanceInvestigator:
    def __init__(self):
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "tests": [],
            "summary": {}
        }
    
    def check_api_running(self):
        """Check if BA API is running"""
        try:
            response = requests.get(f"{BASE_URL}/api/health", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def warmup_test(self, duration_seconds=900):
        """Run warmup test for specified duration (default 15 min)"""
        print(f"🔥 WARMUP: Running for {duration_seconds}s ({duration_seconds//60} min)...")
        print("This allows BA Wrapper to fully initialize.")
        
        start = time.time()
        count = 0
        
        while (time.time() - start) < duration_seconds:
            try:
                requests.get(f"{BASE_URL}/api/health", timeout=10)
                count += 1
                time.sleep(10)  # Every 10 seconds
                
                if count % 6 == 0:  # Every minute
                    elapsed = int(time.time() - start)
                    print(f"  ⏱️  {elapsed}s elapsed ({count} requests)...")
            except Exception as e:
                print(f"  ⚠️  Request failed: {e}")
        
        print(f"✅ WARMUP Complete: {count} requests in {duration_seconds}s")
        return count
    
    def measure_endpoint(self, endpoint, name, headers=None, samples=10):
        """Measure endpoint performance with multiple samples"""
        print(f"\n📊 Testing {name}: {endpoint}")
        
        times = []
        for i in range(samples):
            start = time.time()
            try:
                response = requests.get(f"{BASE_URL}{endpoint}", headers=headers, timeout=30)
                elapsed = (time.time() - start) * 1000  # ms
                times.append(elapsed)
                status = response.status_code
                print(f"  Sample {i+1}/{samples}: {elapsed:.0f}ms (HTTP {status})")
            except Exception as e:
                print(f"  Sample {i+1}/{samples}: FAILED - {e}")
                times.append(None)
        
        valid_times = [t for t in times if t is not None]
        
        if valid_times:
            result = {
                "endpoint": endpoint,
                "name": name,
                "samples": samples,
                "valid_samples": len(valid_times),
                "min_ms": min(valid_times),
                "max_ms": max(valid_times),
                "avg_ms": sum(valid_times) / len(valid_times),
                "median_ms": sorted(valid_times)[len(valid_times)//2],
                "times": valid_times
            }
        else:
            result = {
                "endpoint": endpoint,
                "name": name,
                "error": "All samples failed"
            }
        
        self.results["tests"].append(result)
        return result
    
    def profile_endpoint(self, endpoint, name):
        """Profile endpoint with cProfile"""
        print(f"\n🔬 Profiling {name}...")
        
        pr = cProfile.Profile()
        pr.enable()
        
        try:
            response = requests.get(f"{BASE_URL}{endpoint}", timeout=30)
            status = response.status_code
        except Exception as e:
            status = f"ERROR: {e}"
        
        pr.disable()
        
        # Capture stats
        s = io.StringIO()
        ps = pstats.Stats(pr, stream=s).sort_stats('cumulative')
        ps.print_stats(20)  # Top 20 functions
        
        profile_output = s.getvalue()
        
        # Save to file
        filename = f"P3_1_Profile_{name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, 'w') as f:
            f.write(f"Profile for {name} ({endpoint})\n")
            f.write(f"Status: {status}\n")
            f.write("="*80 + "\n")
            f.write(profile_output)
        
        print(f"  ✅ Profile saved to {filename}")
        return filename
    
    def run_baseline_tests(self, api_key=None):
        """Run baseline performance tests after warmup"""
        print("\n" + "="*80)
        print("BASELINE PERFORMANCE TESTS (After Warmup)")
        print("="*80)
        
        headers = {"X-API-Key": api_key} if api_key else None
        
        # Public endpoints
        self.measure_endpoint("/api/health", "Health Check (Public)", samples=10)
        
        # Protected endpoints (need API key)
        if api_key:
            self.measure_endpoint("/api/status", "Status Check (Protected)", headers, samples=10)
            self.measure_endpoint("/api/tools", "List Tools (Protected)", headers, samples=5)
        else:
            print("\n⚠️  No API key provided - skipping protected endpoints")
        
        # Summary
        print("\n" + "="*80)
        print("SUMMARY")
        print("="*80)
        
        for test in self.results["tests"]:
            if "error" not in test:
                print(f"\n{test['name']}:")
                print(f"  Avg: {test['avg_ms']:.0f}ms")
                print(f"  Min: {test['min_ms']:.0f}ms")
                print(f"  Max: {test['max_ms']:.0f}ms")
                print(f"  Target: <500ms {'✅' if test['avg_ms'] < 500 else '❌'}")
    
    def save_results(self):
        """Save results to JSON"""
        filename = f"P3_1_Results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)
        print(f"\n💾 Results saved to {filename}")
        return filename


def main():
    print("="*80)
    print("P3.1: PERFORMANCE INVESTIGATION")
    print("="*80)
    print("\nGoal: Fix performance anomaly")
    print("  Current: health 2037ms, status 2046ms")
    print("  Target:  health <500ms, status <500ms")
    print("="*80)
    
    investigator = PerformanceInvestigator()
    
    # Step 1: Check if API is running
    print("\n1️⃣  Checking if BA API is running...")
    if not investigator.check_api_running():
        print("\n❌ BA API not running!")
        print("\nPlease start BA API:")
        print("  cd E:\\building_agent\\ba_api")
        print("  .\\START_BA_API.bat")
        print("\nThen run this script again.")
        return
    
    print("✅ BA API is running")
    
    # Step 2: Ask about warmup
    print("\n2️⃣  Warmup Phase")
    print("\nThe hypothesis is that the slow performance is due to cold start.")
    print("We need to run the API for 15+ minutes to fully initialize.")
    
    response = input("\nRun 15-minute warmup now? (y/n): ").strip().lower()
    
    if response == 'y':
        investigator.warmup_test(duration_seconds=900)  # 15 minutes
    else:
        print("\n⏭️  Skipping warmup - assuming API already warmed up")
    
    # Step 3: Load API key
    print("\n3️⃣  Loading API key...")
    try:
        from dotenv import load_dotenv
        import os
        
        env_path = "E:\\building_agent\\ba_api\\.env"
        load_dotenv(env_path)
        api_key = os.getenv("BA_API_KEY")
        
        if api_key:
            print("✅ API key loaded")
        else:
            print("⚠️  No API key found - will skip protected endpoints")
    except Exception as e:
        print(f"⚠️  Could not load API key: {e}")
        api_key = None
    
    # Step 4: Run baseline tests
    print("\n4️⃣  Running baseline tests...")
    investigator.run_baseline_tests(api_key)
    
    # Step 5: Profile endpoints
    print("\n5️⃣  Profiling endpoints...")
    investigator.profile_endpoint("/api/health", "Health_Check")
    if api_key:
        investigator.profile_endpoint("/api/status", "Status_Check")
    
    # Step 6: Save results
    print("\n6️⃣  Saving results...")
    investigator.save_results()
    
    print("\n" + "="*80)
    print("P3.1 INVESTIGATION COMPLETE")
    print("="*80)
    print("\nNext steps:")
    print("1. Review profile outputs (P3_1_Profile_*.txt)")
    print("2. Check results JSON (P3_1_Results_*.json)")
    print("3. Identify bottlenecks")
    print("4. Implement optimizations")


if __name__ == "__main__":
    main()
