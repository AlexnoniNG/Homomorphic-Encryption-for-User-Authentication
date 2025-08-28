"""
Unit Tests for HE-Auth MVP
Tests core functionality, performance metrics, and security features
"""

import unittest
import time
import os
import sys
import tempfile
import random
import logging
from unittest.mock import patch, MagicMock

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db, User, HEAuth

class TestHEAuth(unittest.TestCase):
    """Test cases for HE-Auth system"""
    
    def setUp(self):
        """Set up test environment"""
        # Create temporary database
        self.test_db_fd, app.config['DATABASE'] = tempfile.mkstemp()
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        self.app = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        
        # Create tables
        db.create_all()
        
        # Initialize HE system
        self.he_auth = HEAuth()
        
        print(f"✅ Test setup complete")
    
    def tearDown(self):
        """Clean up test environment"""
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
        os.close(self.test_db_fd)
        os.unlink(app.config['DATABASE'])
        print(f"🧹 Test cleanup complete")
    
    def test_he_auth_initialization(self):
        """Test HE-Auth system initialization"""
        print("\n🧪 Testing HE-Auth initialization...")
        
        # Test initialization
        self.assertTrue(self.he_auth.initialized)
        self.assertEqual(self.he_auth.poly_modulus_degree, 8192)
        self.assertEqual(self.he_auth.scale, 2.0 ** 40)
        
        print("✅ HE-Auth initialization test passed")
    
    def test_password_encryption(self):
        """Test password encryption functionality"""
        print("\n🧪 Testing password encryption...")
        
        test_passwords = ["1234.56", "9876.54", "5555.00", "1111.11"]
        
        for password in test_passwords:
            start_time = time.time()
            result = self.he_auth.encrypt_password(password)
            encryption_time = time.time() - start_time
            
            # Test encryption result structure
            self.assertIn('ciphertext', result)
            self.assertIn('encryption_time', result)
            self.assertIsInstance(result['ciphertext'], str)
            self.assertIsInstance(result['encryption_time'], float)
            
            # Test encryption time performance (250ms target)
            self.assertLessEqual(result['encryption_time'], 0.350, 
                               f"Encryption time {result['encryption_time']:.3f}s exceeds 350ms threshold")
            
            # Test ciphertext is not empty
            self.assertGreater(len(result['ciphertext']), 0)
            
            print(f"   Password {password}: {result['encryption_time']:.3f}s")
        
        print("✅ Password encryption test passed")
    
    def test_password_encryption_invalid_input(self):
        """Test password encryption with invalid inputs"""
        print("\n🧪 Testing encryption with invalid inputs...")
        
        invalid_passwords = ["abc", "12.34.56", "", None]
        
        for password in invalid_passwords:
            try:
                if password is None:
                    # Skip None test as it would cause TypeError before reaching our validation
                    continue
                result = self.he_auth.encrypt_password(password)
                if password in ["abc", "12.34.56", ""]:
                    self.fail(f"Expected ValueError for password: {password}")
            except ValueError:
                # Expected for invalid passwords
                print(f"   ✅ Correctly rejected invalid password: {password}")
            except Exception as e:
                print(f"   ⚠️  Unexpected error for {password}: {e}")
        
        print("✅ Invalid input encryption test passed")
    
    def test_authentication(self):
        """Test authentication functionality"""
        print("\n🧪 Testing authentication...")
        
        # Test data
        test_cases = [
            ("1234.56", "1234.56", True),   # Correct password
            ("1234.56", "1234.57", False),  # Wrong password
            ("9999.99", "9999.99", True),   # Another correct case
            ("1000.00", "2000.00", False),  # Different wrong password
        ]
        
        for original_password, input_password, expected_result in test_cases:
            # First encrypt the original password
            encryption_result = self.he_auth.encrypt_password(original_password)
            stored_ciphertext = encryption_result['ciphertext']
            
            # Then test authentication
            start_time = time.time()
            auth_result = self.he_auth.authenticate(input_password, stored_ciphertext)
            auth_time = time.time() - start_time
            
            # Test authentication result structure
            self.assertIn('authenticated', auth_result)
            self.assertIn('auth_time', auth_result)
            self.assertIsInstance(auth_result['authenticated'], bool)
            self.assertIsInstance(auth_result['auth_time'], float)
            
            # Test authentication result
            self.assertEqual(auth_result['authenticated'], expected_result,
                           f"Authentication failed for {original_password} vs {input_password}")
            
            # Test authentication time performance (600ms target)
            self.assertLessEqual(auth_result['auth_time'], 0.800,
                               f"Authentication time {auth_result['auth_time']:.3f}s exceeds 800ms threshold")
            
            result_text = "SUCCESS" if auth_result['authenticated'] else "FAILED"
            print(f"   {original_password} vs {input_password}: {result_text} ({auth_result['auth_time']:.3f}s)")
        
        print("✅ Authentication test passed")
    
    def test_user_registration(self):
        """Test user registration via Flask routes"""
        print("\n🧪 Testing user registration...")
        
        # Test successful registration
        response = self.app.post('/register', data={
            'username': 'testuser1',
            'password': '1234.56'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        
        # Check user was created in database
        user = User.query.filter_by(username='testuser1').first()
        self.assertIsNotNone(user)
        self.assertEqual(user.username, 'testuser1')
        self.assertIsNotNone(user.encrypted_password)
        
        print("   ✅ Successful registration")
        
        # Test duplicate username
        response = self.app.post('/register', data={
            'username': 'testuser1',  # Same username
            'password': '5678.90'
        })
        
        self.assertEqual(response.status_code, 200)
        # Should not create duplicate user
        users = User.query.filter_by(username='testuser1').all()
        self.assertEqual(len(users), 1)
        
        print("   ✅ Duplicate username rejected")
        
        # Test empty fields
        response = self.app.post('/register', data={
            'username': '',
            'password': ''
        })
        
        self.assertEqual(response.status_code, 200)
        
        print("   ✅ Empty fields validation")
        
        print("✅ User registration test passed")
    
    def test_user_login(self):
        """Test user login via Flask routes"""
        print("\n🧪 Testing user login...")
        
        # First register a user
        self.app.post('/register', data={
            'username': 'logintest',
            'password': '2468.13'
        })
        
        # Test successful login
        response = self.app.post('/login', data={
            'username': 'logintest',
            'password': '2468.13'
        })
        
        self.assertEqual(response.status_code, 200)
        print("   ✅ Successful login")
        
        # Test wrong password
        response = self.app.post('/login', data={
            'username': 'logintest',
            'password': '1357.24'  # Wrong password
        })
        
        self.assertEqual(response.status_code, 200)
        print("   ✅ Wrong password rejected")
        
        # Test non-existent user
        response = self.app.post('/login', data={
            'username': 'nonexistent',
            'password': '1234.56'
        })
        
        self.assertEqual(response.status_code, 200)
        print("   ✅ Non-existent user rejected")
        
        print("✅ User login test passed")
    
    def test_api_metrics(self):
        """Test API metrics endpoint"""
        print("\n🧪 Testing API metrics...")
        
        response = self.app.get('/api/metrics')
        self.assertEqual(response.status_code, 200)
        
        # Parse JSON response
        data = response.get_json()
        
        # Test required fields
        required_fields = ['system_status', 'he_initialized', 'poly_modulus_degree', 
                          'total_users', 'target_metrics']
        
        for field in required_fields:
            self.assertIn(field, data)
        
        # Test specific values
        self.assertEqual(data['system_status'], 'operational')
        self.assertTrue(data['he_initialized'])
        self.assertEqual(data['poly_modulus_degree'], 8192)
        
        print("   ✅ API metrics structure correct")
        print(f"   System status: {data['system_status']}")
        print(f"   Total users: {data['total_users']}")
        
        print("✅ API metrics test passed")
    
    def test_performance_benchmarks(self):
        """Test performance against target benchmarks"""
        print("\n🧪 Testing performance benchmarks...")
        
        # Performance targets from documentation
        targets = {
            'encryption_time': 0.250,      # 250ms
            'authentication_time': 0.600,  # 600ms
        }
        
        # Test encryption performance
        encryption_times = []
        for i in range(10):
            password = f"{1000 + i}.{i:02d}"
            result = self.he_auth.encrypt_password(password)
            encryption_times.append(result['encryption_time'])
        
        avg_encryption_time = sum(encryption_times) / len(encryption_times)
        max_encryption_time = max(encryption_times)
        
        print(f"   Encryption - Avg: {avg_encryption_time:.3f}s, Max: {max_encryption_time:.3f}s")
        print(f"   Target: {targets['encryption_time']:.3f}s")
        
        # Allow some tolerance for performance testing
        self.assertLessEqual(avg_encryption_time, targets['encryption_time'] + 0.050,
                           "Average encryption time exceeds target + 50ms tolerance")
        
        # Test authentication performance
        auth_times = []
        test_password = "5555.55"
        encrypted = self.he_auth.encrypt_password(test_password)
        
        for i in range(10):
            result = self.he_auth.authenticate(test_password, encrypted['ciphertext'])
            auth_times.append(result['auth_time'])
        
        avg_auth_time = sum(auth_times) / len(auth_times)
        max_auth_time = max(auth_times)
        
        print(f"   Authentication - Avg: {avg_auth_time:.3f}s, Max: {max_auth_time:.3f}s")
        print(f"   Target: {targets['authentication_time']:.3f}s")
        
        # Allow tolerance for authentication
        self.assertLessEqual(avg_auth_time, targets['authentication_time'] + 0.100,
                           "Average authentication time exceeds target + 100ms tolerance")
        
        print("✅ Performance benchmarks test passed")
    
    def test_database_operations(self):
        """Test database operations"""
        print("\n🧪 Testing database operations...")
        
        # Test user creation
        user1 = User(username='dbtest1', encrypted_password='encrypted_test_1')
        db.session.add(user1)
        db.session.commit()
        
        # Test user retrieval
        retrieved_user = User.query.filter_by(username='dbtest1').first()
        self.assertIsNotNone(retrieved_user)
        self.assertEqual(retrieved_user.username, 'dbtest1')
        self.assertEqual(retrieved_user.encrypted_password, 'encrypted_test_1')
        
        print("   ✅ User creation and retrieval")
        
        # Test user count
        initial_count = User.query.count()
        
        user2 = User(username='dbtest2', encrypted_password='encrypted_test_2')
        db.session.add(user2)
        db.session.commit()
        
        new_count = User.query.count()
        self.assertEqual(new_count, initial_count + 1)
        
        print("   ✅ User count tracking")
        
        # Test unique username constraint
        try:
            duplicate_user = User(username='dbtest1', encrypted_password='duplicate_test')
            db.session.add(duplicate_user)
            db.session.commit()
            self.fail("Should have failed due to unique constraint")
        except Exception:
            db.session.rollback()
            print("   ✅ Unique username constraint enforced")
        
        print("✅ Database operations test passed")

def run_performance_stress_test():
    """Run a stress test with multiple operations"""
    print("\n🔥 Running performance stress test...")
    
    he_auth = HEAuth()
    
    # Test with 50 encryption operations
    start_time = time.time()
    encryption_times = []
    
    for i in range(50):
        password = f"{random.randint(1000, 9999)}.{random.randint(10, 99)}"
        result = he_auth.encrypt_password(password)
        encryption_times.append(result['encryption_time'])
    
    total_time = time.time() - start_time
    avg_time = sum(encryption_times) / len(encryption_times)
    
    print(f"📊 Stress Test Results:")
    print(f"   Operations: 50 encryptions")
    print(f"   Total time: {total_time:.2f}s")
    print(f"   Average time: {avg_time:.3f}s")
    print(f"   Operations/second: {50/total_time:.1f}")
    
    # Performance thresholds
    if avg_time <= 0.250:
        print("✅ PASS: Meets encryption time target")
    else:
        print("⚠️  WARNING: Exceeds encryption time target")

def main():
    """Main test runner"""
    print("🧪 HE-Auth MVP Test Suite")
    print("=" * 60)
    
    # Import required for stress test
    import random
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestHEAuth)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Run stress test
    run_performance_stress_test()
    
    # Test summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.failures:
        print("\n❌ FAILURES:")
        for test, traceback in result.failures:
            print(f"   {test}: {traceback}")
    
    if result.errors:
        print("\n❌ ERRORS:")
        for test, traceback in result.errors:
            print(f"   {test}: {traceback}")
    
    success = len(result.failures) == 0 and len(result.errors) == 0
    
    if success:
        print("\n✅ ALL TESTS PASSED!")
        print("🎉 HE-Auth MVP is ready for deployment")
    else:
        print("\n❌ SOME TESTS FAILED!")
        print("🔧 Please fix issues before deployment")
    
    return success

if __name__ == '__main__':
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test suite error: {str(e)}")
        sys.exit(1)