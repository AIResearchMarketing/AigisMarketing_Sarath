"""
Authentication endpoints: signup, login, user info.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db, User
from auth_utils import get_password_hash, verify_password, create_access_token, get_current_user
from models.schemas import UserSignupRequest, UserLoginRequest

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/signup", response_model=None)
async def signup(
    request: UserSignupRequest,
    db: Session = Depends(get_db)
):
    """
    Create a new user account.
    """
    try:
        username = request.username
        email = request.email
        password = request.password

        print(f"[AUTH] Signup request received")
        print(f"[AUTH] Username: {username[:20] if username else 'None'}...")
        print(f"[AUTH] Email: {email[:30] if email else 'None'}...")
        print(f"[AUTH] Password length: {len(password) if password else 0} chars")

        # Validate password length FIRST (bcrypt limit is 72 bytes)
        if not password:
            raise HTTPException(status_code=400, detail="Password is required")

        # Check character length first (quick check)
        if len(password) > 72:
            raise HTTPException(
                status_code=400,
                detail="Password is too long. Maximum length is 72 characters. Please use a shorter password."
            )

        # Check byte length (more accurate for bcrypt)
        password_bytes = password.encode('utf-8')
        print(f"[AUTH] Password byte length: {len(password_bytes)} bytes")

        if len(password_bytes) > 72:
            raise HTTPException(
                status_code=400,
                detail=f"Password is too long. Maximum byte length is 72 bytes, but your password is {len(password_bytes)} bytes. Please use a shorter password."
            )

        print(f"[AUTH] ✓ Password validation passed: {len(password)} chars, {len(password_bytes)} bytes")

        # Check if username already exists
        existing_user = db.query(User).filter(User.username == username).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already exists")

        # Check if email already exists
        existing_email = db.query(User).filter(User.email == email.lower().strip()).first()
        if existing_email:
            raise HTTPException(status_code=400, detail="Email already exists")

        # Create new user
        hashed_password = get_password_hash(password)
        new_user = User(
            username=username,
            email=email.lower().strip(),
            password_hash=hashed_password
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        # Create access token
        access_token = create_access_token(data={"sub": new_user.username})

        print(f"[AUTH] User created: {new_user.username} ({new_user.email})")

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": new_user.id,
                "username": new_user.username,
                "email": new_user.email
            }
        }
    except HTTPException:
        # Re-raise HTTP exceptions (like username/email already exists)
        raise
    except ValueError as ve:
        # Handle validation errors (e.g., from Form() parameters)
        print(f"[AUTH] Validation error: {str(ve)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=422, detail=f"Validation error: {str(ve)}")
    except Exception as e:
        print(f"[AUTH] Signup error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to create account: {str(e)}")


@router.post("/login")
async def login(request: UserLoginRequest, db: Session = Depends(get_db)):
    """Login user and return JWT token"""
    # Try to find user by email
    user = db.query(User).filter(User.email == request.email.lower().strip()).first()
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Create access token
    access_token = create_access_token(data={"sub": user.username})

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    }


@router.get("/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "email_notifications_enabled": current_user.email_notifications_enabled
    }
