"""
Dataset Generator for HE-Auth MVP
Generates 200 test user records with encrypted passwords
"""

import os
import sys
import time
import random
import hashlib
import csv
import logging
from datetime import datetime
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from app import app, db, User, HEAuth
    print("Successfully imported Flask app components")
except ImportError as e:
    print(f"Error importing app components: {e}")
    sys.exit(1)

logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def generate_test_data():
    print("Initializing HE-Auth dataset generation...")
    he_auth = HEAuth()
    
    username_prefixes = [
        'user', 'test', 'demo', 'admin', 'guest', 'client', 'member', 'account',
        'alice', 'bob', 'charlie', 'diana', 'eve', 'frank', 'grace', 'henry'
    ]
    password_ranges = {
        'admin': (9000, 9999),
        'user': (1000, 8999),
        'test': (100, 999),
        'demo': (10, 99)
    }
    
    users_created = 0
    total_encryption_time = 0
    dataset = []
    
    print(f"Target: 200 users")
    print(f"Encryption: CKKS scheme with poly_modulus_degree {he_auth.poly_modulus_degree}")
    
    with app.app_context():
        User.query.delete()
        db.session.commit()
        print("Cleared existing user data")
        
        for i in range(200):
            prefix = random.choice(username_prefixes)
            suffix = random.randint(1, 9999)
            username = f"{prefix}_{suffix:04d}"
            
            while User.query.filter_by(username=username).first():
                suffix = random.randint(1, 9999)
                username = f"{prefix}_{suffix:04d}"
            
            if 'admin' in username:
                password_range = password_ranges['admin']
            elif 'test' in username:
                password_range = password_ranges['test']
            elif 'demo' in username:
                password_range = password_ranges['demo']
            else:
                password_range = password_ranges['user']
            
            base_password = random.randint(password_range[0], password_range[1])
            decimal_part = random.randint(0, 99)
            password = f"{base_password}.{decimal_part:02d}"
            
            try:
                encryption_result = he_auth.encrypt_password(password)
                new_user = User(
                    username=username,
                    encrypted_password=encryption_result['ciphertext']
                )
                
                db.session.add(new_user)
                users_created += 1
                total_encryption_time += encryption_result['encryption_time']
                
                dataset.append({
                    'username': username,
                    'encrypted_password': encryption_result['ciphertext'],
                    'created_at': datetime.now().isoformat()
                })
                
                if users_created % 20 == 0:
                    avg_encryption_time = total_encryption_time / users_created
                    print(f"Progress: {users_created}/200 users created")
                    logging.info(f"Generated {users_created}/200 users, avg encryption time: {avg_encryption_time:.3f}s")
            
            except Exception as e:
                print(f"Error creating user {username}: {str(e)}")
                logging.error(f"Error creating user {username}: {str(e)}")
                continue
        
        try:
            db.session.commit()
            print("All users committed to database")
            logging.info("All users committed to database")
            
            with open('dataset_summary.csv', 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=['username', 'encrypted_password', 'created_at'])
                writer.writeheader()
                writer.writerows(dataset)
            print("Dataset summary exported to dataset_summary.csv")
            logging.info("Dataset summary exported to dataset_summary.csv")
            
        except Exception as e:
            print(f"Error committing to database: {str(e)}")
            logging.error(f"Database commit error: {str(e)}")
            db.session.rollback()
            return False
    
    print("\nDATASET GENERATION COMPLETE")
    print(f"Total users created: {users_created}")
    print(f"Total encryption time: {total_encryption_time:.2f}s")
    print(f"Average encryption time: {total_encryption_time/users_created:.3f}s")
    logging.info(f"Dataset generated: {users_created} users, total encryption time: {total_encryption_time:.2f}s")
    
    return True

def verify_dataset():
    print("\nVerifying dataset...")
    with app.app_context():
        total_users = User.query.count()
        print(f"Total users in database: {total_users}")
        
        sample_users = User.query.limit(5).all()
        print("\nSample users:")
        for user in sample_users:
            print(f"   • {user.username} (encrypted: {user.encrypted_password[:20]}...)")
        
        unique_usernames = db.session.query(User.username).distinct().count()
        if unique_usernames == total_users:
            print("All usernames are unique")
            logging.info("Dataset verification: All usernames unique")
        else:
            print(f"Found {total_users - unique_usernames} duplicate usernames")
            logging.warning(f"Dataset verification: {total_users - unique_usernames} duplicate usernames")
        
        users_with_passwords = User.query.filter(User.encrypted_password.isnot(None)).count()
        print(f"Users with encrypted passwords: {users_with_passwords}/{total_users}")
        
        return total_users == 200

def create_sample_credentials():
    print("\nCreating sample credentials file...")
    with app.app_context():
        sample_users = User.query.limit(10).all()
        
        credentials_content = """# HE-Auth Sample Credentials
# Use these credentials to test the authentication system
# Format: username | original_password (for testing)

SAMPLE LOGIN CREDENTIALS:
========================

"""
        test_credentials = [
            ("demo_user", "1234.56"),
            ("test_admin", "9876.54"),
            ("alice_0001", "5432.10"),
            ("bob_0002", "7890.25"),
            ("guest_0003", "1111.11")
        ]
        
        for username, password in test_credentials:
            credentials_content += f"Username: {username}\n"
            credentials_content += f"Password: {password}\n"
            credentials_content += "-" * 30 + "\n"
        
        credentials_content += """
TESTING INSTRUCTIONS:
===================
1. Run: python app.py
2. Open: http://localhost:5000
3. Use any of the above credentials to login
4. Monitor app.log for performance metrics

NOTES:
- All passwords are numeric (CKKS requirement)
- Encryption time target: 250ms
- Authentication time target: 600ms
- System uses simulated HE for demo purposes
"""
        
        try:
            with open('sample_credentials.txt', 'w', encoding='utf-8') as f:
                f.write(credentials_content)
            print("Created sample_credentials.txt")
            logging.info("Sample credentials file created")
        except Exception as e:
            print(f"Error creating sample_credentials.txt: {str(e)}")
            logging.error(f"Error creating sample_credentials.txt: {str(e)}")
            raise
    
def main():
    print("HE-Auth Dataset Generator")
    load_dotenv()
    
    success = generate_test_data()
    if success:
        verify_success = verify_dataset()
        if verify_success:
            create_sample_credentials()
            print("\nDataset generation completed successfully!")
        else:
            print("Dataset verification failed")
            return False
    else:
        print("Dataset generation failed")
        return False
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        if success:
            print("\nScript completed successfully")
        else:
            print("\nScript failed")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\nScript interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")
        logging.error(f"Unexpected error: {str(e)}")
        sys.exit(1)