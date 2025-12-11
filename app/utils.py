# app/utils.py
from passlib.context import CryptContext
from bson import ObjectId

# Use bcrypt_sha256 first to avoid bcrypt's 72-byte limit.
# Keep bcrypt as fallback for older hashes.
pwd_context = CryptContext(schemes=["argon2", "bcrypt_sha256", "bcrypt"], deprecated="auto")


# Maximum allowed password bytes (defensive).
MAX_PW_BYTES = 4096

def hash_password(password: str) -> str:
    if password is None:
        raise ValueError("password is required")
    if not isinstance(password, str):
        password = str(password)
    pw_bytes = password.encode("utf-8")
    if len(pw_bytes) > MAX_PW_BYTES:
        # Reject extremely large passwords early
        raise ValueError("password too long")
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    if plain is None or hashed is None:
        return False
    return pwd_context.verify(plain, hashed)

def oid_str(oid):
    return str(oid) if oid else None
