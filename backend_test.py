import requests
import sys
import json
from datetime import datetime

class PhotographyStudioAPITester:
    def __init__(self, base_url="https://lens-talk.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(datetime.now()) % 10000}"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None, timeout=10):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        if headers is None:
            headers = {'Content-Type': 'application/json'}

        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}"
            
            if not success:
                details += f" (Expected: {expected_status})"
                try:
                    error_data = response.json()
                    details += f", Response: {error_data}"
                except:
                    details += f", Response: {response.text[:200]}"

            self.log_test(name, success, details)
            return success, response.json() if success and response.content else {}

        except requests.exceptions.Timeout:
            self.log_test(name, False, "Request timeout")
            return False, {}
        except requests.exceptions.ConnectionError:
            self.log_test(name, False, "Connection error")
            return False, {}
        except Exception as e:
            self.log_test(name, False, f"Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_portfolio_endpoint(self):
        """Test portfolio endpoint"""
        success, response = self.run_test("Portfolio Endpoint", "GET", "portfolio", 200)
        if success and isinstance(response, list) and len(response) > 0:
            print(f"   📋 Portfolio items found: {len(response)}")
            # Check if portfolio items have required fields
            first_item = response[0]
            required_fields = ['title', 'description', 'category']
            missing_fields = [field for field in required_fields if field not in first_item]
            if missing_fields:
                self.log_test("Portfolio Data Structure", False, f"Missing fields: {missing_fields}")
            else:
                self.log_test("Portfolio Data Structure", True, "All required fields present")
        return success

    def test_packages_endpoint(self):
        """Test packages endpoint"""
        success, response = self.run_test("Packages Endpoint", "GET", "packages", 200)
        if success and isinstance(response, list) and len(response) > 0:
            print(f"   📦 Package items found: {len(response)}")
            # Check if package items have required fields
            first_item = response[0]
            required_fields = ['name', 'description', 'price', 'features']
            missing_fields = [field for field in required_fields if field not in first_item]
            if missing_fields:
                self.log_test("Package Data Structure", False, f"Missing fields: {missing_fields}")
            else:
                self.log_test("Package Data Structure", True, "All required fields present")
        return success

    def test_chat_endpoint(self):
        """Test chat endpoint with GPT-5 integration"""
        chat_data = {
            "session_id": self.session_id,
            "message": "Hello, I'm interested in wedding photography. Can you tell me about your services?"
        }
        
        print(f"   🗣️  Testing chat with session: {self.session_id}")
        print("   ⏳ Note: GPT-5 API calls may take 20-30 seconds...")
        success, response = self.run_test("Chat Endpoint", "POST", "chat", 200, chat_data, timeout=35)
        
        if success:
            if 'response' in response and 'session_id' in response:
                print(f"   💬 AI Response received: {response['response'][:100]}...")
                self.log_test("Chat Response Structure", True, "Valid response format")
                
                # Test if response is relevant to photography
                response_text = response['response'].lower()
                photography_keywords = ['wedding', 'photography', 'photo', 'shoot', 'session', 'package', 'service']
                if any(keyword in response_text for keyword in photography_keywords):
                    self.log_test("Chat Response Relevance", True, "Response contains photography-related content")
                else:
                    self.log_test("Chat Response Relevance", False, "Response may not be photography-related")
            else:
                self.log_test("Chat Response Structure", False, "Missing required response fields")
        
        return success

    def test_chat_follow_up(self):
        """Test follow-up chat message in same session"""
        chat_data = {
            "session_id": self.session_id,
            "message": "What are your package prices?"
        }
        
        print("   ⏳ Testing follow-up chat (may take 20-30 seconds)...")
        success, response = self.run_test("Chat Follow-up", "POST", "chat", 200, chat_data, timeout=35)
        
        if success and 'response' in response:
            response_text = response['response'].lower()
            price_keywords = ['price', 'cost', '$', 'package', 'pricing']
            if any(keyword in response_text for keyword in price_keywords):
                self.log_test("Chat Pricing Response", True, "Response contains pricing information")
            else:
                self.log_test("Chat Pricing Response", False, "Response may not contain pricing information")
        
        return success

    def test_messages_endpoint(self):
        """Test retrieving messages for a session"""
        success, response = self.run_test("Messages Retrieval", "GET", f"messages/{self.session_id}", 200)
        
        if success and isinstance(response, list):
            print(f"   📨 Messages retrieved: {len(response)}")
            if len(response) >= 2:  # Should have at least 2 messages from chat tests
                self.log_test("Message History", True, f"Found {len(response)} messages")
                
                # Check message structure
                first_msg = response[0]
                required_fields = ['role', 'content', 'session_id']
                missing_fields = [field for field in required_fields if field not in first_msg]
                if missing_fields:
                    self.log_test("Message Structure", False, f"Missing fields: {missing_fields}")
                else:
                    self.log_test("Message Structure", True, "All required fields present")
            else:
                self.log_test("Message History", False, "Expected more messages from previous chat tests")
        
        return success

    def test_lead_creation(self):
        """Test lead creation endpoint"""
        lead_data = {
            "session_id": self.session_id,
            "name": "Test User",
            "email": "test@example.com",
            "phone": "+1234567890",
            "shoot_type": "wedding",
            "preferred_date": "2024-06-15",
            "source": "website_chat"
        }
        
        success, response = self.run_test("Lead Creation", "POST", "leads", 200, lead_data)
        
        if success:
            required_fields = ['id', 'session_id', 'name', 'email']
            missing_fields = [field for field in required_fields if field not in response]
            if missing_fields:
                self.log_test("Lead Response Structure", False, f"Missing fields: {missing_fields}")
            else:
                self.log_test("Lead Response Structure", True, "All required fields present")
                print(f"   👤 Lead created with ID: {response.get('id', 'N/A')}")
        
        return success

    def test_error_handling(self):
        """Test API error handling"""
        # Test invalid chat data
        invalid_chat = {"message": "test"}  # Missing session_id
        success, _ = self.run_test("Invalid Chat Data", "POST", "chat", 422, invalid_chat)
        
        # Test invalid session for messages
        success2, _ = self.run_test("Invalid Session Messages", "GET", "messages/invalid_session", 200)
        
        return success and success2

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Photography Studio API Tests")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)

        # Test all endpoints
        self.test_root_endpoint()
        self.test_portfolio_endpoint()
        self.test_packages_endpoint()
        self.test_chat_endpoint()
        self.test_chat_follow_up()
        self.test_messages_endpoint()
        self.test_lead_creation()
        self.test_error_handling()

        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print("⚠️  Some tests failed. Check details above.")
            return 1

def main():
    tester = PhotographyStudioAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())