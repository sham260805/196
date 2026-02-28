import sqlite3

# --- Database Connection Functions ---

def get_clinic_db_connection():
    """Establishes a connection to the clinic (appointments) database."""
    conn = sqlite3.connect('clinic.db')
    conn.row_factory = sqlite3.Row
    return conn

def get_user_db_connection():
    """Establishes a connection to the user (doctors and admins) database."""
    conn = sqlite3.connect('users.db')
    conn.row_factory = sqlite3.Row
    return conn

# --- Initialization and Seeding ---

def init_databases():
    """Initializes both the clinic and user databases."""
    # Initialize clinic.db
    conn_clinic = get_clinic_db_connection()
    cursor_clinic = conn_clinic.cursor()
    cursor_clinic.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            medical_issue TEXT NOT NULL,
            doctor TEXT NOT NULL,
            date TEXT,
            slot TEXT NOT NULL
        )
    ''')
    # Add the 'date' column if it doesn't exist (for backward compatibility)
    try:
        cursor_clinic.execute('SELECT date FROM appointments LIMIT 1')
    except sqlite3.OperationalError:
        cursor_clinic.execute('ALTER TABLE appointments ADD COLUMN date TEXT')
    
    conn_clinic.commit()
    conn_clinic.close()

    # Initialize users.db
    conn_users = get_user_db_connection()
    cursor_users = conn_users.cursor()
    cursor_users.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'doctor',
            specialty TEXT
        )
    ''')
    # Add the 'specialty' column if it doesn't exist (for backward compatibility)
    try:
        cursor_users.execute('SELECT specialty FROM users LIMIT 1')
    except sqlite3.OperationalError:
        cursor_users.execute('ALTER TABLE users ADD COLUMN specialty TEXT')

    conn_users.commit()
    conn_users.close()

def seed_user_database():
    """Seeds the user database with an admin and sample doctors."""
    users = [
        ('admin', 'admin123', 'admin', None),
        ('Dr. Evans', 'evans123', 'doctor', 'Cardiologist'),
        ('Dr. Martinez', 'martinez123', 'doctor', 'General Physician'),
        ('Dr. Lee', 'lee123', 'doctor', 'Physiotherapist'),
        ('Dr. Garcia', 'garcia123', 'doctor', 'Neurologist'),
        ('Dr. Chen', 'chen123', 'doctor', 'Dermatologist')
    ]
    conn = get_user_db_connection()
    cursor = conn.cursor()
    try:
        cursor.executemany('INSERT INTO users (name, password, role, specialty) VALUES (?, ?, ?, ?)', users)
        conn.commit()
    except sqlite3.IntegrityError:
        pass  # Users already exist
    finally:
        conn.close()

# --- User Management Functions (users.db) ---

def add_doctor(name, password, specialty):
    """Adds a new doctor to the user database."""
    conn = get_user_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO users (name, password, role, specialty) VALUES (?, ?, ?, ?)', (name, password, 'doctor', specialty))
        conn.commit()
    except sqlite3.IntegrityError:
        raise ValueError(f"Doctor with name '{name}' already exists.")
    finally:
        conn.close()

def remove_doctor(doctor_id):
    """Removes a doctor from the user database by their ID."""
    conn = get_user_db_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM users WHERE id = ? AND role = ?', (doctor_id, 'doctor'))
    conn.commit()
    conn.close()

def get_doctors_by_specialty(specialty):
    """Retrieves all doctors with a specific specialty."""
    conn = get_user_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE role = ? AND specialty = ? ORDER BY name', ('doctor', specialty))
    doctors = cursor.fetchall()
    conn.close()
    return doctors

def get_all_doctors():
    """Retrieves all users with the 'doctor' role."""
    conn = get_user_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE role = ? ORDER BY name', ('doctor',))
    doctors = cursor.fetchall()
    conn.close()
    return doctors

def get_doctor_by_id(doctor_id):
    """Retrieves a doctor's details by their ID."""
    conn = get_user_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ? AND role = ?', (doctor_id, 'doctor'))
    doctor = cursor.fetchone()
    conn.close()
    return doctor

def update_doctor(doctor_id, name, password, specialty):
    """Updates a doctor's details in the user database."""
    conn = get_user_db_connection()
    cursor = conn.cursor()
    if password:
        cursor.execute('UPDATE users SET name = ?, password = ?, specialty = ? WHERE id = ?', (name, password, specialty, doctor_id))
    else:
        cursor.execute('UPDATE users SET name = ?, specialty = ? WHERE id = ?', (name, specialty, doctor_id))
    conn.commit()
    conn.close()

def get_user_by_name(name):
    """Retrieves a user's details by their name from the user database."""
    conn = get_user_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE name = ?', (name,))
    user = cursor.fetchone()
    conn.close()
    return user

# --- Appointment Management Functions (clinic.db) ---

def is_slot_booked(slot):
    """Checks if a given time slot is already booked."""
    conn = get_clinic_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM appointments WHERE slot = ?', (slot,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def add_appointment(patient_name, phone_number, medical_issue, doctor, slot, date=None):
    """Adds a new appointment to the clinic database."""
    if is_slot_booked(slot):
        raise ValueError("This time slot is already booked.")
    conn = get_clinic_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO appointments (patient_name, phone_number, medical_issue, doctor, date, slot)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (patient_name, phone_number, medical_issue, doctor, date, slot))
    conn.commit()
    conn.close()

def get_all_appointments():
    """Retrieves all appointments from the clinic database."""
    conn = get_clinic_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM appointments ORDER BY date, slot')
    appointments = cursor.fetchall()
    conn.close()
    return appointments

def get_appointments_for_doctor(doctor_name):
    """Retrieves all appointments for a specific doctor."""
    conn = get_clinic_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM appointments WHERE doctor = ? ORDER BY date, slot', (doctor_name,))
    appointments = cursor.fetchall()
    conn.close()
    return appointments

if __name__ == '__main__':
    init_databases()
    seed_user_database()
    print("Databases initialized and user database seeded.")
