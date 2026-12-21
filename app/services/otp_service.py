
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
import hmac
OTP_EXPIRY_MINUTES = 5
MAX_OTP_ATTEMPTS = 5


def generate_otp():
    """Generate a cryptographically secure 6-digit OTP."""
    return f"{secrets.randbelow(900000) + 100000}"


def hash_otp(otp):
    """Hash an OTP before storing it in the database."""
    return hashlib.sha256(otp.encode("utf-8")).hexdigest()


def get_otp_expiry():
    """Return the OTP expiry timestamp."""
    return datetime.now(timezone.utc) + timedelta(
        minutes=OTP_EXPIRY_MINUTES
    )


def verify_otp(
    entered_otp,
    stored_otp_hash,
    expires_at,
    attempts
):
    """Verify OTP validity, expiry and attempt limits."""

    if attempts >= MAX_OTP_ATTEMPTS:
        return {
            "valid": False,
            "message": "Maximum OTP attempts exceeded."
        }

    if datetime.now(timezone.utc) >= expires_at:
        return {
            "valid": False,
            "message": "OTP has expired."
        }

    if not entered_otp or not entered_otp.isdigit():
        return {
            "valid": False,
            "message": "Invalid OTP."
        }

    entered_hash = hash_otp(entered_otp)

    if not hmac.compare_digest(
        entered_hash,
        stored_otp_hash
    ):
        return {
            "valid": False,
            "message": "Incorrect OTP.",
            "attempts_remaining": MAX_OTP_ATTEMPTS - attempts - 1
        }

    return {
        "valid": True,
        "message": "OTP verified successfully."
    }