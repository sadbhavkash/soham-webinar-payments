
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


def send_image_message(phone, image_url):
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
        "type": "image",
        "image": {
            "link": image_url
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



def send_language_buttons(phone):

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
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": "Welcome to DEVA Wellness! 🌿\n\nPlease select your preferred language:"
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": "lang_english",
                            "title": "English"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "lang_hindi",
                            "title": "हिंदी"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "lang_marathi",
                            "title": "मराठी"
                        }
                    }
                ]
            }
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


def send_batch_list(phone, language="English"):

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

    batch_text = {
        "English": "Choose your preferred workout batch:",
        "Hindi": "अपना पसंदीदा वर्कआउट बैच चुनें:",
        "Marathi": "तुमचा आवडता वर्कआउट बॅच निवडा:"
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {
                "text": batch_text.get(language, batch_text["English"])
            },
            "action": {
                "button": "View Workout Batches",
                "sections": [
                    {
                        "title": "Morning Batches",
                        "rows": [
                            {
                                "id": "batch_1",
                                "title": "5:00 AM – 6:00 AM"
                            },
                            {
                                "id": "batch_2",
                                "title": "6:00 AM – 7:00 AM"
                            },
                            {
                                "id": "batch_3",
                                "title": "7:30 AM – 8:30 AM"
                            }
                        ]
                    },
                    {
                        "title": "Evening Batch",
                        "rows": [
                            {
                                "id": "batch_4",
                                "title": "5:00 PM – 6:00 PM"
                            }
                        ]
                    }
                ]
            }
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


def send_confirmation_buttons(phone, language="English"):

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

    messages = {
        "English": {
            "body": "Please review your registration details. Would you like to continue?",
            "confirm": "Confirm Registration",
            "change": "Change Batch"
        },
        "Hindi": {
            "body": "कृपया अपनी रजिस्ट्रेशन जानकारी जांचें। क्या आप आगे बढ़ना चाहते हैं?",
            "confirm": "रजिस्ट्रेशन करें",
            "change": "बैच बदलें"
        },
        "Marathi": {
            "body": "कृपया तुमची नोंदणी माहिती तपासा. तुम्हाला पुढे जायचे आहे का?",
            "confirm": "नोंदणी निश्चित करा",
            "change": "बॅच बदला"
        }
    }

    msg = messages.get(language, messages["English"])

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": phone,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": msg["body"]
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": "confirm_registration",
                            "title": msg["confirm"]
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "change_batch",
                            "title": msg["change"]
                        }
                    }
                ]
            }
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






def send_webinar_confirmation(
    name, phone, zoom_url, language, batch, passcode
):
    phone = format_whatsapp_number(phone)

    message = CHATBOT_MESSAGES[language]["paid"].format(
        name=name,
        batch=batch,
        zoom_url=zoom_url,
        passcode=passcode
    )

    return send_text_message(phone, message)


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
            "Welcome to Deva Wellness!\n\n"
            "Please select your preferred language:\n"
            "1. English\n"
            "2. Hindi\n"
            "3. Marathi\n\n"
            "Reply with 1, 2, or 3."
        ),
        "transformation": (
    "🌿 Real Transformations. Real Efforts!\n\n"
    "Every fitness journey begins with one decision: "
    "to take care of yourself.\n\n"
    "Here are two inspiring journeys from our participants. "
    "With consistency and dedication, progress is possible. 💚\n\n"
    "Ready to begin your own fitness journey?\n\n"
    "Join DEVA Wellness for just ₹999.\n\n"
    "Individual results may vary."
),
        "ask_name": "Great! Please enter your full name.",
        "ask_email": "Thanks! Please enter your email address.",
        "invalid_email": "Please enter a valid email address.",

        "ask_batch": (
            "Please select your preferred workout batch:\n\n"
            "1. Morning: 5:00 AM – 6:00 AM\n"
            "2. Morning: 6:00 AM – 7:00 AM\n"
            "3. Morning: 7:30 AM – 8:30 AM\n"
            "4. Evening: 5:00 PM – 6:00 PM\n\n"
            "Reply with 1, 2, 3, or 4."
        ),

        "confirm": (
            "Please confirm your registration:\n\n"
            "Name: {name}\n"
            "Email: {email}\n"
            "Selected Batch: {batch}\n"
            "Registration Fee: ₹999\n\n"
            "Reply YES to confirm or NO to cancel."
        ),

        "payment": (
            "Thank you, {name}!\n\n"
            "Your Deva Wellness registration is saved.\n"
            "Selected Batch: {batch}\n"
            "Registration Fee: ₹999\n\n"
            "Complete your payment using this link:\n"
            "{payment_url}"
        ),

        "paid": (
            "Congratulations, {name}! Your payment was successful.\n\n"
            "Your Deva Wellness registration is confirmed.\n"
            "Your selected batch: {batch}\n\n"
            "Join your workout using this Zoom link:\n"
            "{zoom_url}\n\n"
            "Meeting ID: 9422027515\n"
            "Passcode: {passcode}\n\n"
            "Please join 10 minutes before your batch."
        ),

        "cancel": "Registration cancelled. Send HI whenever you want to start again."
    },

    "Hindi": {
        "welcome": (
            "देवा वेलनेस में आपका स्वागत है!\n\n"
            "कृपया अपनी पसंदीदा भाषा चुनें:\n"
            "1. English\n"
            "2. हिंदी\n"
            "3. मराठी\n\n"
            "1, 2 या 3 भेजें।"
        ),
            "transformation": (
    "🌿 असली बदलाव, सच्ची मेहनत!\n\n"
    "हर फिटनेस सफर की शुरुआत खुद का ख्याल रखने के एक फैसले से होती है।\n\n"
    "ये हमारे प्रतिभागियों की दो प्रेरणादायक यात्राएँ हैं। "
    "नियमित मेहनत और समर्पण से प्रगति संभव है। 💚\n\n"
    "क्या आप भी अपना फिटनेस सफर शुरू करना चाहते हैं?\n\n"
    "DEVA Wellness से जुड़ें, सिर्फ ₹999 में।\n\n"
    "परिणाम हर व्यक्ति के लिए अलग हो सकते हैं।"
),
        "ask_name": "कृपया अपना पूरा नाम लिखें।",
        "ask_email": "धन्यवाद! कृपया अपना ईमेल पता लिखें।",
        "invalid_email": "कृपया सही ईमेल पता दर्ज करें।",

        "ask_batch": (
            "कृपया अपना पसंदीदा वर्कआउट बैच चुनें:\n\n"
            "1. सुबह: 5:00 – 6:00 बजे\n"
            "2. सुबह: 6:00 – 7:00 बजे\n"
            "3. सुबह: 7:30 – 8:30 बजे\n"
            "4. शाम: 5:00 – 6:00 बजे\n\n"
            "1, 2, 3 या 4 भेजें।"
        ),

        "confirm": (
            "कृपया अपनी रजिस्ट्रेशन जानकारी की पुष्टि करें:\n\n"
            "नाम: {name}\n"
            "ईमेल: {email}\n"
            "चुना हुआ बैच: {batch}\n"
            "रजिस्ट्रेशन शुल्क: ₹999\n\n"
            "पुष्टि के लिए YES और रद्द करने के लिए NO भेजें।"
        ),

        "payment": (
            "धन्यवाद, {name}!\n\n"
            "देवा वेलनेस के लिए आपका रजिस्ट्रेशन सेव हो गया है।\n"
            "चुना हुआ बैच: {batch}\n"
            "रजिस्ट्रेशन शुल्क: ₹999\n\n"
            "इस लिंक से भुगतान पूरा करें:\n"
            "{payment_url}"
        ),

        "paid": (
            "बधाई हो, {name}! आपका भुगतान सफल हो गया है।\n\n"
            "देवा वेलनेस में आपका रजिस्ट्रेशन कन्फर्म हो गया है।\n"
            "आपका चुना हुआ बैच: {batch}\n\n"
            "वर्कआउट में शामिल होने के लिए Zoom लिंक:\n"
            "{zoom_url}\n\n"
            "Meeting ID: 9422027515\n"
            "Passcode: {passcode}\n\n"
            "कृपया अपने बैच के समय से 10 मिनट पहले जुड़ें।"
        ),

        "cancel": "आपका रजिस्ट्रेशन रद्द कर दिया गया है। दोबारा शुरू करने के लिए HI भेजें।"
    },

    "Marathi": {
        "welcome": (
            "देवा वेलनेस मध्ये आपले स्वागत आहे!\n\n"
            "कृपया तुमची आवडती भाषा निवडा:\n"
            "1. English\n"
            "2. हिंदी\n"
            "3. मराठी\n\n"
            "1, 2 किंवा 3 पाठवा."
        ),
            "transformation": (
    "🌿 खरे बदल, खरी मेहनत!\n\n"
    "प्रत्येक फिटनेस प्रवासाची सुरुवात स्वतःची काळजी घेण्याच्या एका निर्णयाने होते.\n\n"
    "या आमच्या सहभागींच्या दोन प्रेरणादायी प्रवासकथा आहेत. "
    "नियमित प्रयत्न आणि समर्पणाने प्रगती शक्य आहे. 💚\n\n"
    "तुम्हालाही तुमचा फिटनेस प्रवास सुरू करायचा आहे का?\n\n"
    "फक्त ₹999 मध्ये DEVA Wellness सोबत सहभागी व्हा.\n\n"
    "प्रत्येक व्यक्तीचे परिणाम वेगवेगळे असू शकतात."
),
        "ask_name": "कृपया तुमचे पूर्ण नाव लिहा.",
        "ask_email": "धन्यवाद! कृपया तुमचा ईमेल पत्ता लिहा.",
        "invalid_email": "कृपया योग्य ईमेल पत्ता टाका.",

        "ask_batch": (
            "कृपया तुमची आवडती वर्कआउट बॅच निवडा:\n\n"
            "1. सकाळी: 5:00 ते 6:00\n"
            "2. सकाळी: 6:00 ते 7:00\n"
            "3. सकाळी: 7:30 ते 8:30\n"
            "4. संध्याकाळी: 5:00 ते 6:00\n\n"
            "1, 2, 3 किंवा 4 पाठवा."
        ),

        "confirm": (
            "कृपया तुमच्या नोंदणीची पुष्टी करा:\n\n"
            "नाव: {name}\n"
            "ईमेल: {email}\n"
            "निवडलेली बॅच: {batch}\n"
            "नोंदणी शुल्क: ₹999\n\n"
            "पुष्टीसाठी YES आणि रद्द करण्यासाठी NO पाठवा."
        ),

        "payment": (
            "धन्यवाद, {name}!\n\n"
            "देवा वेलनेससाठी तुमची नोंदणी सेव्ह झाली आहे.\n"
            "निवडलेली बॅच: {batch}\n"
            "नोंदणी शुल्क: ₹999\n\n"
            "या लिंकद्वारे पेमेंट पूर्ण करा:\n"
            "{payment_url}"
        ),

        "paid": (
            "अभिनंदन, {name}! तुमचे पेमेंट यशस्वी झाले आहे.\n\n"
            "देवा वेलनेससाठी तुमची नोंदणी निश्चित झाली आहे.\n"
            "तुमची निवडलेली बॅच: {batch}\n\n"
            "वर्कआउटमध्ये सहभागी होण्यासाठी Zoom लिंक:\n"
            "{zoom_url}\n\n"
            "Meeting ID: 9422027515\n"
            "Passcode: {passcode}\n\n"
            "कृपया बॅच सुरू होण्याच्या 10 मिनिटे आधी जॉईन करा."
        ),

        "cancel": "तुमची नोंदणी रद्द केली आहे. पुन्हा सुरू करण्यासाठी HI पाठवा."
    }
}


