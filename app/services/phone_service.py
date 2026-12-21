
import phonenumbers
from phonenumbers import NumberParseException


def validate_phone_number(phone_number, default_region=None):
    """
    Validate and normalize an international phone number.

    Example:
        +919876543210

    Returns:
        dict: Validation result and normalized number.
    """

    if not phone_number:
        return {
            "valid": False,
            "message": "Phone number is required."
        }

    try:
        parsed_number = phonenumbers.parse(
            phone_number,
            default_region
        )

        if not phonenumbers.is_valid_number(parsed_number):
            return {
                "valid": False,
                "message": "Invalid phone number."
            }

        normalized_number = phonenumbers.format_number(
            parsed_number,
            phonenumbers.PhoneNumberFormat.E164
        )

        return {
            "valid": True,
            "phone_number": normalized_number,
            "country_code": parsed_number.country_code,
            "message": "Valid phone number."
        }

    except NumberParseException:
        return {
            "valid": False,
            "message": "Unable to parse phone number. Include a valid country code."
        }
