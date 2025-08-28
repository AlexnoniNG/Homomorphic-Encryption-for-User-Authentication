"""
HE-Auth MVP Automated Setup Script
Automates the setup process for Windows 11 development environment
"""

import os
import sys
import subprocess
import platform
import secrets
import time
from pathlib import Path

def print_banner():
    """Print setup banner"""
    print("=" * 70)
    print("🔐 HE-Auth MVP Setup Script")
    print("   Homomorphic Encryption Authentication System")
    print("=" * 70)

def check_system_requirements():
    """Check system requirements"""
    print("\n🔍 Checking system requirements...")
    
    python_version = sys.version_info
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
        print(f"❌ Python 3.8+ required. Current version: {sys.version}")
        return False
    print(f"✅ Python {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    if platform.system() != "Windows":
        print(f"⚠️ Warning: Optimized for Windows 11. Current OS: {platform.system()} {platform.release()}")
    else:
        print(f"✅ Windows {platform.release()}")
    
    try:
        subprocess.run(["git", "--version"], check=True, capture_output=True, text=True)
        print("✅ Git installed")
    except subprocess.CalledProcessError:
        print("❌ Git required. Install from https://git-scm.com/download/win")
        return False
    
    return True

def upgrade_pip():
    """Upgrade pip to latest version"""
    print("\n📦 Upgrading pip...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], check=True)
        print("✅ Pip upgraded")
    except subprocess.CalledProcessError as e:
        print(f"⚠️ Failed to upgrade pip: {e}. Continuing...")
        return False
    return True

def create_virtual_environment():
    """Create and activate virtual environment"""
    print("\n🛠️ Setting up virtual environment...")
    
    venv_path = Path("venv")
    if not venv_path.exists():
        try:
            subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
            print("✅ Virtual environment created")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to create virtual environment: {e}")
            return False
    else:
        print("✅ Virtual environment already exists")
    
    activate_script = venv_path / "Scripts" / "activate.bat"
    print(f"ℹ️ To activate manually, run: {activate_script}")
    return True

def install_dependencies():
    """Install Python dependencies"""
    print("\n📦 Installing dependencies...")
    
    requirements = [
        "flask==2.3.3",
        "flask-sqlalchemy",
        "python-dotenv",
        "psutil"
    ]
    
    try:
        subprocess.run([sys.executable, "-m", "pip", "install"] + requirements, check=True)
        print("✅ Dependencies installed")
        
        with open("requirements.txt", "w") as f:
            subprocess.run([sys.executable, "-m", "pip", "freeze"], stdout=f, check=True)
        print("✅ requirements.txt generated")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False
    
    return True

def create_env_file():
    """Create .env file with secret key"""
    print("\n🔑 Configuring environment...")
    
    env_path = Path(".env")
    if not env_path.exists():
        secret_key = secrets.token_hex(16)
        env_content = f"""FLASK_SECRET_KEY={secret_key}
SQLALCHEMY_DATABASE_URI=sqlite:///users.db
"""
        try:
            with open(env_path, "w") as f:
                f.write(env_content)
            print("✅ .env file created")
        except Exception as e:
            print(f"❌ Failed to create .env file: {e}")
            return False
    else:
        print("✅ .env file already exists")
    
    return True

def verify_setup():
    """Verify the setup by running a test command"""
    print("\n🔍 Verifying setup...")
    
    try:
        subprocess.run([sys.executable, "-c", "import flask, flask_sqlalchemy, dotenv, psutil"], check=True)
        print("✅ Imports successful")
        
        from app import app, db
        with app.app_context():
            db.create_all()
        print("✅ Database tables created")
        
    except Exception as e:
        print(f"❌ Setup verification failed: {str(e)}")
        return False
    
    return True

def main():
    print_banner()
    
    if not check_system_requirements():
        print("\n❌ Setup failed due to missing requirements")
        return False
    
    upgrade_pip()  # Optional, but recommended
    
    if not create_virtual_environment():
        print("\n❌ Setup failed during virtual environment creation")
        return False
    
    if not install_dependencies():
        print("\n❌ Setup failed during dependency installation")
        return False
    
    if not create_env_file():
        print("\n❌ Setup failed during environment configuration")
        return False
    
    if not verify_setup():
        print("\n❌ Setup verification failed")
        return False
    
    print("\n🎉 HE-Auth MVP setup completed successfully!")
    print("\nNext steps:")
    print("1. Activate virtual environment: venv\\Scripts\\activate")
    print("2. Run the application: python app.py")
    print("3. Generate dataset: python generate_data.py")
    print("4. Run tests: python test_app.py")
    print("5. Access at: http://localhost:5000")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n⚠️ Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Setup failed: {str(e)}")
        sys.exit(1)