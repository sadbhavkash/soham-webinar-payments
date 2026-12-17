
import os
import requests
from dotenv import load_dotenv

load_dotenv()

WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
WHATSAPP_SEND_ENABLED = (
    os.getenv("WHATSAPP_SEND_ENABLED", "false").lower() == "true"
)
WEBINAR_DATE = os.getenv("WEBINAR_DATE", "")
WEBINAR_TIME = os.getenv("WEBINAR_TIME", "")
WHATSAPP_API_VERSION = os.getenv(
    "WHATSAPP_API_VERSION",
    "v23.0"
)
def format_whatsapp_number(phone):

    digits = "".join(filter(str.isdigit, str(phone)))

    # Handle Indian 10-digit numbers
    if len(digits) == 10:
        digits = "91" + digits

    # Handle Indian numbers with leading zero
    elif len(digits) == 11 and digits.startswith("0"):
        digits = "91" + digits[1:]

    # Validate Indian number format
    if len(digits) != 12 or not digits.startswith("91"):
        raise ValueError("Invalid Indian WhatsApp phone number")

    return digits



def send_text_message(phone, message):

    url = (
        f"https://graph.facebook.com/"
        f"{WHATSAPP_API_VERSION}/"
        f"{WHATSAPP_PHONE_NUMBER_ID}/messages"
    )

    phone = format_whatsapp_number(phone)

    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": message
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=15
    )

    response.raise_for_status()

    return response.json()


def send_webinar_confirmation(name, phone, zoom_url):

    url = (
        f"https://graph.facebook.com/"
        f"{WHATSAPP_API_VERSION}/"
        f"{WHATSAPP_PHONE_NUMBER_ID}/messages"
    )

    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    phone = format_whatsapp_number(phone)
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "template",
        "template": {
            "name": "soham_webinar_confirmation",
            "language": {
                "code": "en"
            },
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": name},
                        {"type": "text", "text": zoom_url},
                        {"type": "text", "text": WEBINAR_DATE},
                        {"type": "text", "text": WEBINAR_TIME}
                    ]
                }
            ]
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=15
    )

    response.raise_for_status()

    return response.json()


def send_payment_request(name, phone, payment_url):

    url = (
        f"https://graph.facebook.com/"
        f"{WHATSAPP_API_VERSION}/"
        f"{WHATSAPP_PHONE_NUMBER_ID}/messages"
    )

    # Extract the dynamic part of the Razorpay URL
    url_prefix = "https://rzp.io/rzp/"

    if not payment_url.startswith(url_prefix):
        raise ValueError("Unexpected Razorpay payment URL format")

    dynamic_url = payment_url[len(url_prefix):]

    if not dynamic_url:
        raise ValueError("Razorpay payment URL is incomplete")

    phone = format_whatsapp_number(phone)

    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "template",
        "template": {
            "name": "soham_webinar_payment_request",
            "language": {
                "code": "en"
            },
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": name},
                        {"type": "text", "text": payment_url}
                    ]
                },
                {
                    "type": "button",
                    "sub_type": "url",
                    "index": "0",
                    "parameters": [
                        {"type": "text", "text": dynamic_url}
                    ]
                }
            ]
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=15
    )

    response.raise_for_status()

    return response.json()
