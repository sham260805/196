import os
import json
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Get Gemini API key from environment variables
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# Configure the Gemini client
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash')
else:
    model = None
    print("Warning: Gemini API key not found. AI processing will be disabled.")

def extract_name_from_input(user_input):
    """Extracts the actual name from natural language input using Gemini."""
    if not model:
        # Fallback to basic extraction
        lowered = user_input.strip().lower()
        prefixes = ["i am ", "i'm ", "im ", "my name is ", "this is ", "it's ", "its "]
        for p in prefixes:
            if lowered.startswith(p):
                return user_input[len(p):].strip()
        return user_input.strip()

    prompt = f"""
    Extract ONLY the person's actual name from the following text. The user might say things like:
    - "I am Rahul"
    - "My name is Sarah Johnson"
    - "This is Dr. Kumar"
    - "It's Michael"
    - Or just "Rahul"
    
    Return ONLY the extracted name, nothing else. No explanations, no extra text.
    
    User input: "{user_input}"
    
    Extracted name:
    """

    try:
        response = model.generate_content(prompt)
        extracted_name = response.text.strip()
        return extracted_name if extracted_name else user_input.strip()
    except Exception as e:
        print(f"Error extracting name with Gemini: {e}")
        # Fallback to basic extraction
        lowered = user_input.strip().lower()
        prefixes = ["i am ", "i'm ", "im ", "my name is ", "this is ", "it's ", "its "]
        for p in prefixes:
            if lowered.startswith(p):
                return user_input[len(p):].strip()
        return user_input.strip()

def extract_phone_from_input(user_input):
    """Extracts and validates phone number from natural language input using Gemini."""
    if not model:
        # Fallback to basic extraction
        digits = ''.join(ch for ch in user_input if ch.isdigit())
        return digits if len(digits) == 10 else None

    prompt = f"""
    Extract ONLY the phone number from the following text. The user might say:
    - "My number is 9876543210"
    - "Call me at nine eight seven six five four three two one zero"
    - "It's 98765 43210"
    - Or just "9876543210"
    
    Return ONLY the 10-digit phone number with no spaces or special characters. If the number is not exactly 10 digits, return "INVALID".
    
    User input: "{user_input}"
    
    Phone number:
    """

    try:
        response = model.generate_content(prompt)
        phone = response.text.strip().replace(' ', '').replace('-', '')
        digits = ''.join(ch for ch in phone if ch.isdigit())
        return digits if len(digits) == 10 else None
    except Exception as e:
        print(f"Error extracting phone with Gemini: {e}")
        # Fallback to basic extraction
        digits = ''.join(ch for ch in user_input if ch.isdigit())
        return digits if len(digits) == 10 else None

def get_specialty_from_issue(medical_issue):
    """Infers the doctor specialty from the medical issue using Gemini."""
    if not model:
        return None

    specialties = [
        'Cardiologist', 'General Physician', 'Physiotherapist', 'Neurologist',
        'Dermatologist', 'Orthopedic Surgeon', 'Pediatrician', 'Oncologist'
    ]

    prompt = f"""
    Given the medical issue described by a patient, identify the most relevant medical specialty from the following list:
    {', '.join(specialties)}

    Medical Issue: "{medical_issue}"
    Specialty:
    """

    try:
        response = model.generate_content(prompt)
        # Extract the specialty, ensuring it's one of the provided list
        specialty = response.text.strip()
        if specialty in specialties:
            return specialty
        return None # Return None if the model's response is not a valid specialty
    except Exception as e:
        print(f"Error inferring specialty with Gemini: {e}")
        return None

def process_voice_input(text_input):
    """Processes transcribed voice input using Gemini to extract structured data."""
    if not model:
        print("Cannot process input: Gemini client is not initialized.")
        return None

    # The prompt instructs Gemini on how to process the text and what format to return
    prompt = f"""
    You are a logical and context-aware AI assistant for RMK Medical College, which is located in Kattankulathur, Chengalpattu. Your task is to intelligently extract appointment details from the user's text.
    The user may provide their name, phone number, medical issue, and desired time slot all at once.

    Extract the following fields:
    - "name": The patient's full name.
    - "phone_number": The patient's phone number.
    - "medical_issue": The patient's stated medical problem.
    - "slot": The requested appointment time (e.g., "9:30 AM", "tomorrow at 4 PM").

    Return the information in a clean JSON format. If a field is missing, set its value to null.

    Text to process: "{text_input}"

    JSON output:
    """

    try:
        response = model.generate_content(prompt)
        # Clean up the response to ensure it's valid JSON
        json_response_text = response.text.strip().replace('`', '').replace('json', '').strip()
        
        # Parse the JSON string into a Python dictionary
        extracted_data = json.loads(json_response_text)
        return extracted_data
    except Exception as e:
        print(f"Error processing input with Gemini: {e}")
        return None

# Example usage:
if __name__ == '__main__':
    sample_input = "Hi, I'd like to book an appointment. My name is John Doe, phone is 123-456-7890. I have a severe headache. I want to see Dr. Smith at 10 AM tomorrow."
    processed_data = process_voice_input(sample_input)
    
    if processed_data:
        print("Extracted Data:")
        print(json.dumps(processed_data, indent=2))
