from datetime import datetime, timezone
import hmac
import hashlib

from flask import current_app

from app import db
from app.models import User, OTPVerification

from app.services.phone_service import validate_phone_number
from app.services.otp_service import (
    generate_otp,
    get_otp_expiry,
    MAX_OTP_ATTEMPTS
)

def _hash_otp(otp):
    """Create a keyed HMAC hash of the OTP."""

    secret_key = current_app.config["SECRET_KEY"]

    return hmac.new(
        secret_key.encode("utf-8"),
        otp.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

def create_otp_verification(phone_number):
    """Generate an OTP and store its secure hash in the database."""

    phone_result = validate_phone_number(phone_number)

    if not phone_result["valid"]:
        return {
            "success": False,
            "message": phone_result["message"]
        }

    normalized_phone = phone_result["phone_number"]

    otp = generate_otp()

    try:
        # Invalidate previously generated, unused OTPs.
        OTPVerification.query.filter_by(
            phone_number=normalized_phone,
            is_used=False
        ).update(
            {"is_used": True},
            synchronize_session=False
        )

        # Store only the keyed hash, never the original OTP.
        verification = OTPVerification(
            phone_number=normalized_phone,
            otp_hash=_hash_otp(otp),
            expires_at=get_otp_expiry()
        )

        db.session.add(verification)
        db.session.commit()

        return {
            "success": True,
            "phone_number": normalized_phone,
            "otp": otp
        }

    except Exception:
        db.session.rollback()
        raise


def verify_phone_otp(phone_number, entered_otp):
    """Verify an OTP stored in the database."""

    phone_result = validate_phone_number(phone_number)

    if not phone_result["valid"]:
        return {
            "success": False,
            "message": phone_result["message"]
        }

    normalized_phone = phone_result["phone_number"]

    verification = (
        OTPVerification.query
        .filter_by(
            phone_number=normalized_phone,
            is_used=False
        )
        .order_by(OTPVerification.created_at.desc())
        .first()
    )

    if verification is None:
        return {
            "success": False,
            "message": "No active OTP found. Please request a new OTP."
        }

    if verification.attempts >= MAX_OTP_ATTEMPTS:
        return {
            "success": False,
            "message": "Maximum OTP attempts exceeded."
        }

    if datetime.now(timezone.utc) >= verification.expires_at:
        verification.is_used = True
        db.session.commit()

        return {
            "success": False,
            "message": "OTP has expired. Please request a new OTP."
        }

    if not entered_otp or not entered_otp.isdigit():
        return {
            "success": False,
            "message": "Invalid OTP format."
        }

    entered_hash = _hash_otp(entered_otp)

    if not hmac.compare_digest(
        entered_hash,
        verification.otp_hash
    ):
        verification.attempts += 1
        db.session.commit()

        return {
            "success": False,
            "message": "Incorrect OTP.",
            "attempts_remaining": (
                MAX_OTP_ATTEMPTS - verification.attempts
            )
        }

    verification.is_used = True
    db.session.commit()

    return {
        "success": True,
        "message": "Phone number verified successfully.",
        "phone_number": normalized_phone
    }  
def register_customer(full_name, phone_number, email=None):
    """Register a new customer after phone verification."""

    if not full_name or not full_name.strip():
        return {
            "success": False,
            "message": "Full name is required."
        }

    phone_result = validate_phone_number(phone_number)

    if not phone_result["valid"]:
        return {
            "success": False,
            "message": phone_result["message"]
        }

    normalized_phone = phone_result["phone_number"]

    existing_user = User.query.filter_by(
        phone_number=normalized_phone
    ).first()

    if existing_user:
        return {
            "success": False,
            "message": "An account with this phone number already exists."
        }

    # Check that this phone number has been successfully verified.
    verified_record = (
        OTPVerification.query
        .filter_by(
            phone_number=normalized_phone,
            is_used=True
        )
        .order_by(OTPVerification.created_at.desc())
        .first()
    )

    if verified_record is None:
        return {
            "success": False,
            "message": "Please verify your phone number first."
        }

    try:
        customer = User(
            full_name=full_name.strip(),
            phone_number=normalized_phone,
            email=email.strip().lower() if email else None,
            role="CUSTOMER",
            is_phone_verified=True
        )

        db.session.add(customer)
        db.session.commit()

        return {
            "success": True,
            "message": "Customer registered successfully.",
            "user_id": customer.id
        }

    except Exception:
        db.session.rollback()
        raise
