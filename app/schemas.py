from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
import re

class UserBase(BaseModel):
    email: str  # Change from EmailStr to regular string
    full_name: Optional[str] = None
    
    @validator('email')
    def validate_email(cls, v):
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', v):
            raise ValueError('Invalid email format')
        return v

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}

# Rest of your schemas remain the same...
class NoteBase(BaseModel):
    title: str
    content: Optional[str] = None
    is_public: bool = False

class NoteCreate(NoteBase):
    pass

class NoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    is_public: Optional[bool] = None

class NoteResponse(NoteBase):
    id: int
    owner_id: int

    model_config = {"from_attributes": True}