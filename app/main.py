from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from datetime import datetime, timezone
from uuid import uuid4
import os
import re
import json
from pymongo.errors import DuplicateKeyError
from pymongo import ReturnDocument
from fastapi.responses import PlainTextResponse
from app.whatsapp import (
    send_webinar_confirmation,
    send_payment_request,
    send_text_message,
    send_image_message,
    send_language_buttons,
    send_batch_list,
    send_confirmation_buttons,
    WHATSAPP_SEND_ENABLED,
    WEBINAR_DATE,
    WEBINAR_TIME,
    CHATBOT_MESSAGES
)
from app.config import ZOOM_JOIN_URL, ZOOM_PASSCODE

from fastapi import Request
from dotenv import load_dotenv
from fastapi import HTTPException
from app.payment import create_payment_link
from app.schemas import ParticipantRegistration

from app.database import (
    client,
    db,
    participants_collection,
    payments_collection,
    webhook_events_collection,
    payment_attempts_collection,
    chat_sessions_collection
)

load_dotenv()

RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET")


app = FastAPI(
    title="Soham Webinar Payment Tracker",
    description="Backend for webinar registrations and payment tracking",
    version="1.0.0"
)
app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)


@app.post("/webhooks/razorpay")
async def razorpay_webhook(request: Request):

    if not RAZORPAY_WEBHOOK_SECRET:
        raise HTTPException(status_code=500, detail="Webhook secret missing")

    webhook_body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature")

    if not signature:
        raise HTTPException(status_code=400, detail="Missing signature")

    # 1. Verify Razorpay signature
    try:
        from app.payment import razorpay_client

        razorpay_client.utility.verify_webhook_signature(
            webhook_body.decode("utf-8"),
            signature,
            RAZORPAY_WEBHOOK_SECRET
        )

        event_data = json.loads(webhook_body)

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook signature or payload"
        )

    event = event_data.get("event")
    event_id = request.headers.get("x-razorpay-event-id")

    if not event_id:
        raise HTTPException(status_code=400, detail="Missing webhook event ID")

    # 2. Register event or allow retry after failure
    try:
        webhook_events_collection.insert_one({
            "event_id": event_id,
            "event": event,
            "status": "processing",
            "received_at": datetime.now(timezone.utc)
        })

        print("WEBHOOK EVENT SAVED:", event_id)

    except DuplicateKeyError:
        existing_event = webhook_events_collection.find_one({
            "event_id": event_id
        })

        if existing_event and existing_event.get("status") == "processed":
            return {
                "status": "success",
                "message": "Duplicate webhook ignored"
            }

        retry_result = webhook_events_collection.update_one(
            {
                "event_id": event_id,
                "status": "failed"
            },
            {
                "$set": {
                    "status": "processing",
                    "last_retry_at": datetime.now(timezone.utc)
                }
            }
        )

        if retry_result.modified_count != 1:
            raise HTTPException(
                status_code=500,
                detail="Webhook event is already being processed"
            )

    try:
        # 3. Successful payment
        if event == "payment_link.paid":

            payment_link = event_data["payload"]["payment_link"]["entity"]

            link_id = payment_link["id"]
            reference_id = payment_link["reference_id"]

            if payment_link.get("status") != "paid":
                raise HTTPException(400, "Payment link is not paid")

            payment_record = payments_collection.find_one({
                "razorpay_payment_link_id": link_id,
                "registration_id": reference_id
            })

            if not payment_record:
                raise HTTPException(404, "Matching payment record not found")

            if payment_link.get("amount_paid") != payment_record["amount"]:
                raise HTTPException(400, "Payment amount mismatch")

            if payment_link.get("currency") != payment_record["currency"]:
                raise HTTPException(400, "Payment currency mismatch")

            participant = participants_collection.find_one({
                "registration_id": reference_id
            })

            if not participant:
                raise HTTPException(404, "Participant not found")

            paid_at = datetime.now(timezone.utc)

            payments_collection.update_one(
                {
                    "razorpay_payment_link_id": link_id,
                    "registration_id": reference_id
                },
                {
                    "$set": {
                        "status": "paid",
                        "paid_at": paid_at
                    }
                }
            )

            participants_collection.update_one(
                {"registration_id": reference_id},
                {
                    "$set": {
                        "payment_status": "paid",
                        "paid_at": paid_at
                    }
                }
            )

            # Send WhatsApp confirmation after verified payment
            if WHATSAPP_SEND_ENABLED:

                current_participant = participants_collection.find_one_and_update(
                    {
                        "registration_id": reference_id,
                        "whatsapp_confirmation_status": {
                            "$in": ["pending", "failed"]
                        }
                    },
                    {
                        "$set": {
                            "whatsapp_confirmation_status": "sending"
                        }
                    },
                    return_document=ReturnDocument.AFTER
                )

                if current_participant:
                    try:
                        if not ZOOM_JOIN_URL or not ZOOM_PASSCODE:
                            raise ValueError("Zoom URL or passcode is missing")

                        whatsapp_result = send_webinar_confirmation(
                            name=current_participant["name"],
                            phone=current_participant["phone"],
                            zoom_url=ZOOM_JOIN_URL,
                            language=current_participant.get("language", "English"),
                            batch=current_participant["batch"],
                            passcode=ZOOM_PASSCODE
                        )

                        message_id = (
                            whatsapp_result.get("messages", [{}])[0].get("id")
                        )

                        participants_collection.update_one(
                            {"registration_id": reference_id},
                            {
                                "$set": {
                                    "whatsapp_confirmation_status": "sent",
                                    "whatsapp_message_id": message_id,
                                    "whatsapp_sent_at": datetime.now(timezone.utc)
                                }
                            }
                        )

                    except Exception as e:
                        print("WHATSAPP CONFIRMATION ERROR:", repr(e))

                        participants_collection.update_one(
                            {"registration_id": reference_id},
                            {
                                "$set": {
                                    "whatsapp_confirmation_status": "failed"
                                }
                            }
                        )
                        raise

        # 4. Expired or cancelled payment link
        elif event in ["payment_link.expired", "payment_link.cancelled"]:

            payment_link = event_data["payload"]["payment_link"]["entity"]

            link_id = payment_link["id"]
            reference_id = payment_link["reference_id"]

            new_status = (
                "expired"
                if event == "payment_link.expired"
                else "cancelled"
            )

            # Never overwrite a successful payment
            payments_collection.update_one(
                {
                    "razorpay_payment_link_id": link_id,
                    "registration_id": reference_id,
                    "status": {"$ne": "paid"}
                },
                {
                    "$set": {
                        "status": new_status,
                        "updated_at": datetime.now(timezone.utc)
                    }
                }
            )

            participants_collection.update_one(
                {
                    "registration_id": reference_id,
                    "payment_status": {"$ne": "paid"}
                },
                {
                    "$set": {
                        "payment_status": new_status,
                        "updated_at": datetime.now(timezone.utc)
                    }
                }
            )

        # 5. Individual failed payment attempt
        elif event == "payment.failed":

            payment = event_data["payload"]["payment"]["entity"]

            payment_id = payment["id"]

            payment_attempts_collection.update_one(
                {"razorpay_payment_id": payment_id},
                {
                    "$setOnInsert": {
                        "razorpay_payment_id": payment_id,
                        "amount": payment.get("amount"),
                        "currency": payment.get("currency"),
                        "status": "failed",
                        "error_code": payment.get("error_code"),
                        "error_description": payment.get("error_description"),
                        "created_at": datetime.now(timezone.utc)
                    }
                },
                upsert=True
            )

        else:
            print("UNHANDLED WEBHOOK EVENT:", event)

        # 6. Mark event as processed
        webhook_events_collection.update_one(
            {"event_id": event_id},
            {
                "$set": {
                    "status": "processed",
                    "processed_at": datetime.now(timezone.utc)
                }
            }
        )

        return {
            "status": "success",
            "event": event,
            "message": "Webhook processed"
        }

    except HTTPException:
        webhook_events_collection.update_one(
            {"event_id": event_id},
            {"$set": {"status": "failed"}}
        )
        raise

    except Exception as e:
        print("WEBHOOK PROCESSING ERROR:", repr(e))

        webhook_events_collection.update_one(
            {"event_id": event_id},
            {
                "$set": {
                    "status": "failed",
                    "error": str(e)
                }
            }
        )

        raise HTTPException(
            status_code=500,
            detail="Webhook processing failed"
        )


@app.get("/")
def home():
    return {
        "message": "Soham Webinar Payment Tracker API is running!",
        "status": "success"
    }


@app.get("/health/database")
def database_health():
    try:
        client.admin.command("ping")
        return {
            "database": "MongoDB Atlas",
            "status": "connected",
            "database_name": db.name
        }
    except Exception as e:
        return {
            "database": "MongoDB Atlas",
            "status": "disconnected",
            "error": str(e)
        }


@app.post("/participants/register")
def register_participant(participant: ParticipantRegistration):
    registration_id = str(uuid4())

    participant_data = participant.model_dump()
    participant_data["registration_id"] = registration_id
    participant_data["payment_status"] = "pending"
    participant_data["created_at"] = datetime.now(timezone.utc)

    # WhatsApp confirmation tracking
    participant_data["whatsapp_confirmation_status"] = "pending"
    participant_data["whatsapp_message_id"] = None
    participant_data["whatsapp_sent_at"] = None

    # WhatsApp payment request tracking
    participant_data["whatsapp_payment_status"] = "pending"
    participant_data["whatsapp_payment_message_id"] = None
    participant_data["whatsapp_payment_sent_at"] = None

    # Save participant in MongoDB
    participants_collection.insert_one(participant_data)

    try:
        # Generate Razorpay payment link
        payment_link = create_payment_link(
            participant_data,
            registration_id
        )

        # Save payment information in MongoDB
        payments_collection.insert_one({
            "registration_id": registration_id,
            "razorpay_payment_link_id": payment_link["id"],
            "payment_url": payment_link["short_url"],
            "amount": 99900,
            "currency": "INR",
            "status": "created",
            "created_at": datetime.now(timezone.utc)
        })

        # Send payment link through WhatsApp only when enabled
        if WHATSAPP_SEND_ENABLED:
            try:
                whatsapp_result = send_payment_request(
                    name=participant_data["name"],
                    phone=participant_data["phone"],
                    payment_url=payment_link["short_url"]
                )

                message_id = (
                    whatsapp_result.get("messages", [{}])[0].get("id")
                )

                participants_collection.update_one(
                    {"registration_id": registration_id},
                    {
                        "$set": {
                            "whatsapp_payment_status": "sent",
                            "whatsapp_payment_message_id": message_id,
                            "whatsapp_payment_sent_at": datetime.now(timezone.utc)
                        }
                    }
                )

            except Exception as e:
                print("WHATSAPP PAYMENT MESSAGE ERROR:", repr(e))

                participants_collection.update_one(
                    {"registration_id": registration_id},
                    {
                        "$set": {
                            "whatsapp_payment_status": "failed"
                        }
                    }
                )

        return {
            "message": "Registration successful! Payment link generated.",
            "registration_id": registration_id,
            "payment_status": "pending",
            "payment_url": payment_link["short_url"]
        }

    except Exception as e:
        print("RAZORPAY ERROR:", repr(e))

        raise HTTPException(
            status_code=502,
            detail="Registration saved, but payment link generation failed."
        )


@app.get("/webhooks/whatsapp")
async def verify_whatsapp_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN")

    if mode == "subscribe" and token == verify_token:
        return PlainTextResponse(challenge)

    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhooks/whatsapp")
async def receive_whatsapp_message(request: Request):
    try:
        data = await request.json()

        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})

                for message in value.get("messages", []):

                    message_type = message.get("type")

                    phone = message["from"]
                    message_id = message.get("id")

                    if message_type == "text":
                        message_text = message["text"]["body"].strip()

                    elif message_type == "interactive":
                        interactive = message.get("interactive", {})

                        if interactive.get("type") == "button_reply":
                            message_text = interactive["button_reply"]["id"]

                        elif interactive.get("type") == "list_reply":
                            message_text = interactive["list_reply"]["id"]

                        else:
                            continue

                    else:
                        continue

                    # Create session for a new user
                    chat_sessions_collection.update_one(
                        {"phone": phone},
                        {
                            "$setOnInsert": {
                                "phone": phone,
                                "stage": "awaiting_language"
                            }
                        },
                        upsert=True
                    )



                    session = chat_sessions_collection.find_one(
                        {"phone": phone}
                    )

                    # Restart chatbot when user sends a greeting
                    if message_text.lower() in ["hi", "hello", "hey"]:
                        chat_sessions_collection.update_one(
                            {"phone": phone},
                            {
                                "$set": {
                                    "stage": "awaiting_language"
                                },
                                "$unset": {
                                    "language": "",
                                    "name": "",
                                    "email": "",
                                    "batch": "",
                                    "registration_id": "",
                                    "payment_url": ""
                                }
                            }
                        )

                        session = chat_sessions_collection.find_one(
                            {"phone": phone}
                        )


                    # Ignore duplicate webhook deliveries
                    if message_id and session.get("last_message_id") == message_id:
                        continue

                    if message_id:
                        chat_sessions_collection.update_one(
                            {"phone": phone},
                            {"$set": {"last_message_id": message_id}}
                        )

                    stage = session.get("stage")
                    language = session.get("language", "English")
                    reply = None

                    print(f"Message from {phone}: {message_text}")
                    print(f"Current stage: {stage}")

                    # 1. LANGUAGE SELECTION
                    if stage == "awaiting_language":

                        language_options = {
                            "lang_english": "English",
                            "lang_hindi": "Hindi",
                        "lang_marathi": "Marathi"
                        }

                        selected_language = language_options.get(
                            message_text.strip()
                        )

                        if selected_language:
                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                {
                                    "$set": {
                                        "language": selected_language,
                                        "stage": "awaiting_name"
                                    }
                                }
                            )

                            transformation_image_url = (
                                "https://soham-webinar-payments.onrender.com/"
                                "static/deva_transformations.png"
                            )

                            send_image_message(
                                phone,
                                transformation_image_url
                            )

                            transformation_message = CHATBOT_MESSAGES[
                                selected_language
                            ]["transformation"]

                            send_text_message(
                                phone,
                                transformation_message
                            )

                            reply = CHATBOT_MESSAGES[
                                selected_language
                            ]["ask_name"]

                        else:
                            reply = CHATBOT_MESSAGES["English"]["welcome"]

                    # 2. NAME COLLECTION
                    elif stage == "awaiting_name":

                        if len(message_text.strip()) < 2:
                            reply = CHATBOT_MESSAGES[language]["ask_name"]

                        else:
                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                {
                                    "$set": {
                                        "name": message_text.strip(),
                                        "stage": "awaiting_email"
                                    }
                                }
                            )

                            reply = CHATBOT_MESSAGES[language]["ask_email"]

                    # 3. EMAIL COLLECTION
                    elif stage == "awaiting_email":

                        email = message_text.strip()

                        if not re.fullmatch(
                            r"[^@\s]+@[^@\s]+\.[^@\s]+",
                            email
                        ):
                            reply = CHATBOT_MESSAGES[language]["invalid_email"]

                        else:
                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                {
                                    "$set": {
                                        "email": email,
                                        "stage": "awaiting_batch"
                                    }
                                }
                            )

                        result = send_batch_list(phone, language)
                        print("WhatsApp batch list:", result)

                        reply = None

                    # 4. WORKOUT BATCH SELECTION
                    elif stage == "awaiting_batch":

                        batches = {
                             "batch_1": "Morning 5:00 AM – 6:00 AM",
                             "batch_2": "Morning 6:00 AM – 7:00 AM",
                             "batch_3": "Morning 7:30 AM – 8:30 AM",
                             "batch_4": "Evening 5:00 PM – 6:00 PM"
                            }

                        selected_batch = batches.get(message_text.strip())

                        if selected_batch:

                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                {
                                    "$set": {
                                        "batch": selected_batch,
                                        "stage": "awaiting_confirmation"
                                    }
                                }
                            )

                            updated_session = chat_sessions_collection.find_one(
                                {"phone": phone}
                            )

                            summary = CHATBOT_MESSAGES[language]["confirm"].format(
                                name=updated_session["name"],
                                email=updated_session["email"],
                                batch=selected_batch
                            )

                            summary_result = send_text_message(phone, summary)
                            print("WhatsApp registration summary:", summary_result)

                            button_result = send_confirmation_buttons(phone, language)
                            print("WhatsApp confirmation buttons:", button_result)

                            reply = None

                        else:
                            result = send_batch_list(phone, language)
                            print("WhatsApp batch list:", result)

                            reply = None

                    # 5. REGISTRATION CONFIRMATION
                    elif stage == "awaiting_confirmation":

                        answer = message_text.strip().lower()
                        

                        yes_answers = [
                            "yes", "y", "हो", "हाँ", "हां", "होय",
                            "confirm_registration"
                        ]

                        no_answers = [
                            "no", "n", "नहीं", "नाही"
                        ]
                        if answer == "change_batch":

                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                    {
                                        "$set": {
                                            "stage": "awaiting_batch"
                                        },
                                        "$unset": {
                                            "batch": ""
                                        }
                                    }
                                )

                            result = send_batch_list(phone, language)
                            print("WhatsApp batch list:", result)

                            reply = None



                        elif answer in no_answers:

                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                {
                                    "$set": {
                                        "stage": "awaiting_language"
                                    },
                                    "$unset": {
                                        "language": "",
                                        "name": "",
                                        "email": "",
                                        "registration_id": "",
                                        "payment_url": ""
                                    }
                                }
                            )

                            reply = CHATBOT_MESSAGES[language]["cancel"]

                        elif answer in yes_answers:

                            # Prevent creating multiple registrations
                            registration_id = session.get("registration_id")

                            if not registration_id:
                                registration_id = str(uuid4())

                                chat_sessions_collection.update_one(
                                    {
                                        "phone": phone,
                                        "stage": "awaiting_confirmation"
                                    },
                                    {
                                        "$set": {
                                            "stage": "creating_payment",
                                            "registration_id": registration_id
                                        }
                                    }
                                )

                            # Use a valid Indian contact number for Razorpay
                            digits = "".join(
                                filter(str.isdigit, str(phone))
                            )

                            if len(digits) < 10:
                                raise ValueError("Invalid WhatsApp phone number")

                            participant_phone = "+91" + digits[-10:]

                            participant_data = {
                                "registration_id": registration_id,
                                "name": session["name"],
                                "email": session["email"],
                                "phone": participant_phone,
                                "language": language,
                                "batch": session["batch"],
                                "payment_status": "pending",
                                "created_at": datetime.now(timezone.utc),
                                "whatsapp_confirmation_status": "pending",
                                "whatsapp_message_id": None,
                                "whatsapp_sent_at": None,
                                "whatsapp_payment_status": "pending",
                                "whatsapp_payment_message_id": None,
                                "whatsapp_payment_sent_at": None
                            }

                            participants_collection.update_one(
                                {"registration_id": registration_id},
                                {"$setOnInsert": participant_data},
                                upsert=True
                            )

                            # Reuse an existing payment link if one was created
                            payment_record = payments_collection.find_one(
                                {"registration_id": registration_id}
                            )

                            if not payment_record:

                                payment_link = create_payment_link(
                                    participant_data,
                                    registration_id
                                )

                                payments_collection.insert_one({
                                    "registration_id": registration_id,
                                    "razorpay_payment_link_id": payment_link["id"],
                                    "payment_url": payment_link["short_url"],
                                    "amount": 99900,
                                    "currency": "INR",
                                    "status": "created",
                                    "created_at": datetime.now(timezone.utc)
                                })

                                payment_url = payment_link["short_url"]

                            else:
                                payment_url = payment_record["payment_url"]

                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                {
                                    "$set": {
                                        "stage": "awaiting_payment",
                                        "payment_url": payment_url
                                    }
                                }
                            )

                            reply = CHATBOT_MESSAGES[language]["payment"].format(
                                name=session["name"],
                                batch=session["batch"],
                                payment_url=payment_url
                            )

                        else:
                            reply = CHATBOT_MESSAGES[language]["confirm"].format(
                                name=session["name"],
                                email=session["email"],
                                batch=session["batch"]
                            )

                    # 6. PAYMENT PENDING
                    elif stage == "awaiting_payment":

                        if not session.get("batch"):
                            chat_sessions_collection.update_one(
                                {"phone": phone},
                                {
                                    "$set": {
                                        "stage": "awaiting_language"
                                    },
                                    "$unset": {
                                        "language": "",
                                        "name": "",
                                        "email": "",
                                        "batch": "",
                                        "registration_id": "",
                                        "payment_url": ""
                                    }
                                }
                            )

                            reply = CHATBOT_MESSAGES["English"]["welcome"]

                        else:
                            reply = CHATBOT_MESSAGES[language]["payment"].format(
                                name=session["name"],
                                batch=session["batch"],
                                payment_url=session["payment_url"]
                            )


                    # 7. PAYMENT LINK GENERATION IN PROGRESS
                    elif stage == "creating_payment":

                        reply = "Your registration is being processed. Please wait."

                    else:
                        chat_sessions_collection.update_one(
                            {"phone": phone},
                            {
                                "$set": {
                                    "stage": "awaiting_language"
                                }
                            }
                        )

                        reply = CHATBOT_MESSAGES["English"]["welcome"]

                    if stage == "awaiting_language" and message_text.strip().lower() in ["hi", "hello", "hey", "start"]:

                        image_result = send_image_message(
                            phone,
                            "https://soham-webinar-payments.onrender.com/static/deva_wellness_banner.png?v=2"
                        )
                        print("WhatsApp image reply:", image_result)

                        button_result = send_language_buttons(phone)
                        print("WhatsApp language buttons:", button_result)

                    elif reply:
                        result = send_text_message(phone, reply)
                        print("WhatsApp text reply:", result)


    except Exception as e:
        print("WhatsApp webhook error:", repr(e))

    return {"status": "received"}