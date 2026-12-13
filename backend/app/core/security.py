import base64
import hashlib
import os
from datetime import UTC, datetime, timedelta
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from jose import jwt
from jose.exceptions import ExpiredSignatureError, JWTClaimsError, JWTError
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _get_encryption_key(key_override: str | None = None) -> bytes:
    """Derive 256-bit binary key from hex string or raw key."""
    raw = key_override or settings.CREDENTIALS_ENCRYPTION_KEY
    if len(raw) == 64:
        try:
            return bytes.fromhex(raw)
        except ValueError:
            pass
    # SHA-256 fallback derivation for arbitrary key strings
    return hashlib.sha256(raw.encode("utf-8")).digest()


def encrypt_credential(plain_text: str, key_override: str | None = None) -> str:
    """
    Encrypt sensitive credentials using Authenticated Encryption (AES-256-GCM).
    Format: enc:v1:<nonce_b64>:<ciphertext_and_tag_b64>
    Guarantees both confidentiality and tamper-proof authenticity.
    """
    if not plain_text or not plain_text.strip():
        return ""
    key = _get_encryption_key(key_override)
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)  # Standard 96-bit nonce for GCM
    ciphertext = aesgcm.encrypt(nonce, plain_text.strip().encode("utf-8"), None)
    nonce_b64 = base64.b64encode(nonce).decode("ascii")
    cipher_b64 = base64.b64encode(ciphertext).decode("ascii")
    return f"enc:v1:{nonce_b64}:{cipher_b64}"


def decrypt_credential(encrypted_text: str | None, key_override: str | None = None) -> str | None:
    """
    Decrypt credentials stored with encrypt_credential().
    Supports backward compatibility: if plaintext string is provided (e.g. legacy records),
    it returns it cleanly so migration can proceed without data loss.
    """
    if not encrypted_text or not encrypted_text.strip():
        return None
    val = encrypted_text.strip()
    if not val.startswith("enc:v1:"):
        # Legacy unencrypted record
        return val

    parts = val.split(":")
    if len(parts) != 4:
        raise ValueError("Malformed encrypted credential format")

    nonce = base64.b64decode(parts[2])
    ciphertext = base64.b64decode(parts[3])
    key = _get_encryption_key(key_override)
    aesgcm = AESGCM(key)
    decrypted = aesgcm.decrypt(nonce, ciphertext, None)
    return decrypted.decode("utf-8")


def mask_credential(credential: str | None) -> str | None:
    """
    Return masked preview of an API key for admin UI display (e.g. sk-proj-...a1b2).
    Never exposes full credentials to frontend or logs.
    """
    if not credential or not credential.strip():
        return None
    c = credential.strip()
    if len(c) <= 8:
        return "••••••••"
    return f"{c[:4]}••••••••{c[-4:]}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(
    subject: str | Any, expires_delta: timedelta | None = None
) -> str:
    """Create local application JWT token."""
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode = {"exp": expire, "sub": str(subject)}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_invitation_token(
    email: str,
    organization_id: str,
    role: str = "member",
    expires_days: int = 7,
) -> str:
    """
    Generate a tamper-proof invitation token for secure employee onboarding.
    Never transmits or stores plaintext credentials.
    """
    expire = datetime.now(UTC) + timedelta(days=expires_days)
    payload = {
        "exp": expire,
        "sub": email.lower(),
        "type": "invitation",
        "org_id": str(organization_id),
        "role": role,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def verify_invitation_token(token: str) -> dict[str, Any]:
    """Decode and validate employee invitation token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"verify_aud": False},
        )
        if payload.get("type") != "invitation":
            raise ValueError("Token is not an invitation token")
        return payload
    except ExpiredSignatureError as e:
        raise ValueError("Invitation token has expired") from e
    except JWTError as e:
        raise ValueError(f"Invalid invitation token: {str(e)}") from e


def create_supabase_test_token(
    sub: str,
    email: str,
    role: str = "authenticated",
    aud: str | None = "authenticated",
    user_metadata: dict[str, Any] | None = None,
    app_metadata: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
    secret_key: str | None = None,
) -> str:
    """
    Generate a valid Supabase Auth JWT token for tests and service-level interactions.
    Mimics Supabase's auth.jwt structure.
    """
    now = datetime.now(UTC)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(hours=1)

    payload: dict[str, Any] = {
        "iss": f"{settings.SUPABASE_URL}/auth/v1" if settings.SUPABASE_URL else "supabase",
        "sub": sub,
        "aud": aud or settings.SUPABASE_JWT_AUDIENCE,
        "exp": expire,
        "iat": now,
        "email": email,
        "role": role,
        "user_metadata": user_metadata or {},
        "app_metadata": app_metadata or {"provider": "email"},
    }

    key = secret_key or settings.SUPABASE_JWT_SECRET
    return jwt.encode(payload, key, algorithm=settings.SUPABASE_JWT_ALGORITHM)


def decode_supabase_token(token: str) -> dict[str, Any]:
    """
    Validate and decode access tokens server-side.
    Supports both Supabase Auth tokens and local application JWT tokens.
    Raises ValueError on invalid signatures, expired tokens, or malformed claims.
    """
    # 1. Try decoding with SUPABASE_JWT_SECRET
    try:
        payload = jwt.decode(
            token,
            settings.SUPABASE_JWT_SECRET,
            algorithms=[settings.SUPABASE_JWT_ALGORITHM],
            audience=settings.SUPABASE_JWT_AUDIENCE,
            options={"verify_aud": bool(settings.SUPABASE_JWT_AUDIENCE)},
        )
        return payload
    except ExpiredSignatureError as e:
        raise ValueError("Token has expired") from e
    except JWTClaimsError as e:
        raise ValueError("Invalid token claims") from e
    except JWTError:
        # If signature mismatch on Supabase key, attempt decoding with local SECRET_KEY
        pass

    # 2. Try decoding with local application SECRET_KEY
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"verify_aud": False},
        )
        return payload
    except ExpiredSignatureError as e:
        raise ValueError("Token has expired") from e
    except JWTClaimsError as e:
        raise ValueError("Invalid token claims") from e
    except JWTError as e:
        raise ValueError(f"Could not validate credentials: {str(e)}") from e
