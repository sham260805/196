import os
from flask import Flask, request, jsonify, session, render_template, redirect, url_for, flash
from functools import wraps
from datetime import datetime, timedelta
import database as db
import gemini_utils
import twilio_utils

app = Flask(__name__)
app.secret_key = os.urandom(24)

# --- Decorators for authentication ---

def login_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_role' not in session or session['user_role'] != role:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# --- Page Rendering Routes ---

@app.route('/')
def home():
    return render_template('website.html')

@app.route('/voice-receptionist')
def voice_receptionist_page():
    return render_template('voice_bot.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        name = request.form.get('username')
        password = request.form.get('password')
        user = db.get_user_by_name(name)

        if user and user['password'] == password:
            session['logged_in'] = True
            session['user_name'] = user['name']
            session['user_role'] = user['role']
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('doctor_dashboard'))
        else:
            flash('Invalid credentials.', 'danger')
            return redirect(url_for('login'))

    return render_template('doctor_login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))

# --- Admin Routes ---

@app.route('/admin/dashboard')
@login_required('admin')
def admin_dashboard():
    appointments = db.get_all_appointments()
    doctors = db.get_all_doctors()
    return render_template('admin_dashboard.html', appointments=appointments, doctors=doctors)

@app.route('/admin/add_doctor', methods=['POST'])
@login_required('admin')
def add_doctor_route():
    name = request.form.get('name')
    password = request.form.get('password')
    specialty = request.form.get('specialty')
    try:
        db.add_doctor(name, password, specialty)
        flash(f'Doctor {name} added successfully.', 'success')
    except ValueError as e:
        flash(str(e), 'danger')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/edit_doctor/<int:doctor_id>', methods=['GET', 'POST'])
@login_required('admin')
def edit_doctor(doctor_id):
    doctor = db.get_doctor_by_id(doctor_id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        name = request.form.get('name')
        password = request.form.get('password')
        specialty = request.form.get('specialty')
        db.update_doctor(doctor_id, name, password, specialty)
        flash(f'Doctor {name} updated successfully.', 'success')
        return redirect(url_for('admin_dashboard'))

    return render_template('edit_doctor.html', doctor=doctor)

@app.route('/admin/remove_doctor/<int:doctor_id>', methods=['POST'])
@login_required('admin')
def remove_doctor_route(doctor_id):
    db.remove_doctor(doctor_id)
    flash('Doctor removed successfully.', 'success')
    return redirect(url_for('admin_dashboard'))

# --- Doctor Routes ---

@app.route('/doctor/dashboard')
@login_required('doctor')
def doctor_dashboard():
    doctor_name = session['user_name']
    doctor = db.get_user_by_name(doctor_name)
    appointments = db.get_appointments_for_doctor(doctor_name)
    return render_template('doctor_dashboard.html', appointments=appointments, doctor_name=doctor_name, doctor_specialty=doctor['specialty'])

# --- API Endpoints (No changes needed below) ---

@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify({'error': 'No message provided.'}), 400
    response_text = gemini_utils.process_voice_input(data['message'])
    ai_response = f"Processed: {data['message']}. How can I help with booking?"
    if isinstance(response_text, dict):
        name = response_text.get('name', 'there')
        issue = response_text.get('medical_issue', 'your issue')
        ai_response = f"Hi {name}, I see you're looking for help with {issue}. What day and time are you looking for?"
    return jsonify({'response': ai_response})

@app.route('/api/voice/start', methods=['POST'])
def start_voice_session():
    session['voice_conversation'] = {'step': 0, 'data': {}}
    return jsonify({'response': "Hello! I’m your AI assistant. To start, please tell me your full name."})

@app.route('/api/voice/process', methods=['POST'])
def process_voice_step():
    if 'voice_conversation' not in session:
        return jsonify({'error': 'No active voice session.'}), 400

    conversation = session['voice_conversation']
    step = conversation['step']
    user_input = request.json.get('message')

    prompts = [
        ("name", "Nice to meet you, {name}! Now, could you please describe your medical issue?"),
        ("medical_issue", ""),
        ("doctor", "Great choice! Could you please provide your phone number?"),
        ("phone_number", "Perfect! Please select a date for your appointment."),
        ("date", "Great! Now please choose a time slot."),
        ("slot", "")
    ]

    field, next_prompt = prompts[step]
    conversation['data'][field] = user_input

    # Step-specific handling
    if field == "name":
        # Use Gemini to intelligently extract the actual name
        extracted_name = gemini_utils.extract_name_from_input(user_input)
        conversation['data']['name'] = extracted_name
        conversation['step'] += 1
        response_text = next_prompt.format(name=extracted_name)

    elif field == "medical_issue":
        # Don't increment step yet - wait for doctor selection
        keyword_map = {
            'heart': 'Cardiologist', 'cardiac': 'Cardiologist',
            'skin': 'Dermatologist', 'hair': 'Dermatologist',
            'fever': 'General Physician', 'headache': 'General Physician',
            'joint': 'Orthopedic Surgeon', 'bone': 'Orthopedic Surgeon',
            'child': 'Pediatrician', 'cancer': 'Oncologist'
        }
        specialty = None
        for keyword, spec in keyword_map.items():
            if keyword in user_input.lower():
                specialty = spec
                break
        if not specialty:
            specialty = gemini_utils.get_specialty_from_issue(user_input) or "General Physician"
        doctors = db.get_doctors_by_specialty(specialty)
        if doctors:
            doctor_list = [{'id': doc['id'], 'name': doc['name'], 'specialty': doc['specialty']} for doc in doctors]
            response_text = f"Based on your symptoms, I recommend a {specialty}. Here are our available doctors:"
            conversation['step'] += 1  # Now increment to move to doctor selection
            session['voice_conversation'] = conversation
            return jsonify({'response': response_text, 'step': conversation['step'], 'doctors': doctor_list, 'show_doctor_cards': True, 'wait_for_selection': True})
        else:
            response_text = f"No {specialty} available. Please try again."
            session.pop('voice_conversation')
            return jsonify({'response': response_text, 'step': -1})

    elif field == "doctor":
        # Validate doctor exists (best-effort)
        chosen = user_input.strip()
        conversation['data']['doctor'] = chosen
        conversation['step'] += 1
        response_text = next_prompt  # ask for phone number

    elif field == "phone_number":
        # Use Gemini to intelligently extract and validate phone number
        extracted_phone = gemini_utils.extract_phone_from_input(user_input)
        
        # Validate: must be exactly 10 digits
        if not extracted_phone or len(extracted_phone) != 10:
            digits_found = ''.join(ch for ch in user_input if ch.isdigit())
            response_text = f"Please provide a valid 10-digit phone number. You provided {len(digits_found)} digits."
            session['voice_conversation'] = conversation
            return jsonify({'response': response_text, 'step': conversation['step']})
        
        conversation['data']['phone_number'] = extracted_phone
        conversation['step'] += 1
        
        # Generate dates for the next 7 days
        dates = []
        today = datetime.now()
        for i in range(7):
            date = today + timedelta(days=i)
            dates.append({
                'date': date.strftime('%Y-%m-%d'),
                'display': date.strftime('%A, %B %d')
            })
        
        session['voice_conversation'] = conversation
        return jsonify({'response': next_prompt, 'step': conversation['step'], 'show_date_picker': True, 'dates': dates})
    
    elif field == "date":
        # Store the selected date
        conversation['data']['date'] = user_input
        conversation['step'] += 1
        
        # Compute available time slots
        all_slots = [
            '9:00 AM','9:30 AM','10:00 AM','10:30 AM',
            '11:00 AM','11:30 AM','2:00 PM','2:30 PM',
            '3:00 PM','3:30 PM','4:00 PM','4:30 PM'
        ]
        available = [s for s in all_slots if not db.is_slot_booked(s)]
        
        session['voice_conversation'] = conversation
        return jsonify({'response': next_prompt, 'step': conversation['step'], 'show_time_slots': True, 'time_slots': available})

    elif field == "slot":
        conversation['step'] += 1  # Increment for slot
        try:
            data = conversation['data']
            if db.is_slot_booked(data['slot']):
                conversation['step'] -= 1
                response_text = f"Sorry, {data['slot']} is booked. Choose another time."
            else:
                # Map fields explicitly to DB API
                db.add_appointment(
                    patient_name=data['name'],
                    phone_number=data['phone_number'],
                    medical_issue=data['medical_issue'],
                    doctor=data['doctor'],
                    slot=data['slot'],
                    date=data.get('date', '')
                )
                twilio_utils.send_confirmation_sms(patient_name=data['name'], phone=data['phone_number'], issue=data['medical_issue'], doctor=data['doctor'], slot=data['slot'], date=data.get('date', ''))
                response_text = f"Confirmed! Your appointment with {data['doctor']} is set for {data['date']} at {data['slot']}. SMS sent!"
                session.pop('voice_conversation')
                return jsonify({'response': response_text, 'step': -1, 'completed': True})
        except Exception as e:
            response_text = f"Error: {e}. Please try again."
            session.pop('voice_conversation')
            return jsonify({'response': response_text, 'step': -1})
    else:
        # Generic next prompt handler for any missed case
        if conversation['step'] < len(prompts):
            if '{name}' in next_prompt:
                next_prompt = next_prompt.format(name=conversation['data'].get('name', ''))
            response_text = next_prompt
        else:
            response_text = "Thank you!"
            session.pop('voice_conversation')
            return jsonify({'response': response_text, 'step': -1, 'completed': True})

    session['voice_conversation'] = conversation
    return jsonify({'response': response_text, 'step': conversation['step']})

@app.route('/book_appointment', methods=['POST'])
def book_appointment():
    """Handles the voice receptionist flow for booking an appointment."""
    data = request.get_json()
    if not data or 'text_input' not in data:
        return jsonify({'status': 'error', 'message': 'No input provided.'}), 400

    text_input = data['text_input']

    # 1. Process the input with Gemini AI
    extracted_data = gemini_utils.process_voice_input(text_input)
    if not extracted_data:
        return jsonify({'status': 'error', 'message': 'Failed to process input with AI.'}), 500

    # 2. Validate the extracted information
    required_fields = ['name', 'phone_number', 'medical_issue', 'slot']
    missing_fields = [field for field in required_fields if not extracted_data.get(field)]
    if missing_fields:
        return jsonify({'status': 'incomplete', 'prompt': f'Please provide your {missing_fields[0].replace("_", " ")}.'}), 400

    # 3. Determine the doctor based on specialty
    specialty = gemini_utils.get_specialty_from_issue(extracted_data['medical_issue']) or "General Physician"
    doctors = db.get_doctors_by_specialty(specialty)
    if not doctors:
        return jsonify({'status': 'error', 'message': f'No doctors available for the specialty: {specialty}.'}), 404
    doctor_name = doctors[0]['name'] # Assign the first available doctor

    # 4. Check for slot availability
    if db.is_slot_booked(extracted_data['slot']):
        return jsonify({'status': 'error', 'message': f"The time slot '{extracted_data['slot']}' is already booked. Please choose another time."}), 409

    # 5. Store in SQL Database
    try:
        db.add_appointment(
            patient_name=extracted_data['name'],
            phone_number=extracted_data['phone_number'],
            medical_issue=extracted_data['medical_issue'],
            doctor=doctor_name,
            slot=extracted_data['slot'],
            date=extracted_data.get('date', '')
        )
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Failed to book appointment: {e}'}), 500

    # 6. Send Confirmation SMS via Twilio
    twilio_utils.send_confirmation_sms(
        patient_name=extracted_data['name'],
        phone=extracted_data['phone_number'],
        issue=extracted_data['medical_issue'],
        doctor=doctor_name,
        slot=extracted_data['slot'],
        date=extracted_data.get('date', '')
    )

    return jsonify({'status': 'success', 'message': f"Your appointment with {doctor_name} has been successfully booked. A confirmation SMS has been sent."}), 201

if __name__ == '__main__':
    # Initialize and seed databases on first run
    if not os.path.exists('clinic.db') or not os.path.exists('users.db'):
        db.init_databases()
        db.seed_user_database()
        print("Databases initialized and seeded.")
    app.run(debug=True)
