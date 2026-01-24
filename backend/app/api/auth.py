from fastapi import APIRouter, HTTPException
from app.models.schemas import Token, UserIn, UserOut
from app.services import storage
from app.auth.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut)
def register(user: UserIn):
    if user.email in storage.USERS:
        raise HTTPException(status_code=400, detail="User already exists")
    user_id = storage.new_id()
    storage.USERS[user.email] = {
        "id": user_id,
        "email": user.email,
        "password": hash_password(user.password),
        "role": "admin",
    }
    return UserOut(id=user_id, email=user.email, role="admin")


@router.post("/login", response_model=Token)
def login(user: UserIn):
    stored = storage.USERS.get(user.email)
    if not stored or not verify_password(user.password, stored["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(subject=stored["id"])
    return Token(access_token=token)


@router.get("/me", response_model=UserOut)
def me():
    user = next(iter(storage.USERS.values()), None)
    if not user:
        raise HTTPException(status_code=401, detail="No user")
    return UserOut(id=user["id"], email=user["email"], role=user["role"])
