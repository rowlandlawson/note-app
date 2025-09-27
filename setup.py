#!/usr/bin/env python3
"""
Setup script for Note App API
Helps configure the .env file with Neon database settings
"""

import os
import sys
from pathlib import Path

def setup_environment():
    env_file = Path('.env')
    
    if env_file.exists():
        print(".env file already exists.")
        response = input("Do you want to overwrite it? (y/n): ")
        if response.lower() != 'y':
            print("Setup cancelled.")
            return
    
    print("\n=== Note App API Setup ===")
    print("Please provide your Neon PostgreSQL database details:")
    
    database_url = input("Neon Database URL (postgresql://username:password@host/dbname): ").strip()
    secret_key = input("JWT Secret Key (or press Enter to generate a random one): ").strip()
    
    if not secret_key:
        import secrets
        secret_key = secrets.token_urlsafe(32)
        print(f"Generated secret key: {secret_key}")
    
    env_content = f"""# Neon PostgreSQL Database
DATABASE_URL={database_url}

# JWT Authentication
SECRET_KEY={secret_key}
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# App Settings
DEBUG=True
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("\nâœ… .env file created successfully!")
    print("í³‹ Next steps:")
    print("1. Run: python main.py")
    print("2. Visit: http://localhost:8000/docs")
    print("3. Test the /health endpoint to verify database connection")

if __name__ == "__main__":
    setup_environment()
