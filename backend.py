# backend_fin.py
import psycopg2
import os

# Database connection details
DB_HOST = "localhost"  # Or your database host
DB_NAME = "event_management_db"
DB_USER = "postgres"
DB_PASSWORD = "jksql"

# Function to get a database connection
def get_db_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        return conn
    except psycopg2.OperationalError as e:
        print(f"Error: Could not connect to the database. {e}")
        return None

# --- CRUD Operations for Users ---
def create_user(name, email, organization):
    conn = get_db_connection()
    if conn is None: return False
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (name, email, organization) VALUES (%s, %s, %s)",
            (name, email, organization)
        )
        conn.commit()
        return True
    except psycopg2.IntegrityError:
        return False  # User with this email already exists
    finally:
        cursor.close()
        conn.close()

def get_user_by_email(email):
    conn = get_db_connection()
    if conn is None: return None
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

# --- CRUD Operations for Events ---
def create_event(event_name, date, time, location, description, user_id):
    conn = get_db_connection()
    if conn is None: return None
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO events (event_name, event_date, event_time, location, description, user_id) VALUES (%s, %s, %s, %s, %s, %s) RETURNING event_id",
            (event_name, date, time, location, description, user_id)
        )
        event_id = cursor.fetchone()[0]
        conn.commit()
        return event_id
    except Exception as e:
        print(f"Error creating event: {e}")
        conn.rollback()
        return None
    finally:
        cursor.close()
        conn.close()

def get_events_by_user(user_id):
    conn = get_db_connection()
    if conn is None: return []
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM events WHERE user_id = %s ORDER BY event_date DESC", (user_id,))
    events = cursor.fetchall()
    cursor.close()
    conn.close()
    return events

# --- CRUD Operations for Ticket Types ---
def create_ticket_type(event_id, ticket_name, price, quantity):
    conn = get_db_connection()
    if conn is None: return False
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO ticket_types (event_id, ticket_name, price, quantity_available) VALUES (%s, %s, %s, %s)",
            (event_id, ticket_name, price, quantity)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"Error creating ticket type: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def get_ticket_types_for_event(event_id):
    conn = get_db_connection()
    if conn is None: return []
    cursor = conn.cursor()
    cursor.execute("SELECT ticket_type_id, ticket_name, price, quantity_available FROM ticket_types WHERE event_id = %s", (event_id,))
    tickets = cursor.fetchall()
    cursor.close()
    conn.close()
    return tickets

def get_ticket_type_by_id(ticket_type_id):
    conn = get_db_connection()
    if conn is None: return None
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM ticket_types WHERE ticket_type_id = %s", (ticket_type_id,))
    ticket_type = cursor.fetchone()
    cursor.close()
    conn.close()
    return ticket_type

def update_ticket_quantity(ticket_type_id, new_quantity):
    conn = get_db_connection()
    if conn is None: return False
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE ticket_types SET quantity_available = %s WHERE ticket_type_id = %s",
            (new_quantity, ticket_type_id)
        )
        conn.commit()
        return True
    except Exception as e:
        print(f"Error updating ticket quantity: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

# --- CRUD Operations for Attendees ---
def create_attendee(attendee_name, attendee_email, event_id, ticket_type_id):
    conn = get_db_connection()
    if conn is None: return False
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO attendees (attendee_name, attendee_email, event_id, ticket_type_id) VALUES (%s, %s, %s, %s)",
            (attendee_name, attendee_email, event_id, ticket_type_id)
        )
        conn.commit()
        return True
    except psycopg2.IntegrityError:
        return False  # Attendee already registered for this event
    finally:
        cursor.close()
        conn.close()

def get_attendees_for_event(event_id, ticket_type_id=None):
    conn = get_db_connection()
    if conn is None: return []
    cursor = conn.cursor()
    if ticket_type_id:
        cursor.execute(
            """
            SELECT a.attendee_name, a.attendee_email, tt.ticket_name, tt.price
            FROM attendees a
            JOIN ticket_types tt ON a.ticket_type_id = tt.ticket_type_id
            WHERE a.event_id = %s AND a.ticket_type_id = %s
            ORDER BY a.purchase_date ASC
            """, (event_id, ticket_type_id)
        )
    else:
        cursor.execute(
            """
            SELECT a.attendee_name, a.attendee_email, tt.ticket_name, tt.price
            FROM attendees a
            JOIN ticket_types tt ON a.ticket_type_id = tt.ticket_type_id
            WHERE a.event_id = %s
            ORDER BY a.purchase_date ASC
            """, (event_id,)
        )
    attendees = cursor.fetchall()
    cursor.close()
    conn.close()
    return attendees

# --- Business Insights ---
def get_event_insights(event_id):
    conn = get_db_connection()
    if conn is None: return None
    cursor = conn.cursor()
    try:
        # Total tickets sold (COUNT)
        cursor.execute("SELECT COUNT(*) FROM attendees WHERE event_id = %s", (event_id,))
        tickets_sold = cursor.fetchone()[0]

        # Total revenue (SUM)
        cursor.execute(
            """
            SELECT SUM(tt.price)
            FROM attendees a
            JOIN ticket_types tt ON a.ticket_type_id = tt.ticket_type_id
            WHERE a.event_id = %s
            """, (event_id,)
        )
        total_revenue = cursor.fetchone()[0] or 0

        # Average ticket price (AVG)
        cursor.execute(
            """
            SELECT AVG(tt.price)
            FROM attendees a
            JOIN ticket_types tt ON a.ticket_type_id = tt.ticket_type_id
            WHERE a.event_id = %s
            """, (event_id,)
        )
        avg_price = cursor.fetchone()[0] or 0

        # Min and Max ticket price
        cursor.execute(
            """
            SELECT MIN(tt.price), MAX(tt.price)
            FROM attendees a
            JOIN ticket_types tt ON a.ticket_type_id = tt.ticket_type_id
            WHERE a.event_id = %s
            """, (event_id,)
        )
        min_price, max_price = cursor.fetchone()
        min_price = min_price if min_price is not None else 0
        max_price = max_price if max_price is not None else 0

        return {
            "tickets_sold": tickets_sold,
            "total_revenue": total_revenue,
            "avg_price": avg_price,
            "min_price": min_price,
            "max_price": max_price
        }
    except Exception as e:
        print(f"Error getting insights: {e}")
        return None
    finally:
        cursor.close()
        conn.close()