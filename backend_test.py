#!/usr/bin/env python3
"""
Backend Testing Suite for Global Accessibility AI System
Tests all API endpoints and core functionality
"""

import requests
import json
import uuid
import time
from datetime import datetime
import sys

# Backend URL from frontend .env
BACKEND_URL = "https://accesomniai.preview.emergentagent.com/api"

# Expected countries list
EXPECTED_COUNTRIES = [
    "España", "United States", "Canada", "México", "Brasil", 
    "Argentina", "Chile", "Perú", "China", "Japan", 
    "Thailand", "Australia", "Russia", "India", "South Korea"
]

class BackendTester:
    def __init__(self):
        self.session_id = str(uuid.uuid4())
        self.test_results = []
        self.failed_tests = []
        
    def log_result(self, test_name, success, message, details=None):
        """Log test result"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        print(f"   {message}")
        if details:
            print(f"   Details: {details}")
        print()
        
        if not success:
            self.failed_tests.append(result)
    
    def test_health_check(self):
        """Test health check endpoint"""
        try:
            response = requests.get(f"{BACKEND_URL}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "healthy" and "Global Accessibility AI System" in data.get("service", ""):
                    self.log_result("Health Check", True, "Health endpoint working correctly", data)
                else:
                    self.log_result("Health Check", False, "Health endpoint returned unexpected data", data)
            else:
                self.log_result("Health Check", False, f"Health endpoint returned status {response.status_code}", response.text)
                
        except Exception as e:
            self.log_result("Health Check", False, f"Health endpoint failed with error: {str(e)}")
    
    def test_countries_api(self):
        """Test countries API endpoint"""
        try:
            response = requests.get(f"{BACKEND_URL}/countries", timeout=10)
            
            if response.status_code == 200:
                countries = response.json()
                
                if len(countries) == 15:
                    country_names = [country.get("name", "") for country in countries]
                    missing_countries = [name for name in EXPECTED_COUNTRIES if name not in country_names]
                    
                    if not missing_countries:
                        # Check structure of first country
                        first_country = countries[0]
                        required_fields = ["id", "name", "code", "language"]
                        missing_fields = [field for field in required_fields if field not in first_country]
                        
                        if not missing_fields:
                            self.log_result("Countries API", True, f"All 15 countries returned with correct structure", 
                                          f"Countries: {', '.join(country_names)}")
                        else:
                            self.log_result("Countries API", False, f"Countries missing required fields: {missing_fields}", first_country)
                    else:
                        self.log_result("Countries API", False, f"Missing expected countries: {missing_countries}", country_names)
                else:
                    self.log_result("Countries API", False, f"Expected 15 countries, got {len(countries)}", countries)
            else:
                self.log_result("Countries API", False, f"Countries endpoint returned status {response.status_code}", response.text)
                
        except Exception as e:
            self.log_result("Countries API", False, f"Countries endpoint failed with error: {str(e)}")
    
    def test_chat_api(self):
        """Test chat API endpoint with real accessibility question"""
        try:
            # Test with Spanish accessibility question
            chat_request = {
                "message": "¿Cuáles son los requisitos de accesibilidad para rampas en edificios públicos en España?",
                "session_id": self.session_id,
                "country": "ES",
                "language": "es"
            }
            
            response = requests.post(
                f"{BACKEND_URL}/chat", 
                json=chat_request,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check response structure
                required_fields = ["response", "session_id", "timestamp"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if not missing_fields:
                    ai_response = data.get("response", "")
                    
                    # Check if response is meaningful (not just error message)
                    if len(ai_response) > 50 and "problema técnico" not in ai_response.lower():
                        # Check if response contains accessibility-related content
                        accessibility_keywords = ["accesibilidad", "rampa", "edificio", "CTE", "pendiente", "discapacidad"]
                        keyword_found = any(keyword in ai_response.lower() for keyword in accessibility_keywords)
                        
                        if keyword_found:
                            self.log_result("Chat API - LLM Integration", True, 
                                          "Chat API working with meaningful AI responses", 
                                          f"Response length: {len(ai_response)} chars, Session: {data['session_id']}")
                        else:
                            self.log_result("Chat API - LLM Integration", False, 
                                          "AI response doesn't contain accessibility-related content", ai_response[:200])
                    else:
                        self.log_result("Chat API - LLM Integration", False, 
                                      "AI response too short or contains error message", ai_response)
                else:
                    self.log_result("Chat API - LLM Integration", False, 
                                  f"Chat response missing required fields: {missing_fields}", data)
            else:
                self.log_result("Chat API - LLM Integration", False, 
                              f"Chat endpoint returned status {response.status_code}", response.text)
                
        except Exception as e:
            self.log_result("Chat API - LLM Integration", False, f"Chat endpoint failed with error: {str(e)}")
    
    def test_chat_history(self):
        """Test chat history endpoint"""
        try:
            # First, ensure we have a chat message by sending one
            chat_request = {
                "message": "¿Qué ayudas económicas existen para personas con discapacidad en España?",
                "session_id": self.session_id,
                "country": "ES",
                "language": "es"
            }
            
            # Send chat message
            chat_response = requests.post(
                f"{BACKEND_URL}/chat", 
                json=chat_request,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if chat_response.status_code == 200:
                # Wait a moment for database write
                time.sleep(1)
                
                # Now test history retrieval
                history_response = requests.get(f"{BACKEND_URL}/chat/{self.session_id}", timeout=10)
                
                if history_response.status_code == 200:
                    history = history_response.json()
                    
                    if isinstance(history, list) and len(history) >= 1:
                        # Check structure of first message
                        first_message = history[0]
                        required_fields = ["id", "session_id", "user_message", "ai_response", "timestamp"]
                        missing_fields = [field for field in required_fields if field not in first_message]
                        
                        if not missing_fields:
                            self.log_result("Chat History API", True, 
                                          f"Chat history retrieved successfully with {len(history)} messages", 
                                          f"Session: {self.session_id}")
                        else:
                            self.log_result("Chat History API", False, 
                                          f"Chat history missing required fields: {missing_fields}", first_message)
                    else:
                        self.log_result("Chat History API", False, 
                                      f"Expected list with messages, got: {type(history)}", history)
                else:
                    self.log_result("Chat History API", False, 
                                  f"Chat history endpoint returned status {history_response.status_code}", 
                                  history_response.text)
            else:
                self.log_result("Chat History API", False, 
                              "Could not create chat message for history test", chat_response.text)
                
        except Exception as e:
            self.log_result("Chat History API", False, f"Chat history endpoint failed with error: {str(e)}")
    
    def test_accessibility_info_api(self):
        """Test accessibility information API"""
        try:
            # Test with Spain (ES) - should have sample data
            response = requests.get(f"{BACKEND_URL}/accessibility/ES", timeout=10)
            
            if response.status_code == 200:
                accessibility_info = response.json()
                
                if isinstance(accessibility_info, list) and len(accessibility_info) > 0:
                    # Check structure of first info item
                    first_info = accessibility_info[0]
                    required_fields = ["id", "country", "category", "title", "content"]
                    missing_fields = [field for field in required_fields if field not in first_info]
                    
                    if not missing_fields:
                        # Check if we have the expected categories
                        categories = [info.get("category") for info in accessibility_info]
                        expected_categories = ["legal", "physical", "digital", "financial"]
                        found_categories = [cat for cat in expected_categories if cat in categories]
                        
                        if len(found_categories) >= 3:  # At least 3 of 4 categories
                            self.log_result("Accessibility Info API", True, 
                                          f"Accessibility info retrieved successfully with {len(accessibility_info)} items", 
                                          f"Categories found: {', '.join(found_categories)}")
                        else:
                            self.log_result("Accessibility Info API", False, 
                                          f"Missing expected categories. Found: {found_categories}", categories)
                    else:
                        self.log_result("Accessibility Info API", False, 
                                      f"Accessibility info missing required fields: {missing_fields}", first_info)
                else:
                    self.log_result("Accessibility Info API", False, 
                                  f"Expected list with accessibility info, got: {type(accessibility_info)}", 
                                  accessibility_info)
            else:
                self.log_result("Accessibility Info API", False, 
                              f"Accessibility info endpoint returned status {response.status_code}", response.text)
                
        except Exception as e:
            self.log_result("Accessibility Info API", False, f"Accessibility info endpoint failed with error: {str(e)}")
    
    def test_accessibility_info_nonexistent_country(self):
        """Test accessibility info API with non-existent country"""
        try:
            response = requests.get(f"{BACKEND_URL}/accessibility/XX", timeout=10)
            
            if response.status_code == 200:
                accessibility_info = response.json()
                
                if isinstance(accessibility_info, list) and len(accessibility_info) == 0:
                    self.log_result("Accessibility Info API - Non-existent Country", True, 
                                  "Correctly returns empty list for non-existent country")
                else:
                    self.log_result("Accessibility Info API - Non-existent Country", False, 
                                  f"Expected empty list, got: {accessibility_info}")
            else:
                self.log_result("Accessibility Info API - Non-existent Country", False, 
                              f"Unexpected status code {response.status_code} for non-existent country", response.text)
                
        except Exception as e:
            self.log_result("Accessibility Info API - Non-existent Country", False, 
                          f"Non-existent country test failed with error: {str(e)}")
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("=" * 60)
        print("GLOBAL ACCESSIBILITY AI SYSTEM - BACKEND TESTING")
        print("=" * 60)
        print(f"Testing against: {BACKEND_URL}")
        print(f"Session ID: {self.session_id}")
        print("=" * 60)
        print()
        
        # Run all tests
        self.test_health_check()
        self.test_countries_api()
        self.test_chat_api()
        self.test_chat_history()
        self.test_accessibility_info_api()
        self.test_accessibility_info_nonexistent_country()
        
        # Summary
        print("=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = len([r for r in self.test_results if r["success"]])
        failed_tests = len(self.failed_tests)
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        print()
        
        if self.failed_tests:
            print("FAILED TESTS:")
            for test in self.failed_tests:
                print(f"❌ {test['test']}: {test['message']}")
            print()
        
        return passed_tests == total_tests

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    
    if success:
        print("🎉 All backend tests passed!")
        sys.exit(0)
    else:
        print("💥 Some backend tests failed!")
        sys.exit(1)