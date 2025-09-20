# frontend_fin.py
import streamlit as st
import backend as db
from datetime import date
import pandas as pd

# Global state management
if 'user' not in st.session_state:
    st.session_state.user = None

# --- Helper Functions ---
def login_form():
    st.title("Event Management Application")
    st.header("Login or Register")
    with st.form("login_form"):
        email = st.text_input("Enter your email:")
        name = st.text_input("Enter your name (for new user):")
        organization = st.text_input("Enter your organization (optional):")
        submitted = st.form_submit_button("Login / Register")

        if submitted and email:
            user = db.get_user_by_email(email)
            if user:
                st.session_state.user = user
                st.success(f"Welcome back, {user[1]}!")
                st.experimental_rerun()
            elif name:
                success = db.create_user(name, email, organization)
                if success:
                    user = db.get_user_by_email(email)
                    st.session_state.user = user
                    st.success(f"New user registered: {name}. Welcome!")
                    st.experimental_rerun()
                else:
                    st.error("Error registering user. Email might already be in use.")
            else:
                st.error("Email not found. Please provide a name to register.")

def event_creation_form():
    st.header("Create a New Event")
    with st.form("event_creation"):
        event_name = st.text_input("Event Name:")
        event_date = st.date_input("Date:")
        event_time = st.time_input("Time:")
        location = st.text_input("Location:")
        description = st.text_area("Description:")
        submitted = st.form_submit_button("Create Event")

        if submitted:
            user_id = st.session_state.user[0]
            event_id = db.create_event(event_name, event_date, event_time, location, description, user_id)
            if event_id:
                st.success(f"Event '{event_name}' created successfully!")
            else:
                st.error("Failed to create event.")

def ticket_management_form(event_id):
    st.subheader("Manage Tickets for this Event")
    with st.form(f"ticket_form_{event_id}"):
        ticket_name = st.text_input("Ticket Type Name:", key=f"t_name_{event_id}")
        price = st.number_input("Price:", min_value=0.0, format="%.2f", key=f"t_price_{event_id}")
        quantity = st.number_input("Quantity Available:", min_value=0, step=1, key=f"t_qty_{event_id}")
        submitted = st.form_submit_button("Add Ticket Type")

        if submitted:
            if db.create_ticket_type(event_id, ticket_name, price, quantity):
                st.success("Ticket type added successfully!")
                st.experimental_rerun()
            else:
                st.error("Failed to add ticket type.")

def registration_form(event_id, ticket_types):
    st.subheader("Register an Attendee")
    with st.form(f"registration_form_{event_id}"):
        attendee_name = st.text_input("Attendee Name:", key=f"a_name_{event_id}")
        attendee_email = st.text_input("Attendee Email:", key=f"a_email_{event_id}")
        
        ticket_options = {t[1]: t[0] for t in ticket_types}
        selected_ticket_name = st.selectbox("Select Ticket Type:", list(ticket_options.keys()), key=f"t_select_{event_id}")
        
        submitted = st.form_submit_button("Register Attendee")

        if submitted:
            ticket_type_id = ticket_options[selected_ticket_name]
            ticket_info = db.get_ticket_type_by_id(ticket_type_id)
            if ticket_info and ticket_info[4] > 0:  # Check if quantity > 0
                if db.create_attendee(attendee_name, attendee_email, event_id, ticket_type_id):
                    # Decrease ticket quantity
                    db.update_ticket_quantity(ticket_type_id, ticket_info[4] - 1)
                    st.success(f"Attendee {attendee_name} registered successfully!")
                    st.balloons()
                    # Placeholder for email communication
                    # st.info(f"Confirmation email sent to {attendee_email}.")
                    st.experimental_rerun()
                else:
                    st.error("Attendee with this email is already registered for this event.")
            else:
                st.warning("Selected ticket type is sold out!")

def dashboard(event):
    event_id = event[0]
    st.header(f"Dashboard for '{event[1]}'")

    # Business Insights
    insights = db.get_event_insights(event_id)
    if insights:
        st.subheader("Event Insights")
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Tickets Sold", insights["tickets_sold"])
        col2.metric("Total Revenue", f"₹{insights['total_revenue']:.2f}")
        col3.metric("Avg. Price", f"₹{insights['avg_price']:.2f}")
        col4.metric("Min. Price", f"₹{insights['min_price']:.2f}")
        col5.metric("Max. Price", f"₹{insights['max_price']:.2f}")

    # Registered Attendees & Filtering
    st.subheader("Registered Attendees")
    all_attendees = db.get_attendees_for_event(event_id)
    ticket_types = db.get_ticket_types_for_event(event_id)
    ticket_names = ["All"] + [t[1] for t in ticket_types]
    
    selected_ticket_name = st.selectbox("Filter by Ticket Type:", ticket_names)
    
    if selected_ticket_name == "All":
        display_attendees = all_attendees
    else:
        ticket_id = next(t[0] for t in ticket_types if t[1] == selected_ticket_name)
        display_attendees = db.get_attendees_for_event(event_id, ticket_id)

    if display_attendees:
        df = pd.DataFrame(display_attendees, columns=["Name", "Email", "Ticket Type", "Price"])
        st.dataframe(df)
    else:
        st.info("No attendees registered yet.")

    # Show tickets available
    st.subheader("Ticket Types Available")
    if ticket_types:
        df_tickets = pd.DataFrame(ticket_types, columns=["ID", "Name", "Price", "Quantity Available"])
        st.dataframe(df_tickets)
    else:
        st.info("No ticket types created yet.")

# --- Main App Logic ---
def main():
    st.set_page_config(layout="wide")
    
    if st.session_state.user is None:
        login_form()
    else:
        st.sidebar.title("Navigation")
        st.sidebar.write(f"Logged in as: **{st.session_state.user[1]}**")
        page = st.sidebar.radio("Go to:", ["Create Event", "My Events", "Log Out"])

        if page == "Create Event":
            event_creation_form()
        
        elif page == "My Events":
            st.header("My Events")
            user_id = st.session_state.user[0]
            events = db.get_events_by_user(user_id)
            if events:
                event_names = {event[1]: event for event in events}
                selected_event_name = st.selectbox("Select an Event:", list(event_names.keys()))

                if selected_event_name:
                    selected_event = event_names[selected_event_name]
                    event_id = selected_event[0]
                    
                    st.write("---")
                    dashboard(selected_event)
                    st.write("---")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        ticket_types = db.get_ticket_types_for_event(event_id)
                        ticket_management_form(event_id)
                    with col2:
                        registration_form(event_id, ticket_types)

            else:
                st.info("You haven't created any events yet.")

        elif page == "Log Out":
            st.session_state.user = None
            st.success("Logged out successfully!")
            st.experimental_rerun()

if __name__ == "__main__":
    main()