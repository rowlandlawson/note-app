from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from datetime import timedelta
from dotenv import load_dotenv
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Note App API",
    description="A secure note-taking application with sharing capabilities",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

load_dotenv()

from app.database import get_db, engine, Base
from app.models import User, Note
from app.schemas import UserCreate, UserResponse, NoteCreate, NoteResponse, NoteUpdate
from app.auth import (
    get_current_user, create_access_token, 
    authenticate_user, get_password_hash,
    ACCESS_TOKEN_EXPIRE_MINUTES, OAuth2PasswordRequestForm,
    get_current_active_user
)

@app.on_event("startup")
def startup_event():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully!")
    except Exception as e:
        logger.error(f"Error creating tables: {e}", exc_info=True)

class Token(BaseModel):
    access_token: str
    token_type: str

class ShareNoteRequest(BaseModel):
    user_email: str

@app.get("/")
def read_root():
    return {
        "message": "Note App API is running!",
        "database": "Neon PostgreSQL",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "database": "connected",
            "environment": os.getenv("DEBUG", "production")
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connection failed: {str(e)}"
        )

@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    try:
        hashed_password = get_password_hash(user.password)
        
        db_user = User(
            email=user.email,
            hashed_password=hashed_password,
            full_name=user.full_name
        )
        
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        return UserResponse(
            id=db_user.id,
            email=db_user.email,
            full_name=db_user.full_name,
            is_active=db_user.is_active
        )
        
    except Exception as e:
        db.rollback()
        logger.error(f"Registration error for email {user.email}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during user registration"
        )

@app.post("/token", response_model=Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/notes", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
def create_note(
    note: NoteCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    try:
        db_note = Note(
            title=note.title,
            content=note.content,
            is_public=note.is_public,
            owner_id=current_user.id
        )
        db.add(db_note)
        db.commit()
        db.refresh(db_note)
        return db_note
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during note creation"
        )

@app.get("/notes", response_model=List[NoteResponse])
def get_notes(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    notes = db.query(Note).filter(
        (Note.owner_id == current_user.id) | 
        (Note.is_public == True) |
        (Note.shared_with.any(id=current_user.id))
    ).all()
    return notes

@app.get("/notes/my", response_model=List[NoteResponse])
def get_my_notes(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    notes = db.query(Note).filter(Note.owner_id == current_user.id).all()
    return notes

@app.get("/notes/{note_id}", response_model=NoteResponse)
def get_note(
    note_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if (note.owner_id != current_user.id and 
        not note.is_public and 
        current_user not in note.shared_with):
        raise HTTPException(status_code=403, detail="Not authorized to access this note")
    
    return note

@app.put("/notes/{note_id}", response_model=NoteResponse)
def update_note(
    note_id: int,
    note_update: NoteUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this note")
    
    try:
        if note_update.title is not None:
            note.title = note_update.title
        if note_update.content is not None:
            note.content = note_update.content
        if note_update.is_public is not None:
            note.is_public = note_update.is_public
        
        db.commit()
        db.refresh(note)
        return note
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during note update"
        )

@app.delete("/notes/{note_id}")
def delete_note(
    note_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this note")
    
    try:
        db.delete(note)
        db.commit()
        return {"message": "Note deleted successfully"}
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error during note deletion"
        )

@app.post("/notes/{note_id}/share")
def share_note(
    note_id: int,
    share_request: ShareNoteRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    note = db.query(Note).filter(Note.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    
    if note.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to share this note")
    
    user_to_share = db.query(User).filter(User.email == share_request.user_email).first()
    if not user_to_share:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user_to_share.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot share note with yourself")
    
    if user_to_share not in note.shared_with:
        try:
            note.shared_with.append(user_to_share)
            db.commit()
            return {"message": f"Note shared successfully with {share_request.user_email}"}
        except Exception as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error during note sharing"
            )
    else:
        return {"message": f"Note is already shared with {share_request.user_email}"}

@app.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_active_user)):
    return current_user

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)