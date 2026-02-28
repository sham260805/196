import os
from twilio.rest import Client
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get Twilio credentials from environment variables
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')

# Initialize the Twilio client
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
else:
    client = None
    print("Warning: Twilio credentials not found. SMS functionality will be disabled.")

def send_confirmation_sms(patient_name, phone, issue, doctor, slot, date=None):
    """Sends a booking confirmation SMS to the patient via Twilio."""
    if not client:
        print("SMS not sent: Twilio client is not initialized.")
        return False

    # Format phone number - add country code if not present
    if not phone.startswith('+'):
        phone = '+91' + phone  # Default to India, change as needed

    date_info = f"Date: {date}\n" if date else ""
    message_body = f"""Hello {patient_name},

Your appointment has been successfully booked at RMK Medical College.

Details:
- Patient: {patient_name}
- Phone: {phone}
- Issue: {issue}
- Doctor: {doctor}
{date_info}- Time: {slot}

Location: RMK Medical College, Kattankulathur, Chengalpattu

Thank you for choosing our clinic!"""

    try:
        message = client.messages.create(
            body=message_body,
            from_=TWILIO_PHONE_NUMBER,
            to=phone
        )
        print(f"✅ SMS sent to {phone}. SID: {message.sid}")
        return True
    except Exception as e:
        print(f"❌ Error sending SMS to {phone}: {e}")
        return False
