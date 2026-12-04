import os
from dotenv import load_dotenv

load_dotenv()

ZOOM_JOIN_URL = os.getenv("ZOOM_JOIN_URL")
ZOOM_MEETING_ID = os.getenv("ZOOM_MEETING_ID")
ZOOM_PASSCODE = os.getenv("ZOOM_PASSCODE")  