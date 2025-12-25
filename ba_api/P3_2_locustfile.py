"""
P3.2: Locust Load Testing Configuration for BA API

Usage:
    locust -f P3_2_locustfile.py --host=http://127.0.0.1:8000

Web UI: http://localhost:8089
"""

from locust import HttpUser, task, between, constant
import json
import os
from dotenv import load_dotenv

# Load API key
load_dotenv()
API_KEY = os.getenv("BA_API_KEY", "")


class BAAPIUser(HttpUser):
    """
    Simulates a user interacting with the BA API
    """
    
    # Wait time between requests (simulates real user behavior)
    wait_time = between(1, 3)  # 1-3 seconds between requests
    
    def on_start(self):
        """Called when a simulated user starts"""
        self.headers = {
            "X-API-Key": API_KEY,
            "Content-Type": "application/json"
        }
    
    @task(10)  # Weight: 10 (most common)
    def health_check(self):
        """Public health check endpoint - no auth required"""
        self.client.get("/api/health", name="Health Check")
    
    @task(5)  # Weight: 5 (medium frequency)
    def get_status(self):
        """Get BA status - requires auth"""
        self.client.get(
            "/api/status",
            headers=self.headers,
            name="Status Check"
        )
    
    @task(3)  # Weight: 3 (lower frequency)
    def list_tools(self):
        """List available tools - requires auth"""
        self.client.get(
            "/api/tools",
            headers=self.headers,
            name="List Tools"
        )
    
    @task(1)  # Weight: 1 (rare, heavy operation)
    def chat_request(self):
        """Chat endpoint - heavy operation"""
        payload = {
            "message": "Quick test: What is 2+2?",
            "history": []
        }
        
        self.client.post(
            "/api/chat",
            json=payload,
            headers=self.headers,
            name="Chat Request",
            timeout=120  # Chat can take longer
        )


class HealthCheckOnly(HttpUser):
    """
    User that only checks health endpoint (monitoring scenario)
    """
    wait_time = constant(1)  # Every second
    
    @task
    def health_check(self):
        self.client.get("/api/health", name="Health (Monitor)")


class StatusCheckUser(HttpUser):
    """
    User that primarily checks status (dashboard scenario)
    """
    wait_time = between(2, 5)
    
    def on_start(self):
        self.headers = {"X-API-Key": API_KEY}
    
    @task(3)
    def get_status(self):
        self.client.get(
            "/api/status",
            headers=self.headers,
            name="Status (Dashboard)"
        )
    
    @task(1)
    def list_tools(self):
        self.client.get(
            "/api/tools",
            headers=self.headers,
            name="Tools (Dashboard)"
        )


class ChatUser(HttpUser):
    """
    User that focuses on chat functionality (AI assistant scenario)
    """
    wait_time = between(5, 15)  # Realistic chat pauses
    
    def on_start(self):
        self.headers = {
            "X-API-Key": API_KEY,
            "Content-Type": "application/json"
        }
        self.conversation_history = []
    
    @task
    def chat_conversation(self):
        """Simulate a multi-turn conversation"""
        messages = [
            "What is Python?",
            "How do I install packages?",
            "Show me a hello world example",
            "Thanks!"
        ]
        
        message = messages[len(self.conversation_history) % len(messages)]
        
        payload = {
            "message": message,
            "history": self.conversation_history[-3:]  # Keep last 3 exchanges
        }
        
        with self.client.post(
            "/api/chat",
            json=payload,
            headers=self.headers,
            name="Chat Conversation",
            timeout=120,
            catch_response=True
        ) as response:
            if response.status_code == 200:
                try:
                    data = response.json()
                    if "response" in data:
                        self.conversation_history.append({
                            "role": "user",
                            "content": message
                        })
                        self.conversation_history.append({
                            "role": "assistant", 
                            "content": data["response"][:100]  # Truncate for memory
                        })
                        response.success()
                    else:
                        response.failure("No response in JSON")
                except:
                    response.failure("Invalid JSON response")
            else:
                response.failure(f"HTTP {response.status_code}")


# ============================================================================
# CUSTOM LOAD SHAPES FOR DIFFERENT SCENARIOS
# ============================================================================

from locust import LoadTestShape

class BaselineLoadShape(LoadTestShape):
    """
    Baseline test: 10 users for 2 minutes
    """
    def tick(self):
        run_time = self.get_run_time()
        
        if run_time < 120:  # 2 minutes
            return (10, 2)  # 10 users, spawn 2/sec
        
        return None


class NormalLoadShape(LoadTestShape):
    """
    Normal load: Ramp up to 25 users over 1 min, hold 4 min
    """
    def tick(self):
        run_time = self.get_run_time()
        
        if run_time < 60:  # Ramp up
            return (int(25 * run_time / 60), 5)
        elif run_time < 300:  # Hold at 25
            return (25, 5)
        
        return None


class PeakLoadShape(LoadTestShape):
    """
    Peak load: Ramp to 50 users, hold 5 min
    """
    def tick(self):
        run_time = self.get_run_time()
        
        if run_time < 60:  # Ramp up
            return (int(50 * run_time / 60), 10)
        elif run_time < 360:  # Hold at 50
            return (50, 10)
        
        return None


class StressTestShape(LoadTestShape):
    """
    Stress test: Ramp to 100 users over 2 min, hold 8 min
    """
    def tick(self):
        run_time = self.get_run_time()
        
        if run_time < 120:  # Ramp up slowly
            return (int(100 * run_time / 120), 10)
        elif run_time < 600:  # Hold at 100
            return (100, 10)
        
        return None


class SpikeTestShape(LoadTestShape):
    """
    Spike test: Sudden jump to 75 users, hold 5 min
    """
    def tick(self):
        run_time = self.get_run_time()
        
        if run_time < 5:  # Instant spike
            return (75, 25)
        elif run_time < 300:  # Hold
            return (75, 0)
        
        return None
