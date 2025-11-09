from fastapi import HTTPException, Depends, Header, Query
from typing import Optional
import secrets
from datetime import datetime, timedelta

# Simple session storage (in production, use Redis or database)
active_sessions = {}


def create_session(username: str, role: str) -> str:
    """Create a session token for authenticated user."""
    token = secrets.token_urlsafe(32)
    active_sessions[token] = {
        'username': username,
        'role': role,
        'created_at': datetime.now()
    }
    return token


def verify_session(
    authorization: Optional[str] = Header(None, alias="Authorization"),
    token: Optional[str] = Query(None)
) -> dict:
    """Verify session token and return user info.
    
    Supports both Authorization header (Bearer token) and query parameter for backward compatibility.
    """
    # Try Authorization header first (Bearer token)
    auth_token = None
    if authorization:
        # Remove "Bearer " prefix if present
        if authorization.startswith("Bearer "):
            auth_token = authorization[7:]
        else:
            auth_token = authorization
    
    # Fallback to query parameter
    if not auth_token and token:
        auth_token = token
    
    if not auth_token:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    session = active_sessions.get(auth_token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session. Please login again.")
    
    # Check if session is expired (24 hours)
    if datetime.now() - session['created_at'] > timedelta(hours=24):
        del active_sessions[auth_token]
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")
    
    # Add user_id from username lookup (for pharmacy staff endpoints)
    from .db import DB
    import os
    db = DB()
    user = db.users.find_one({"username": session['username']})
    if user:
        session['user_id'] = str(user.get('_id'))
        session['pharmacy_id'] = user.get('pharmacy_id', '')
    
    return session


def require_admin(session: dict = Depends(verify_session)) -> dict:
    """Require admin role."""
    if session.get('role') != 'admin':
        raise HTTPException(status_code=403, detail="Admin access required")
    return session

def require_pharmacy_staff(session: dict = Depends(verify_session)) -> dict:
    """Require pharmacy staff role."""
    if session.get('role') not in ['admin', 'pharmacy']:
        raise HTTPException(status_code=403, detail="Pharmacy staff access required")
    return session

