import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL")
DATABASE_NAME = os.getenv("DATABASE_NAME")

client = MongoClient(
    MONGODB_URL,
    serverSelectionTimeoutMS=5000
)

db = client[DATABASE_NAME]

participants_collection = db["participants"]
participants_collection.create_index(
    "registration_id",
    unique=True
)
payments_collection = db["payments"]
webhook_events_collection = db["webhook_events"]
webhook_events_collection.create_index("event_id", unique=True)
payment_attempts_collection = db["payment_attempts"]

# Remove the old unique index, if it exists
existing_indexes = payment_attempts_collection.index_information()

if "payment_id_1" in existing_indexes:
    payment_attempts_collection.drop_index("payment_id_1")

# Each Razorpay payment attempt gets its own unique ID
payment_attempts_collection.create_index(
    "razorpay_payment_id",
    unique=True
)

def check_database_connection():
    try:
        client.admin.command("ping")
        print("MongoDB connected successfully!")
    except Exception as e:
        print("Connection failed:", e)


# WhatsApp chatbot conversation sessions
chat_sessions_collection = db["chat_sessions"]

chat_sessions_collection.create_index(
    "phone",
    unique=True
)