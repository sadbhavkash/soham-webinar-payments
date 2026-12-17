
import os
import razorpay
from dotenv import load_dotenv

load_dotenv()

RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
print("Razorpay Key ID loaded:", bool(RAZORPAY_KEY_ID))
print("Razorpay Key ID prefix:", RAZORPAY_KEY_ID[:9] if RAZORPAY_KEY_ID else "MISSING")
print("Razorpay Secret loaded:", bool(RAZORPAY_KEY_SECRET))
print("Razorpay Secret length:", len(RAZORPAY_KEY_SECRET) if RAZORPAY_KEY_SECRET else 0)

if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
    raise ValueError("Razorpay API credentials are missing!")

razorpay_client = razorpay.Client(
    auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)
)


def create_payment_link(participant, registration_id):

    payment_data = {
        "amount": 149900,  # ₹1 = 100 paise
        "currency": "INR",
        "accept_partial": False,
        "description": "Soham Industries Webinar Registration",
        "reference_id": registration_id,
        "customer": {
         "name": participant["name"],
        "email": participant["email"],
        "contact": participant["phone"].replace("+91", "").replace(" ", "")
        },
        "notify": {
        "email": False,
        "sms": False
        },
        "notes": {
            "registration_id": registration_id
        }
    }

    payment_link = razorpay_client.payment_link.create(payment_data)

    return payment_link
