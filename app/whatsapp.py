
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


CHATBOT_MESSAGES = {
    "English": {
        "welcome": (
            "Welcome to Deva Wellness Webinar!\n\n"
            "Please select your preferred language:\n"
            "1. English\n"
            "2. Hindi\n"
            "3. Marathi\n\n"
            "Reply with 1, 2, or 3."
        ),
        "ask_name": "Great! Please enter your full name.",
        "ask_email": "Thanks! Please enter your email address.",
        "invalid_email": "Please enter a valid email address.",
        "confirm": (
            "Please confirm your registration:\n\n"
            "Name: {name}\n"
            "Email: {email}\n"
            "Registration Fee: ₹1,499\n\n"
            "Reply YES to confirm or NO to cancel."
        ),
        "payment": (
            "Thank you, {name}!\n\n"
            "Your Deva Wellness Webinar registration is saved.\n"
            "Registration fee: ₹1,499\n\n"
            "Complete your payment using this link:\n{payment_url}"
        ),
        "cancel": "Registration cancelled. Send HI whenever you want to start again."
    },

    "Hindi": {
        "welcome": (
            "देवा वेलनेस वेबिनार में आपका स्वागत है!\n\n"
            "कृपया अपनी पसंदीदा भाषा चुनें:\n"
            "1. English\n"
            "2. हिंदी\n"
            "3. मराठी\n\n"
            "1, 2 या 3 भेजें।"
        ),
        "ask_name": "कृपया अपना पूरा नाम लिखें।",
        "ask_email": "धन्यवाद! कृपया अपना ईमेल पता लिखें।",
        "invalid_email": "कृपया सही ईमेल पता दर्ज करें।",
        "confirm": (
            "कृपया अपनी रजिस्ट्रेशन जानकारी की पुष्टि करें:\n\n"
            "नाम: {name}\n"
            "ईमेल: {email}\n"
            "रजिस्ट्रेशन शुल्क: ₹1,499\n\n"
            "पुष्टि के लिए YES और रद्द करने के लिए NO भेजें।"
        ),
        "payment": (
            "धन्यवाद, {name}!\n\n"
            "देवा वेलनेस वेबिनार के लिए आपका पंजीकरण सेव हो गया है।\n"
            "पंजीकरण शुल्क: ₹1,499\n\n"
            "इस लिंक से भुगतान पूरा करें:\n{payment_url}"
        ),
        "cancel": "रजिस्ट्रेशन रद्द कर दिया गया है। दोबारा शुरू करने के लिए HI भेजें।"
    },

    "Marathi": {
        "welcome": (
            "देवा वेलनेस वेबिनारमध्ये आपले स्वागत आहे!\n\n"
            "कृपया तुमची आवडती भाषा निवडा:\n"
            "1. English\n"
            "2. हिंदी\n"
            "3. मराठी\n\n"
            "1, 2 किंवा 3 पाठवा."
        ),
        "ask_name": "कृपया तुमचे पूर्ण नाव लिहा.",
        "ask_email": "धन्यवाद! कृपया तुमचा ईमेल पत्ता लिहा.",
        "invalid_email": "कृपया योग्य ईमेल पत्ता टाका.",
        "confirm": (
            "कृपया तुमच्या नोंदणीची पुष्टी करा:\n\n"
            "नाव: {name}\n"
            "ईमेल: {email}\n"
            "नोंदणी शुल्क: ₹1,499\n\n"
            "पुष्टीसाठी YES आणि रद्द करण्यासाठी NO पाठवा."
        ),
        "payment": (
            "धन्यवाद, {name}!\n\n"
            "देवा वेलनेस वेबिनारसाठी तुमची नोंदणी सेव्ह झाली आहे.\n"
            "नोंदणी शुल्क: ₹1,499\n\n"
            "या लिंकद्वारे पेमेंट पूर्ण करा:\n{payment_url}"
        ),
        "cancel": "नोंदणी रद्द केली आहे. पुन्हा सुरू करण्यासाठी HI पाठवा."
    }
}

