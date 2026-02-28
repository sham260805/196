import sqlite3

def migrate_database():
    """Adds the 'date' column to existing appointments table if it doesn't exist."""
    try:
        # Connect to clinic database
        conn = sqlite3.connect('clinic.db')
        cursor = conn.cursor()
        
        # Check if date column exists
        cursor.execute("PRAGMA table_info(appointments)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'date' not in columns:
            print("Adding 'date' column to appointments table...")
            cursor.execute('ALTER TABLE appointments ADD COLUMN date TEXT')
            conn.commit()
            print("✅ Successfully added 'date' column!")
        else:
            print("✅ 'date' column already exists!")
        
        conn.close()
        print("\n✅ Database migration completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during migration: {e}")

if __name__ == '__main__':
    migrate_database()
