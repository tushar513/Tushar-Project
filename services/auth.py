"""Salted password hashing, login check and server-side role guard."""
import os
import hmac
import hashlib
import streamlit as st
from database.db import fetch_one

ITERATIONS = 100_000


def hash_password(plain_password: str) -> str:
    """PBKDF2-HMAC-SHA256 with a random 16-byte salt."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256", plain_password.encode("utf-8"), salt, ITERATIONS)
    return f"{salt.hex()}:{dk.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Constant-time check of a candidate against salt:digest."""
    try:
        salt_hex, digest_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        candidate = hashlib.pbkdf2_hmac(
            "sha256", plain_password.encode("utf-8"), salt, ITERATIONS)
        return hmac.compare_digest(candidate, expected)
    except (ValueError, TypeError):
        return False


def authenticate_user(email: str, password: str) -> dict | None:
    """Return the user record if e-mail and password match."""
    clean_email = (email or "").strip().lower()
    if not clean_email or not password:
        return None
    user = fetch_one(
        """SELECT u.user_id, u.society_id, u.full_name, u.flat_no,
                  u.email, u.password_hash, u.role,
                  s.name AS society_name
           FROM users u
           JOIN societies s ON u.society_id = s.society_id
           WHERE LOWER(u.email) = ?;""",
        (clean_email,),
    )
    if user and verify_password(password, user["password_hash"]):
        user.pop("password_hash", None)
        return user
    return None


def require_role(allowed_roles: tuple[str, ...]) -> dict:
    """Enforce server-side authorisation before a page renders."""
    user = st.session_state.get("user")
    if not user:
        st.error("Authentication required. Please sign in.")
        st.stop()
    if user.get("role") not in allowed_roles:
        st.error("Access denied: your role is not authorised here.")
        st.stop()
    return user
