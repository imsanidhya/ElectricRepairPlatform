
from flask import Blueprint, request, jsonify

from app.services.auth_service import (
    create_otp_verification,
    verify_phone_otp
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


# Request OTP
@auth_bp.route("/request-otp", methods=["POST"])
def request_otp():

    data = request.get_json(silent=True) or {}

    phone_number = data.get("phone_number")

    if not phone_number:
        return jsonify({
            "success": False,
            "message": "Phone number is required."
        }), 400

    result = create_otp_verification(
        phone_number=phone_number
    )

    if not result.get("success"):
        return jsonify(result), 400

    # SMS gateway integration will be added later.
    # Never return the actual OTP in the API response.

    return jsonify({
        "success": True,
        "message": "OTP generated successfully.",
        "phone_number": result["phone_number"]
    }), 200


# Verify OTP
@auth_bp.route("/verify-otp", methods=["POST"])
def verify_otp():

    data = request.get_json(silent=True) or {}

    phone_number = data.get("phone_number")
    entered_otp = data.get("otp")

    if not phone_number or not entered_otp:
        return jsonify({
            "success": False,
            "message": "Phone number and OTP are required."
        }), 400

    result = verify_phone_otp(
        phone_number=phone_number,
        entered_otp=entered_otp
    )

    if not result.get("success"):
        return jsonify(result), 400

    return jsonify({
        "success": True,
        "message": "Phone number verified successfully.",
        "phone_number": result["phone_number"]
    }), 200
