# AI Voice Receptionist Backend

This project is a Python-based backend for an AI Voice Receptionist for a medical clinic. It uses Flask to provide API endpoints for booking appointments via voice, Gemini AI for natural language processing, Twilio for sending SMS confirmations, and SQLite for data storage.

## Features

- **Voice-to-Text Appointment Booking**: An endpoint to process transcribed voice input to book appointments.
- **AI-Powered Data Extraction**: Uses Google's Gemini AI to extract structured data (name, phone, issue, etc.) from unstructured text.
- **Database Storage**: Stores appointment and doctor information in a local SQLite database.
- **Slot Availability**: Ensures that a time slot cannot be double-booked.
- **SMS Confirmation**: Automatically sends an SMS confirmation to the patient via Twilio upon successful booking.
- **Doctor Portal**: A simple login system for doctors to view all scheduled appointments.

## Project Structure

```
.env
README.md
app.py
clinic.db
database.py
gemini_utils.py
requirements.txt
twilio_utils.py
```

## Setup and Installation

### 1. Prerequisites

- Python 3.7+
- `pip` for package management

### 2. Clone the Repository

If this were a Git repository, you would clone it. For now, ensure you have all the project files in a single directory.

### 3. Create a Virtual Environment

It is highly recommended to use a virtual environment to manage project dependencies.

```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows
.\venv\Scripts\activate
# On macOS/Linux
source venv/bin/activate
```

### 4. Install Dependencies

Install all the required Python packages using `requirements.txt`.

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the root of the project directory and add your credentials for Twilio and Gemini. This file keeps your sensitive information secure and out of the source code.

```
# .env file

# Gemini API Key
GEMINI_API_KEY="YOUR_GEMINI_API_KEY"

# Twilio Credentials
TWILIO_ACCOUNT_SID="YOUR_TWILIO_ACCOUNT_SID"
TWILIO_AUTH_TOKEN="YOUR_TWILIO_AUTH_TOKEN"
TWILIO_PHONE_NUMBER="YOUR_TWILIO_PHONE_NUMBER"
```

Replace the placeholder values with your actual credentials.

## How to Run the Application

1.  **Initialize the Database**: The database will be automatically created and initialized the first time you run the application. You can also run the `database.py` script directly to set it up.

    ```bash
    python database.py
    ```

2.  **Start the Flask Server**:

    ```bash
    python app.py
    ```

    The server will start on `http://127.0.0.1:5000` by default.

## API Endpoints

### `/book_appointment`

- **Method**: `POST`
- **Description**: Processes transcribed text to book an appointment.
- **Body** (JSON):
  ```json
  {
      "text_input": "Hi, my name is Jane Doe, my number is 555-123-4567. I have a sore throat and would like to see Dr. Smith at 2 PM today."
  }
  ```
- **Responses**:
  - `201 Created`: Appointment booked successfully.
  - `400 Bad Request`: Missing or invalid input.
  - `409 Conflict`: The requested time slot is already booked.
  - `500 Internal Server Error`: AI processing or database error.

### `/doctor/login`

- **Method**: `POST`
- **Description**: Logs a doctor in.
- **Body** (JSON):
  ```json
  {
      "name": "Dr. Smith",
      "password": "smith123"
  }
  ```
- **Responses**:
  - `200 OK`: Login successful.
  - `401 Unauthorized`: Invalid credentials.

### `/doctor/appointments`

- **Method**: `GET`
- **Description**: Retrieves all appointments. Requires the doctor to be logged in.
- **Responses**:
  - `200 OK`: Returns a list of all appointments.
  - `403 Forbidden`: Unauthorized access.
