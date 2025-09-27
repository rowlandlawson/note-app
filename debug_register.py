#!/usr/bin/env python3

import sys
import traceback
from app.main import app
from app.models import User, UserCreate, UserResponse
from app.database import get_db
from app.auth import get_password_hash
from sqlalchemy.orm import Session

def test_registration():
    """Test the registration process step by step"""
    print("Testing registration process...")
    
    # Test 1: Create UserCreate object
    try:
        user_data = UserCreate(
            email="debug@example.com",
            password="password123",
            full_name="Debug User"
        )
        print("✅ UserCreate object created successfully")
    except Exception as e:
        print(f"❌ Error creating UserCreate: {e}")
        return
    
    # Test 2: Check if user exists
    try:
        db = next(get_db())
        existing_user = db.query(User).filter(User.email == user_data.email).first()
        if existing_user:
            print(f"⚠️  User already exists: {existing_user.email}")
            # Delete the existing user for testing
            db.delete(existing_user)
            db.commit()
            print("✅ Deleted existing user")
        else:
            print("✅ No existing user found")
    except Exception as e:
        print(f"❌ Error checking existing user: {e}")
        traceback.print_exc()
        return
    finally:
        db.close()
    
    # Test 3: Hash password
    try:
        hashed_password = get_password_hash(user_data.password)
        print("✅ Password hashed successfully")
    except Exception as e:
        print(f"❌ Error hashing password: {e}")
        return
    
    # Test 4: Create User object
    try:
        db_user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name
        )
        print("✅ User object created successfully")
    except Exception as e:
        print(f"❌ Error creating User object: {e}")
        return
    
    # Test 5: Save to database
    try:
        db = next(get_db())
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        print(f"✅ User saved to database with ID: {db_user.id}")
    except Exception as e:
        print(f"❌ Error saving user to database: {e}")
        traceback.print_exc()
        return
    finally:
        db.close()
    
    # Test 6: Convert to UserResponse
    try:
        user_response = UserResponse.from_orm(db_user)
        print(f"✅ UserResponse created successfully: {user_response}")
    except Exception as e:
        print(f"❌ Error creating UserResponse: {e}")
        traceback.print_exc()
        return
    
    print("🎉 All tests passed! Registration should work.")

if __name__ == "__main__":
    test_registration()






