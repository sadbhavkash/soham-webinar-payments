from pydantic import BaseModel, EmailStr

class ParticipantRegistration(BaseModel):
    name: str
    email: EmailStr
    phone: str
    company: str | None = None