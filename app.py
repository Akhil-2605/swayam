import streamlit as st
import json
import os
import hashlib
import qrcode
from io import BytesIO
import random
from datetime import datetime
import pandas as pd
import folium
from streamlit_folium import st_folium
import math
# import pyzbar.pyzbar as pyzbar # COMMANDED OUT TO FIX DLL ERROR
# from PIL import Image # COMMANDED OUT TO FIX DLL ERROR

# --- 1. Constants and Directory Setup ---
DATA_FILE = 'citizens.json'
WORKER_FILE = 'workers.json'
COMPLAINT_FILE = 'complaints.json'
QR_DIR = 'qr_codes'
PHOTO_DIR = 'complaint_photos'

# Ensure directories exist
if not os.path.exists(QR_DIR):
    os.makedirs(QR_DIR)
if not os.path.exists(PHOTO_DIR):
    os.makedirs(PHOTO_DIR)

# --- 2. Worker Data Initialization ---

def hash_password(password):
    """Hashes a password using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()

def load_worker_data():
    """Loads worker data from the JSON file."""
    if os.path.exists(WORKER_FILE):
        with open(WORKER_FILE, 'r') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

def initialize_worker_data():
    """Initializes and saves 5 worker accounts if the file doesn't exist."""
    
    workers_list = [
        ("worker_alpha", "wpass123"),
        ("worker_bravo", "wpass456"),
        ("worker_charlie", "wpass789"),
        ("worker_delta", "wpass000"),
        ("worker_echo", "wpass!@#")
    ]
    
    if not os.path.exists(WORKER_FILE):
        worker_data = []
        for username, password in workers_list:
            worker_data.append({
                "username": username,
                "password": hash_password(password),
                "route_id": f"R{random.randint(10, 99)}",
                "assigned_area": f"Sector {random.choice(['A', 'B', 'C', 'D'])}",
                "status": "Ready",
                "current_credits": 0
            })
        
        with open(WORKER_FILE, 'w') as f:
            json.dump(worker_data, f, indent=4)
        
        print("\n--- Initialized Worker Credentials ---")
        for user, pwd in workers_list:
            print(f"Username: {user}, Password: {pwd}")
        print("--------------------------------------\n")
        
    return load_worker_data()

def validate_worker_login(username, password):
    """Validates worker credentials."""
    data = load_worker_data()
    hashed_password = hash_password(password)
    for worker in data:
        if worker.get('username') == username and worker.get('password') == hashed_password:
            return True, worker
    return False, None

# Initialize worker data on script start
WORKER_ACCOUNTS = initialize_worker_data()


# --- 3. Citizen Data, Cart, and Complaint Functions ---
PRODUCTS = [
    {"id": 1, "name": "Recycled PET Bottle Planter (Small)", "description": "Planter made from upcycled plastic bottles.", "credits": 50, "emoji": "🌱"},
    {"id": 2, "name": "Old Tire Coffee Table", "description": "Table from repurposed car tire and reclaimed wood.", "credits": 250, "emoji": "☕"},
    {"id": 3, "name": "Newspaper Pencil Set (5 pcs)", "description": "Eco-friendly pencils rolled from recycled newspaper.", "credits": 30, "emoji": "✏️"},
    {"id": 4, "name": "Circuit Board Coasters (4-pack)", "description": "Coasters made from salvaged circuit boards.", "credits": 120, "emoji": "💡"},
]
# Add 46 more product placeholders for a total of 50
for i in range(5, 51):
    PRODUCTS.append({
        "id": i,
        "name": f"Upcycled Item {i}",
        "description": f"Sustainable item variation {i}.",
        "credits": random.randint(20, 350),
        "emoji": random.choice(["✨", "📚", "🎧", "♻️", "💡"])
    })


def get_product_by_id(product_id):
    return next((p for p in PRODUCTS if p["id"] == product_id), None)

def add_to_cart(product_id):
    product = get_product_by_id(product_id)
    if product:
        if product_id in [item['id'] for item in st.session_state['cart']]:
            for item in st.session_state['cart']:
                if item['id'] == product_id:
                    item['quantity'] += 1
                    break
        else:
            st.session_state['cart'].append({'id': product_id, 'name': product['name'], 'credits': product['credits'], 'quantity': 1})
        st.success(f"Added *{product['name']}* to cart!")
        st.rerun()
    else:
        st.error("Error adding product to cart: Product not found.")

def remove_from_cart(product_id):
    st.session_state['cart'] = [item for item in st.session_state['cart'] if item['id'] != product_id]
    st.info("Item removed from cart.")
    st.rerun()

def calculate_cart_total():
    total_cost = sum(item['credits'] * item['quantity'] for item in st.session_state['cart'])
    total_items = sum(item['quantity'] for item in st.session_state['cart'])
    return total_cost, total_items

def process_cart_purchase():
    total_cost, total_items = calculate_cart_total()

    if total_items == 0:
        st.error("Your cart is empty. Please add products before checking out.")
        return False
        
    if st.session_state['citizen_credits'] >= total_cost:
        st.session_state['citizen_credits'] -= total_cost
        update_citizen_credits(st.session_state['username'], -total_cost) # Update file
        st.success(f"🎉 Order placed successfully! You purchased {total_items} items for *{total_cost}* credits.")
        st.session_state['cart'] = []
        st.rerun()
        return True
    else:
        st.error(f"Insufficient credits! You need {total_cost} credits but only have {st.session_state['citizen_credits']} 🪙.")
        return False

def load_citizen_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            try:
                data = json.load(f)
                return data if isinstance(data, list) else []
            except json.JSONDecodeError:
                return []
    return []

def save_citizen_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def get_citizen_data_by_username(username):
    """Retrieves citizen data by username."""
    data = load_citizen_data()
    for citizen in data:
        if citizen.get('username') == username:
            return citizen
    return None

def update_citizen_credits(username, credits_to_add):
    """Updates a citizen's credit balance in the data file."""
    data = load_citizen_data()
    for citizen in data:
        if citizen.get('username') == username:
            current_credits = citizen.get('credits', 0)
            citizen['credits'] = current_credits + credits_to_add
            save_citizen_data(data)
            # Update session state to reflect the change immediately
            if st.session_state.get('username') == username:
               st.session_state['citizen_credits'] = citizen['credits']
            return citizen['credits']
    return None

def calculate_credits(weight_kg):
    """
    Calculates credits based on waste weight.
    Formula: Credits = floor(Weight in kg * 5) + 5
    """
    try:
        weight_float = float(weight_kg)
        if weight_float <= 0:
            return 0
        
        # Base participation credit (5) + 5 credits for every full kg
        calculated_credits = math.floor(weight_float * 5) + 5
        return int(calculated_credits)
    except ValueError:
        return 0

def generate_qr_code(username):
    qr_data = f"SWAYAM_CITIZEN:{username}"
    qr_file_path = os.path.join(QR_DIR, f"{username}_qr.png")
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(qr_data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="teal", back_color="white")
    img.save(qr_file_path)
    return qr_file_path

def validate_login(username, password):
    data = load_citizen_data()
    hashed_password = hash_password(password)
    for citizen in data:
        if citizen.get('username') == username and citizen.get('password') == hashed_password:
            # Ensure credits is set in session state for the logged-in citizen
            st.session_state['citizen_credits'] = citizen.get('credits', 50) # Default to 50 (initial registration bonus)
            return True, citizen
    return False, None

def load_complaint_data():
    if os.path.exists(COMPLAINT_FILE):
        with open(COMPLAINT_FILE, 'r') as f:
            try:
                data = json.load(f)
                return data if isinstance(data, list) else []
            except json.JSONDecodeError:
                return []
    return []

def save_complaint_data(data):
    with open(COMPLAINT_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def report_complaint(description, uploaded_file):
    
    if not description and not uploaded_file:
        st.error("Please provide a description or upload a photo.")
        return

    complaint_id = f"CMP-{datetime.now().strftime('%Y%m%d%H%M%S')}-{random.randint(100, 999)}"
    photo_path = "N/A"
    
    if uploaded_file:
        file_extension = uploaded_file.name.split('.')[-1]
        photo_filename = f"{complaint_id}_photo.{file_extension}"
        photo_path = os.path.join(PHOTO_DIR, photo_filename)
        
        with open(photo_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

    simulated_location = "Lat: 20.27, Lon: 85.83 (Bhubaneswar, Odisha - Simulated)"
    
    complaint_data = {
        "id": complaint_id,
        "citizen_username": st.session_state['username'],
        "timestamp": datetime.now().isoformat(),
        "description": description,
        "photo_file": photo_path,
        "geo_tag": simulated_location,
        "status": "Submitted"
    }

    all_complaints = load_complaint_data()
    all_complaints.append(complaint_data)
    save_complaint_data(all_complaints)
    
    st.success(f"✅ Complaint *{complaint_id}* submitted successfully!")
    st.markdown(f"*Description:* {description}")
    st.markdown(f"*Simulated Geo-Tag:* {simulated_location}")


# --- 4. Session State Initialization ---
if 'page' not in st.session_state:
    st.session_state['page'] = 'hub'
if 'citizen_tab' not in st.session_state:
    st.session_state['citizen_tab'] = 'login'
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'worker_logged_in' not in st.session_state:
    st.session_state['worker_logged_in'] = False
if 'username' not in st.session_state:
    st.session_state['username'] = None
if 'worker_username' not in st.session_state:
    st.session_state['worker_username'] = None
if 'registration_successful' not in st.session_state:
    st.session_state['registration_successful'] = False
if 'qr_code_path' not in st.session_state:
    st.session_state['qr_code_path'] = None
if 'registered_username' not in st.session_state:
    st.session_state['registered_username'] = None
if 'citizen_credits' not in st.session_state:
    st.session_state['citizen_credits'] = 50 # Initial value
if 'cart' not in st.session_state:
    st.session_state['cart'] = []
if 'worker_page' not in st.session_state:
    st.session_state['worker_page'] = 'dashboard'
if 'citizen_qr_scan_result' not in st.session_state:
    st.session_state['citizen_qr_scan_result'] = None
    
# --- 5. Navigation Functions ---

def set_page(page_name):
    st.session_state['page'] = page_name
    st.session_state['worker_page'] = 'dashboard'
    st.session_state['citizen_qr_scan_result'] = None
    st.rerun()

def set_citizen_tab(tab_name):
    st.session_state['citizen_tab'] = tab_name

def set_worker_page(page_name):
    st.session_state['worker_page'] = page_name
    st.session_state['citizen_qr_scan_result'] = None
    st.rerun()

def set_page_recycled():
    set_page('recycled_products')

def set_page_shopping_cart():
    set_page('shopping_cart')

def set_page_complaint():
    set_page('report_complaint')

def set_page_maps():
    set_page('maps_tracking')

def set_page_community():
    set_page('community_system')


# --- 6. Worker Service Rendering Functions ---

def decode_qr_image_data(image_bytes):
    """
    Simulated function to decode a QR code from an image.
    (Kept for citizen portal QR generation functionality, but not used by worker scan).
    """
    
    # --- SIMULATION LOGIC ---
    if image_bytes:
        # Returning a fixed, known ID for a successful lookup
        return "SWAYAM_CITIZEN:user123"
    return None

# ==============================================================================
# UPDATED FUNCTION: QR Scanner (Simulated) and Manual ID Entry restored
# ==============================================================================
def render_worker_scan_bins():
    """Renders the QR scanner (simulated) and manual ID entry for workers to log waste and reward credits."""
    
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Dashboard', key='back_worker_dash_scan'):
            set_worker_page('dashboard')
            
    st.markdown('<h1 class="worker-service-title">🗑️ Log Waste Collection & Reward Credits</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="worker-subtitle">Worker: *{st.session_state["worker_username"]}* | Scan QR or manually log collection and reward citizens.</p>', unsafe_allow_html=True)
    st.markdown("---")

    # --- Part 1: Input Method Selection (Tabs) ---
    citizen_data = st.session_state['citizen_qr_scan_result']

    if citizen_data is None:
        tab_scan, tab_manual = st.tabs(["Scan with Camera (Simulated)", "Manual ID Entry"])

        # --- Tab 1: Simulated QR Scanning ---
        with tab_scan:
            st.subheader("1A. Scan Citizen QR Code")
            st.info("Since Streamlit cannot access a real QR scanner, this function simulates a successful scan leading to a known ID (user123).")
            
            # The st.camera_input is here, but the core logic is button-driven for simulation accuracy
            uploaded_file = st.camera_input("Capture Citizen QR Code", key="worker_qr_camera", label_visibility="collapsed")
            
            # This button simulates the worker successfully capturing/decoding an ID
            if st.button("Simulate Successful Scan", type="secondary", use_container_width=True, key="sim_scan_btn"):
                # Simulated QR data content is the unique prefix + a valid username
                qr_data_scanned = "SWAYAM_CITIZEN:user123"
                
                if qr_data_scanned:
                    # Logic to extract the username from the encoded QR data
                    if qr_data_scanned.startswith("SWAYAM_CITIZEN:"):
                        citizen_username = qr_data_scanned.split(":")[1].strip()
                        citizen_data = get_citizen_data_by_username(citizen_username)
                        
                        if citizen_data:
                            st.session_state['citizen_qr_scan_result'] = citizen_data
                            st.success(f"✅ QR Scanned! Citizen *{citizen_username}* found. Proceed to log waste.")
                            st.rerun()
                        else:
                            st.error(f"Citizen ID *{citizen_username}* found in QR but not registered in the system.")
                    else:
                        st.error("Invalid QR code format. Not a Swayam Citizen QR.")

        # --- Tab 2: Manual ID Entry ---
        with tab_manual:
            st.subheader("1B. Enter Citizen ID Manually")
            scan_form = st.form("manual_entry_form")
            with scan_form:
                st.info("Enter the citizen's *Username* (e.g., user123).")
                scan_input = st.text_input("Enter Citizen Username", placeholder="e.g., user123", key="scan_bin_input_manual")
                scan_submitted = st.form_submit_button("Search Citizen", type="secondary", use_container_width=True)

            if scan_submitted:
                if scan_input:
                    citizen_username = scan_input.strip()
                    citizen_data = get_citizen_data_by_username(citizen_username)
                    
                    if citizen_data:
                        st.session_state['citizen_qr_scan_result'] = citizen_data
                        st.success(f"✅ Citizen *{citizen_username}* found! Proceed to log waste below.")
                        st.rerun()
                    else:
                        st.error(f"Citizen ID *{citizen_username}* not found in the system. Please ensure they are registered.")
                else:
                    st.error("Please enter a Citizen ID/Username.")

    # --- Part 2: Weight Input and Credit Calculation (Shown only if citizen_data is available) ---
    citizen_data = st.session_state['citizen_qr_scan_result']

    if citizen_data:
        st.markdown("---")
        st.subheader("2. Citizen Details & Weight Entry")
        
        # Display Citizen Details
        st.markdown(f"*Citizen Username:* {citizen_data['username']}")
        st.markdown(f"*Address:* {citizen_data['address'][:50]}...")
        st.markdown(f"*Current Credits:* {citizen_data.get('credits', 0)} 🪙")
        
        # Weight Input Form
        with st.form("weight_entry_form"):
            weight_kg = st.number_input(
                "Enter Weight of Waste (Kilograms)",
                min_value=0.0,
                value=1.5,
                step=0.1,
                format="%.2f",
                key="weight_input"
            )
            
            # Show calculated credits before final submission
            calculated_credits = calculate_credits(weight_kg)
            st.info(f"Calculated Credits for *{weight_kg:.2f} kg: **{calculated_credits} 🪙*")

            log_submitted = st.form_submit_button("Log Collection and Post Credits", type="primary", use_container_width=True)

            if log_submitted:
                if weight_kg > 0:
                    credits_to_add = calculate_credits(weight_kg)
                    
                    # Update citizen's account
                    new_credit_balance = update_citizen_credits(citizen_data['username'], credits_to_add)
                    
                    if new_credit_balance is not None:
                        st.success(f"🎉 Collection Logged! *{credits_to_add} 🪙* posted.")
                        st.markdown(f"*New Balance for {citizen_data['username']}:* {new_credit_balance} 🪙")
                        st.session_state['citizen_qr_scan_result'] = None # Clear result after successful log
                        st.balloons()
                        st.rerun()
                    else:
                        st.error("Failed to update citizen credits. Data error.")
                else:
                    st.warning("Weight must be greater than 0 kg to post credits.")
# ==============================================================================
# END OF UPDATED FUNCTION
# ==============================================================================


def render_worker_complaint_box():
    """Renders the complaint review/update page for workers."""
    
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Dashboard', key='back_worker_dash_complaint'):
            set_worker_page('dashboard')
            
    st.markdown('<h1 class="worker-service-title">📬 Complaint Box</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="worker-subtitle">Worker: *{st.session_state["worker_username"]}* | Active Zone: Sector B</p>', unsafe_allow_html=True)
    st.markdown("---")
    
    all_complaints = load_complaint_data()
    relevant_complaints = [c for c in all_complaints if c['status'] != 'Resolved'][:5] # Show latest 5 unresolved

    st.subheader("Latest Unresolved Complaints")
    
    if not relevant_complaints:
        st.info("No active complaints in your assigned area.")
    else:
        for complaint in relevant_complaints:
            
            with st.expander(f"{complaint['id']}** (Status: *{complaint['status']}*)", expanded=False):
                st.markdown(f"*Citizen:* {complaint['citizen_username']}")
                st.markdown(f"*Reported:* {datetime.fromisoformat(complaint['timestamp']).strftime('%Y-%m-%d %H:%M')}")
                st.markdown(f"*Location:* {complaint['geo_tag']}")
                st.markdown(f"*Description:* {complaint['description']}")
                
                # Worker action form
                with st.form(f"update_form_{complaint['id']}"):
                    new_status = st.selectbox(
                        "Update Status",
                        options=["Submitted", "In Progress", "Resolved"],
                        index=["Submitted", "In Progress", "Resolved"].index(complaint['status']),
                        key=f"status_select_{complaint['id']}"
                    )
                    worker_notes = st.text_input("Worker Notes", placeholder="E.g., Pothole filled today.", key=f"notes_{complaint['id']}")
                    
                    if st.form_submit_button("Update Complaint", type="primary"):
                        # --- UPDATE LOGIC START ---
                        for c in all_complaints:
                            if c['id'] == complaint['id']:
                                c['status'] = new_status
                                c['worker_notes'] = worker_notes
                                break
                        
                        save_complaint_data(all_complaints)
                        # --- UPDATE LOGIC END ---

                        st.success(f"Complaint {complaint['id']} status updated to *{new_status}*.")
                        st.rerun()

def render_worker_waste_tracking():
    """Renders the status board for waste tracking and route management."""
    
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Dashboard', key='back_worker_dash_track'):
            set_worker_page('dashboard')
            
    st.markdown('<h1 class="worker-service-title">🗺️ Route & Waste Tracking</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="worker-subtitle">Worker: *{st.session_state["worker_username"]}* | Vehicle: V-101</p>', unsafe_allow_html=True)
    st.markdown("---")

    st.subheader("Today's Route Overview (Simulated)")
    
    # Simulate route completion data
    route_data = [
        {"stop": "Main Gate Community A", "time": "7:15 AM", "status": "✅ Done", "credits_logged": 50},
        {"stop": "Central Park Apartments", "time": "7:45 AM", "status": "✅ Done", "credits_logged": 35},
        {"stop": "Sector B Residential St.", "time": "8:30 AM", "status": "🔄 In Progress", "credits_logged": 15},
        {"stop": "Market Area Junction", "time": "9:15 AM", "status": "⏳ Pending", "credits_logged": 0},
    ]

    for item in route_data:
        icon = "🟢" if item['status'] == "✅ Done" else ("🟡" if item['status'] == "🔄 In Progress" else "⚫")
        st.markdown(f"{icon} *{item['stop']}* ({item['time']}) - Status: *{item['status']}* | Credits Logged: *{item['credits_logged']}*")

    st.markdown("---")
    st.subheader("Vehicle Status Control")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Total Weight Collected (Kg)", value=random.randint(450, 600))
    with col2:
        st.metric("Current Route Stops Completed", value=3, delta=1)

    new_vehicle_status = st.selectbox(
        "Update Vehicle Status",
        options=["On Route", "Collecting", "Maintenance Break", "Returning to Depot"],
        index=0
    )
    if st.button("Update Status", key="update_vehicle_status_btn", type="secondary", use_container_width=True):
        st.info(f"Vehicle status updated to: *{new_vehicle_status}*")
        st.rerun()


# --- 7. Page Rendering Functions (Modified) ---

def render_worker_dashboard():
    """Renders the main worker dashboard with service options."""
    
    worker = next((w for w in WORKER_ACCOUNTS if w['username'] == st.session_state['worker_username']), None)
    
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Home', key='worker_dash_back_home'):
            set_page('hub')
            st.session_state['worker_logged_in'] = False
            st.session_state['worker_username'] = None
            st.rerun()
            
    with header_cols[2]:
        if st.button("Logout", type="primary", key='worker_logout_dash', use_container_width=True):
            st.session_state['worker_logged_in'] = False
            st.session_state['worker_username'] = None
            set_page('worker')
            st.rerun()

    st.markdown(f'<h2 class="welcome-title worker-color-text" style="text-align: left; margin-top: 1rem; margin-bottom: 0.5rem; font-size: 2rem;">Welcome, {st.session_state["worker_username"]}!</h2>', unsafe_allow_html=True)
    st.markdown('<p class="welcome-subtitle" style="text-align: left; margin-bottom: 2rem;">Your operational dashboard for today\'s services.</p>', unsafe_allow_html=True)
    
    # Worker Stats
    st.markdown(f"""
        <div class="worker-stats-container worker-stats-3col">
            <div>
                <p>Route ID:</p>
                <h4>{worker['route_id']}</h4>
            </div>
            <div>
                <p>Assigned Area:</p>
                <h4>{worker['assigned_area']}</h4>
            </div>
            <div>
                <p>Status:</p>
                <h4 style="color: #4CAF50;">{worker['status']}</h4>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown('---')
    st.subheader("Worker Service Options")
    
    st.markdown('<div class="service-card-grid">', unsafe_allow_html=True)
    col_r1_1, col_r1_2, col_r1_3 = st.columns(3)
    
    with col_r1_1:
        st.markdown(
            """<div class="portal-card new-service-card" style="border-left: 5px solid #00bcd4;"><div><div class="icon-circle" style="background: linear-gradient(135deg, #00bcd4, #4dd0e1); font-size: 3rem;">&#x1F524; </div><h2 class="card-title">Log Waste Collection</h2><p class="card-description">Scan QR or enter ID, log weight, and reward credits.</p></div></div>""", unsafe_allow_html=True)
        st.button('Start Logging', on_click=set_worker_page, args=('scan_bins',), key='dash_scan_btn', use_container_width=True)
    
    with col_r1_2:
        st.markdown(
            """<div class="portal-card new-service-card" style="border-left: 5px solid #FF9800;"><div><div class="icon-circle" style="background: linear-gradient(135deg, #FF9800, #FFB74D); font-size: 3rem;">&#x1F4E9; </div><h2 class="card-title">Complaint Box</h2><p class="card-description">View and resolve local citizen complaints.</p></div></div>""", unsafe_allow_html=True)
        st.button('Check Complaints', on_click=set_worker_page, args=('complaint_box',), key='dash_complaint_worker_btn', use_container_width=True)
        
    with col_r1_3:
        st.markdown(
            """<div class="portal-card new-service-card" style="border-left: 5px solid #4CAF50;"><div><div class="icon-circle" style="background: linear-gradient(135deg, #4CAF50, #81C784); font-size: 3rem;">&#x1F69C; </div><h2 class="card-title">Waste Tracking</h2><p class="card-description">Update route progress and vehicle status.</p></div></div>""", unsafe_allow_html=True)
        st.button('View Route', on_click=set_worker_page, args=('waste_tracking',), key='dash_tracking_worker_btn', use_container_width=True)
        
    st.markdown('</div>', unsafe_allow_html=True)


def render_worker_page():
    """Handles worker login and dashboard navigation."""
    if st.session_state['worker_logged_in']:
        
        # Navigate worker sub-pages
        if st.session_state['worker_page'] == 'dashboard':
            render_worker_dashboard()
        elif st.session_state['worker_page'] == 'scan_bins':
            render_worker_scan_bins()
        elif st.session_state['worker_page'] == 'complaint_box':
            render_worker_complaint_box()
        elif st.session_state['worker_page'] == 'waste_tracking':
            render_worker_waste_tracking()
            
    else:
        # Worker Login Form
        header_cols = st.columns([1, 1, 1])
        with header_cols[0]:
            if st.button('← Back to Home', key='worker_back_home'):
                set_page('hub')
        with header_cols[2]:
            st.markdown('<p class="header-title worker-color-text" style="text-align: right; margin-top: 0.5rem;">Swayam Portal</p>', unsafe_allow_html=True)
        st.markdown('<div style="text-align: center; margin-top: 3rem;"><div class="icon-circle worker-icon" style="width: 6rem; height: 6rem; font-size: 3.5rem;">&#x1F4BC;</div></div>', unsafe_allow_html=True)
        st.markdown('<h2 class="welcome-title" style="font-size: 2rem; margin-top: 1rem; margin-bottom: 0.25rem;">Worker Portal</h2>', unsafe_allow_html=True)
        st.markdown('<p class="welcome-subtitle" style="margin-bottom: 2rem;">Login to access your worker dashboard</p>', unsafe_allow_html=True)
        st.markdown('<div class="center-content"><div class="auth-card worker-style">', unsafe_allow_html=True)
        st.markdown('<h3 class="auth-title">Worker Login</h3>', unsafe_allow_html=True)
        st.markdown('<p class="auth-subtitle">Enter your credentials to continue</p>', unsafe_allow_html=True)
        
        with st.form("worker_login_form"):
            st.markdown('<label class="form-label">Username</label>', unsafe_allow_html=True)
            login_username = st.text_input("Username", key="worker_login_user", placeholder="Enter your username (e.g., worker_alpha)", label_visibility="collapsed")
            st.markdown('<label class="form-label">Password</label>', unsafe_allow_html=True)
            login_password = st.text_input("Password", type="password", key="worker_login_pass", placeholder="Enter your password (e.g., wpass123)", label_visibility="collapsed")
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
            
            if submitted:
                is_valid, worker_data = validate_worker_login(login_username, login_password)
                if is_valid:
                    st.session_state['worker_logged_in'] = True
                    st.session_state['worker_username'] = login_username
                    st.success("Worker Login successful!")
                    st.rerun()
                else:
                    st.error("Invalid worker username or password.")
        
        st.markdown('<p class="worker-registration-text">Worker registration is managed by administrators</p>', unsafe_allow_html=True)
        st.markdown('</div></div>', unsafe_allow_html=True)

# --- Citizen Pages (Simplified for brevity, but needed for context) ---
def render_shopping_cart():
    total_cost, total_items = calculate_cart_total()
    
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Store', key='back_to_store'):
            set_page('recycled_products')
    with header_cols[2]:
        st.markdown(
            f"""<div class="credit-score-box"><p class="score-label">My Credits</p><p class="score-value">{st.session_state['citizen_credits']} 🪙</p></div>""", unsafe_allow_html=True)
    st.markdown('<h1 class="welcome-title" style="text-align: left; margin-top: 1rem; margin-bottom: 0.5rem; font-size: 2.5rem;">🛒 Your Shopping Cart</h1>', unsafe_allow_html=True)
    
    cart_col, summary_col = st.columns([2, 1])
    with cart_col:
        if not st.session_state['cart']:
            st.info("Your cart is empty. Start shopping for sustainable goods!")
        else:
            for item in st.session_state['cart']:
                item_cols = st.columns([3, 1, 1])
                with item_cols[0]: st.markdown(f"{item['name']}")
                with item_cols[1]: st.markdown(f"{item['quantity']} x {item['credits']} 🪙")
                with item_cols[2]: st.button("Remove", key=f"remove_item_{item['id']}", on_click=remove_from_cart, args=(item['id'],), use_container_width=True)
            st.markdown("---")
            st.markdown(f"*Total Items:* {total_items}")

    with summary_col:
        st.markdown(f"""<div class="summary-box"><h3>Order Summary</h3><p>Items in Cart: <span>{total_items}</span></p><p class="total-cost">Total Credits: <span class="credits-amount">{total_cost} 🪙</span></p></div>""", unsafe_allow_html=True)
        st.markdown('<div style="margin-top: 1.5rem;">', unsafe_allow_html=True)
        if total_cost > 0: st.button("Proceed to Checkout", key='checkout_btn', on_click=process_cart_purchase, type="primary", use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

def render_recycled_products():
    total_cost, total_items = calculate_cart_total()
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Dashboard', key='back_recycled'): set_page('citizen')
    with header_cols[1]:
        st.button(f"🛒 Cart ({total_items})", key='go_to_cart_btn', on_click=set_page_shopping_cart, use_container_width=True)
    with header_cols[2]:
        st.markdown(f"""<div class="credit-score-box"><p class="score-label">My Credits</p><p class="score-value">{st.session_state['citizen_credits']} 🪙</p></div>""", unsafe_allow_html=True)
    st.markdown('<h1 class="welcome-title" style="text-align: left; margin-top: 1rem; margin-bottom: 0.5rem; font-size: 2.5rem;">♻️ Recycled Products Store</h1>', unsafe_allow_html=True)
    st.markdown('<p class="welcome-subtitle" style="text-align: left; margin-bottom: 2rem;">Spend your *Swayam Credits* on sustainable and upcycled goods!</p>', unsafe_allow_html=True)
    
    num_products = len(PRODUCTS)
    cols_per_row = 4
    store_container = st.container()
    
    with store_container:
        for i in range(0, num_products, cols_per_row):
            cols = st.columns(cols_per_row)
            for j in range(cols_per_row):
                product_index = i + j
                if product_index < num_products:
                    product = PRODUCTS[product_index]
                    with cols[j]:
                        st.markdown(
                            f"""<div class="product-card"><div class="product-emoji">{product['emoji']}</div><h3 class="product-title">{product['name']}</h3><p class="product-description">{product['description']}</p><p class="product-price">Cost: <span class="credits-amount">{product['credits']} 🪙</span></p></div>""", unsafe_allow_html=True)
                        with st.form(key=f"buy_form_{product['id']}"):
                            st.form_submit_button("Add to Cart", on_click=add_to_cart, args=(product['id'],), type="primary", use_container_width=True)
            st.markdown('<div style="margin-bottom: 2rem;"></div>', unsafe_allow_html=True)

def render_report_complaint():
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Dashboard', key='back_complaint'): set_page('citizen')
    with header_cols[2]:
        st.markdown(f"""<div class="credit-score-box"><p class="score-label">My Credits</p><p class="score-value">{st.session_state['citizen_credits']} 🪙</p></div>""", unsafe_allow_html=True)
    st.markdown('<h1 class="welcome-title" style="text-align: left; margin-top: 1rem; margin-bottom: 0.5rem; font-size: 2.5rem;">🚨 Report a Complaint</h1>', unsafe_allow_html=True)
    st.markdown('<p class="welcome-subtitle" style="text-align: left; margin-bottom: 1.5rem;">Use your camera to capture and geo-tag issues in your community.</p>', unsafe_allow_html=True)
    st.warning("⚠️ *Note:* For true geo-tagging, this feature would require a custom mobile application.")

    with st.form("complaint_form", clear_on_submit=True):
        st.markdown('<label class="form-label">Geo-Tagged Photo Upload</label>', unsafe_allow_html=True)
        uploaded_file = st.camera_input("Capture/Upload Issue Photo (Max 5MB)", key="complaint_photo_input", label_visibility="collapsed")
        st.markdown('<label class="form-label">Problem Description</label>', unsafe_allow_html=True)
        description = st.text_area("Describe the Problem in Detail", placeholder="E.g., Large pothole at the intersection...", key="complaint_description_input", label_visibility="collapsed", height=150)
        st.markdown('<p style="font-size: 0.9rem; color: #6b7280; margin-top: 1rem;">By submitting, you confirm the issue is present at your current or reported location.</p>', unsafe_allow_html=True)
        submitted = st.form_submit_button("Submit Complaint", type="primary", use_container_width=True)
        if submitted: report_complaint(description, uploaded_file)

def render_maps_tracking():
    # Placeholder for maps tracking page
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Dashboard', key='back_maps'): set_page('citizen')
    with header_cols[2]:
        st.markdown(f"""<div class="credit-score-box"><p class="score-label">My Credits</p><p class="score-value">{st.session_state['citizen_credits']} 🪙</p></div>""", unsafe_allow_html=True)
        
    st.markdown('<h1 class="welcome-title" style="text-align: left; margin-top: 1rem; margin-bottom: 0.5rem; font-size: 2.5rem;">📍 Service Maps and Tracking</h1>', unsafe_allow_html=True)
    st.markdown('<p class="welcome-subtitle" style="text-align: left; margin-bottom: 1.5rem;">Track the real-time location of the garbage collection vehicles in your area.</p>', unsafe_allow_html=True)
    
    CENTER_LAT = 20.27
    CENTER_LON = 85.83
    
    if 'truck_data' not in st.session_state:
        st.session_state['truck_data'] = []
        for i in range(1, 4):
            lat_offset = random.uniform(-0.02, 0.02)
            lon_offset = random.uniform(-0.03, 0.03)
            st.session_state['truck_data'].append({
                'name': f"Truck {i} (Route {i})", 
                'status': "On Route" if i == 1 else ("At Depot" if i == 2 else "Collecting"), 
                'latitude': CENTER_LAT + lat_offset, 
                'longitude': CENTER_LON + lon_offset
            })

    truck_data = st.session_state['truck_data']
    
    m = folium.Map(location=[CENTER_LAT, CENTER_LON], zoom_start=12, tiles="OpenStreetMap")
    
    # --- UPDATED ICON LOGIC ---
    for truck in truck_data:
        # Determine icon color based on status
        if truck['status'] == "On Route":
            icon_color = "green"
        elif truck['status'] == "Collecting":
            icon_color = "blue"
        else: # "At Depot" or other statuses
            icon_color = "red"
            
        # Create a custom truck icon with the determined color
        custom_icon = folium.Icon(
            icon="truck",       # Uses the Font Awesome 'truck' icon
            prefix='fa',        # Specifies the Font Awesome library
            color=icon_color
        )
        
        folium.Marker(
            [truck['latitude'], truck['longitude']], 
            popup=f"<b>{truck['name']}</b><br>Status: <i>{truck['status']}</i>", # Using <i> for italics
            tooltip=truck['name'],
            icon=custom_icon  # Apply the new custom icon
        ).add_to(m)
        
    # --- MAP FIX START ---
    # FIX: Increase width to 900 to fill the container and remove the "white box" gap
    # Also added CSS to ensure iframe centers properly
    st.markdown("""<style>iframe { display: block; margin: 0 auto; }</style>""", unsafe_allow_html=True)
    st_folium(m, width=900, height=500, key="map1")
    # --- MAP FIX END ---
    
    st.markdown("---")
    st.subheader("Vehicle Status Board")
    status_cols = st.columns(3)
    for i, truck in enumerate(truck_data):
        with status_cols[i % 3]:
            color = "green" if truck['status'] == "On Route" else ("#2196F3" if truck['status'] == "Collecting" else "red")
            # This section already correctly used a white background div
            st.markdown(f"""<div style="background-color: white; padding: 10px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); border-left: 5px solid {color}; margin-bottom: 10px;"><p style="margin: 0; font-weight: bold;">🚚 {truck['name']}</p><p style="margin: 0; font-size: 0.9em; color: {color};">Status: <i>{truck['status']}</i></p><p style="margin: 0; font-size: 0.8em; color: #6b7280;">Approx. Lat: {truck['latitude']:.4f}</p></div>""", unsafe_allow_html=True)


def render_community_system():
    # UPDATED: Added sections for GOs/News and Terms and Conditions
    header_cols = st.columns([1, 1, 1])
    with header_cols[0]:
        if st.button('← Back to Dashboard', key='back_community'): set_page('citizen')
    with header_cols[2]:
        st.markdown(f"""<div class="credit-score-box"><p class="score-label">My Credits</p><p class="score-value">{st.session_state['citizen_credits']} 🪙</p></div>""", unsafe_allow_html=True)
    st.markdown('<h1 class="welcome-title" style="text-align: left; margin-top: 1rem; margin-bottom: 0.5rem; font-size: 2.5rem;">📣 Community Center</h1>', unsafe_allow_html=True)
    st.markdown('<p class="welcome-subtitle" style="text-align: left; margin-bottom: 1.5rem;">Official announcements, terms of service, and local news from the municipality.</p>', unsafe_allow_html=True)
    
    tab_news, tab_terms = st.tabs(["Local Municipality GOs/News", "Terms and Conditions"])
    
    with tab_news:
        st.subheader("📰 Latest Government Orders (GOs) and News")
        
        st.markdown("---")
        st.markdown("*GO No. 2024/05/A: New Waste Segregation Policy (Effective June 1)*")
        st.markdown("The municipality has mandated a new 3-bin system: Wet (Green), Dry (Blue), and Hazardous (Red). Please collect your new bins from the community office.")
        st.markdown('<p style="font-size: 0.85em; color: #6b7280;">Posted: May 15, 2024</p>', unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("*Community Alert: Special Collection Drive Next Weekend*")
        st.markdown("A special collection drive for electronic waste (e-waste) and bulky items will take place on Saturday, May 25th. Drop-off points will be active from 9:00 AM to 4:00 PM.")
        st.markdown('<p style="font-size: 0.85em; color: #6b7280;">Posted: May 10, 2024</p>', unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("*Notice: Credit Value Adjustment*")
        st.markdown("Due to changes in recycling commodity prices, the credit reward rate has been adjusted from 5 credits/kg to *6 credits/kg*, effective immediately. See 'Terms' for details.")
        st.markdown('<p style="font-size: 0.85em; color: #6b7280;">Posted: May 1, 2024</p>', unsafe_allow_html=True)
        
    with tab_terms:
        st.subheader("📜 Swayam Program Terms and Conditions")
        
        st.markdown("*1. Eligibility and Registration*")
        st.markdown("Participation is open to all registered residents of the municipal area. Registration requires valid Aadhar and address proof. Misrepresentation of identity will result in account termination.")
        
        st.markdown("*2. Credit Earning and Redemption*")
        st.markdown("- Credits are rewarded based on the quantity and quality of segregated waste, as measured by the authorized worker's equipment.")
        st.markdown("- Credits can only be redeemed for products within the Swayam Recycled Products Store or for approved municipal services (if applicable).")
        st.markdown("- Credits have no monetary cash value and cannot be transferred or sold.")
        
        st.markdown("*3. Waste Handling*")
        st.markdown("- Only properly segregated, non-contaminated waste will be eligible for credits.")
        st.markdown("- Hazardous waste must be clearly marked and separated as per current municipal GOs.")
        
        st.markdown('<p style="font-size: 0.85em; color: #6b7280;">Last updated: May 1, 2024</p>', unsafe_allow_html=True)


def render_hub_page():
    # Corrected the hub page to use on_click to set the page state
    st.markdown('<h1 class="welcome-title">Welcome to Swayam</h1>', unsafe_allow_html=True)
    st.markdown('<p class="welcome-subtitle">Select your portal to continue</p>', unsafe_allow_html=True)
    col_citizen, col_worker = st.columns(2)
    with col_citizen:
        st.markdown(
            """<div class="portal-card" id="citizen-card"><div><div class="icon-circle citizen-icon">&#x1F465; </div><h2 class="card-title">Citizen Portal</h2><p class="card-description">Access citizen services, register and access account</p></div></div>""", unsafe_allow_html=True)
        st.button('Continue to Citizen Portal', on_click=set_page, args=('citizen',), key='citizen_portal_btn_hub', help='Click to enter the Citizen Portal', use_container_width=True)
    with col_worker:
        st.markdown(
            """<div class="portal-card" id="worker-card"><div><div class="icon-circle worker-icon">&#x1F4BC; </div><h2 class="card-title">Worker Portal</h2><p class="card-description">Access worker dashboard and manage your tasks</p></div></div>""", unsafe_allow_html=True)
        st.button('Continue to Worker Portal', on_click=set_page, args=('worker',), key='worker_portal_btn_hub', help='Click to enter the Worker Portal', use_container_width=True)


def render_citizen_page():
    # Citizen registration success display
    if st.session_state.get('registration_successful'):
        st.session_state['citizen_tab'] = 'login'
        st.success("Registration successful! Your unique QR Code is generated below.")
        st.info("You can use your Username and Password to log in now.")
        qr_path = st.session_state.pop('qr_code_path', None)
        reg_username = st.session_state.pop('registered_username', None)
        st.session_state['registration_successful'] = False
        if qr_path and reg_username:
            st.subheader(f"QR Code for {reg_username}")
            st.image(qr_path, caption=f'Unique ID: {reg_username}')
            with open(qr_path, "rb") as file:
                st.download_button(label="Download QR Code", data=file, file_name=os.path.basename(qr_path), mime="image/png", type="primary")
        if st.button("Back to Login", key='reg_success_back_to_login'):
            st.rerun()
        return

    # Citizen Dashboard
    if st.session_state['logged_in']:
        header_cols = st.columns([1, 1, 1])
        with header_cols[0]:
            if st.button('← Back to Home', key='citizen_dash_back_home'): set_page('hub')
        with header_cols[2]:
            st.markdown(f"""<div class="credit-score-box"><p class="score-label">My Credits</p><p class="score-value">{st.session_state['citizen_credits']} 🪙</p></div>""", unsafe_allow_html=True)
        welcome_col, logout_col = st.columns([3, 1])
        with welcome_col:
            st.markdown(f'<h2 class="welcome-title citizen-color-text" style="text-align: left; margin-top: 1rem; margin-bottom: 0.5rem; font-size: 2rem;">Welcome, {st.session_state["username"]}!</h2>', unsafe_allow_html=True)
            st.markdown('<p class="welcome-subtitle" style="text-align: left; margin-bottom: 2rem;">Access your citizen services below.</p>', unsafe_allow_html=True)
        with logout_col:
            if st.button("Logout", type="primary", key='citizen_logout_dash', use_container_width=True):
                st.session_state['logged_in'] = False
                st.session_state['username'] = None
                st.rerun()
        st.markdown('<div class="service-card-grid">', unsafe_allow_html=True)
        col_r1_1, col_r1_2 = st.columns(2)
        with col_r1_1:
            st.markdown("""<div class="portal-card new-service-card" id="recycled-card" style="border-left: 5px solid #4CAF50;"><div><div class="icon-circle" style="background: linear-gradient(135deg, #4CAF50, #81C784); font-size: 3rem;">&#x1F3F5; </div><h2 class="card-title">Recycled Products</h2><p class="card-description">Browse and purchase sustainable, recycled goods</p></div></div>""", unsafe_allow_html=True)
            st.button('Go to Store', on_click=set_page_recycled, key='dash_recycled_btn', use_container_width=True)
        with col_r1_2:
            st.markdown("""<div class="portal-card new-service-card" style="border-left: 5px solid #FF9800;"><div><div class="icon-circle" style="background: linear-gradient(135deg, #FF9800, #FFB74D); font-size: 3rem;">&#x1F6A8; </div><h2 class="card-title">Report a Complaint</h2><p class="card-description">Submit and track neighborhood issues and complaints</p></div></div>""", unsafe_allow_html=True)
            st.button('File Complaint', on_click=set_page_complaint, key='dash_complaint_btn', use_container_width=True)
        col_r2_1, col_r2_2 = st.columns(2)
        with col_r2_1:
            st.markdown("""<div class="portal-card new-service-card" style="border-left: 5px solid #2196F3;"><div><div class="icon-circle" style="background: linear-gradient(135deg, #2196F3, #64B5F6); font-size: 3rem;">&#x1F5FA; </div><h2 class="card-title">Maps and Tracking</h2><p class="card-description">View service routes and monitor worker location</p></div></div>""", unsafe_allow_html=True)
            st.button('View Map', on_click=set_page_maps, key='dash_maps_btn', use_container_width=True)
        with col_r2_2:
            st.markdown("""<div class="portal-card new-service-card" style="border-left: 5px solid #9C27B0;"><div><div class="icon-circle" style="background: linear-gradient(135deg, #9C27B0, #BA68C8); font-size: 3rem;">&#x1F4AC; </div><h2 class="card-title">Community System</h2><p class="card-description">Engage with local groups and share ideas</p></div></div>""", unsafe_allow_html=True)
            st.button('Enter Community', on_click=set_page_community, key='dash_community_btn', use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # Citizen Login/Registration Form
    else:
        header_cols = st.columns([1, 1, 1])
        with header_cols[0]:
            if st.button('← Back to Home', key='citizen_login_back_home'): set_page('hub')
        with header_cols[2]:
            st.markdown('<p class="header-title citizen-color-text" style="text-align: right; margin-top: 0.5rem;">Swayam Portal</p>', unsafe_allow_html=True)
        st.markdown('<div style="text-align: center; margin-top: 3rem;"><div class="icon-circle citizen-icon" style="width: 6rem; height: 6rem; font-size: 3.5rem;">&#x1F465;</div></div>', unsafe_allow_html=True)
        st.markdown('<h2 class="welcome-title" style="font-size: 2rem; margin-top: 1rem; margin-bottom: 0.25rem;">Citizen Portal</h2>', unsafe_allow_html=True)
        st.markdown('<p class="welcome-subtitle" style="margin-bottom: 2rem;">Access your citizen services</p>', unsafe_allow_html=True)
        st.markdown('<div class="center-content">', unsafe_allow_html=True)
        tab_cols = st.columns([1, 1])
        with tab_cols[0]:
            if st.button('Login', key='login_tab', use_container_width=True): set_citizen_tab('login')
        with tab_cols[1]:
            if st.button('Register', key='register_tab', use_container_width=True): set_citizen_tab('register')
        st.markdown('<div class="auth-card citizen-style">', unsafe_allow_html=True)
        if st.session_state['citizen_tab'] == 'login':
            st.markdown('<h3 class="auth-title">Welcome Back</h3>', unsafe_allow_html=True)
            st.markdown('<p class="auth-subtitle">Login to access your citizen dashboard</p>', unsafe_allow_html=True)
            with st.form("citizen_login_form"):
                login_username = st.text_input("Username", value="", key="citizen_login_user", placeholder="Enter your username", label_visibility="collapsed")
                login_password = st.text_input("Password", type="password", value="", key="citizen_login_pass", placeholder="Enter your password", label_visibility="collapsed")
                submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
                if submitted:
                    is_valid, citizen_data = validate_login(login_username, login_password)
                    if is_valid:
                        st.session_state['logged_in'] = True
                        st.session_state['username'] = login_username
                        st.success("Login successful!")
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")
        elif st.session_state['citizen_tab'] == 'register':
            st.markdown('<h3 class="auth-title">Create Account</h3>', unsafe_allow_html=True)
            st.markdown('<p class="auth-subtitle">Register to begin using citizen services</p>', unsafe_allow_html=True)
            with st.form("citizen_register_form"):
                reg_username = st.text_input("Username", placeholder="Preferred Username (e.g., user123)", key="reg_user", label_visibility="collapsed")
                reg_email = st.text_input("Email", placeholder="Email Address", key="reg_email", label_visibility="collapsed")
                reg_phone = st.text_input("Phone Number", placeholder="e.g., +91 98765 43210", key="reg_phone", label_visibility="collapsed")
                reg_aadhar = st.text_input("Aadhar Number", placeholder="12-digit Aadhar Number", key="reg_aadhar", label_visibility="collapsed")
                reg_address = st.text_area("Address", placeholder="Your Full Residential Address", key="reg_address", label_visibility="collapsed")
                reg_password = st.text_input("Password", type="password", placeholder="Password (min 8 characters)", key="reg_pass", label_visibility="collapsed")
                reg_confirm_password = st.text_input("Confirm Password", type="password", placeholder="Confirm Password", key="reg_cpass", label_visibility="collapsed")
                
                reg_submitted = st.form_submit_button("Register", type="primary", use_container_width=True)
                if reg_submitted:
                    data = load_citizen_data()
                    if reg_password != reg_confirm_password: st.error("Passwords do not match.")
                    elif any(c.get('username') == reg_username for c in data): st.error("Username is already taken.")
                    elif len(reg_password) < 8: st.error("Password must be at least 8 characters.")
                    else:
                        qr_file_path = generate_qr_code(reg_username)
                        new_citizen = {
                            "username": reg_username, "email": reg_email, "phone": reg_phone, "aadhar": reg_aadhar,
                            "address": reg_address, "password": hash_password(reg_password), "qr_code_path": qr_file_path,
                            "credits": 50 # Initial credit bonus for registering
                        }
                        data.append(new_citizen)
                        save_citizen_data(data)
                        st.session_state['registration_successful'] = True
                        st.session_state['qr_code_path'] = qr_file_path
                        st.session_state['registered_username'] = reg_username
                        st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)


# --- 8. Main Function and Execution ---
def main():
    # --- Custom Styling (CSS) ---
    custom_css = """
    <style>
    /* 1. General App Styling */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;700;900&display=swap');
    html, body, [class*="stApp"] {
        font-family: 'Inter', sans-serif;
        color: #1f2937;
    }
    .stApp { background-color: #f8f8f8; padding-top: 0 !important; }
    .st-emotion-cache-1pxn4lp, .st-emotion-cache-1vq4p4 { padding-top: 0rem; padding-bottom: 0rem; }
    
    button[key='citizen_portal_btn_hub'], button[key='worker_portal_btn_hub'] {
        margin-top: 0.5rem; height: 2.5rem !important; font-size: 0.9rem !important;
    }
    .center-content { display: flex; flex-direction: column; align-items: center; width: 100%; }

    /* 2. Header and Titles */
    .header-title { font-size: 1.5rem; font-weight: 700; margin-top: 0.5rem; }
    .citizen-color-text { color: #00bcd4; } /* Teal */
    .worker-color-text { color: #8000ff; } /* Purple */
    
    .welcome-title { font-size: 3rem; font-weight: 900; color: #1f2937; text-align: center; margin-top: 4rem; margin-bottom: 0.5rem; }
    .welcome-subtitle { text-align: center; color: #6b7280; font-size: 1.125rem; margin-bottom: 3rem; }

    /* Credit Score Box Styling */
    .credit-score-box {
        background-color: white; padding: 0.5rem 1rem; border-radius: 0.75rem; text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1); border: 2px solid #ffc107;
        width: 100%; max-width: 150px; float: right; margin-top: 0.5rem; user-select: none;
    }
    .score-label { font-size: 0.8rem; color: #6b7280; margin: 0; padding: 0; font-weight: 600; }
    .score-value { font-size: 1.5rem; font-weight: 900; color: #1f2937; margin: 0; padding: 0; }

    /* 3. Portal Cards (Home Page & Dashboard Services) */
    .portal-card {
        border-radius: 1.5rem; padding: 2.5rem; text-align: center; background-color: white;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        transition: transform 0.2s, box-shadow 0.2s, border 0.2s; height: 100%;
        display: flex; flex-direction: column; justify-content: space-between; border: 1px solid #e5e7eb; cursor: pointer;
    }
    .service-card-grid > div { margin-bottom: 1.5rem; }

    .icon-circle {
        width: 6rem; height: 6rem; border-radius: 50%;
        display: flex; align-items: center; justify-content: center;
        margin: 0 auto 1rem; font-size: 3.5rem; font-weight: 900;
        color: white; box-shadow: 0 5px 10px rgba(0,0,0,0.2);
    }
    .citizen-icon { background: linear-gradient(135deg, #00bcd4, #4dd0e1); }
    .worker-icon { background: linear-gradient(135deg, #8000ff, #9933ff); }

    .card-title { font-size: 1.5rem; font-weight: 800; color: #1f2937; margin-top: 0.5rem; margin-bottom: 0.5rem; }
    .card-description { font-size: 1rem; color: #6b7280; }
    
    /* 4. Product Card Styling (Store) */
    .product-card {
        background-color: white; border: 1px solid #e5e7eb; border-radius: 0.5rem; padding: 1rem;
        height: 100%; display: flex; flex-direction: column; justify-content: space-between;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05); transition: box-shadow 0.2s;
    }
    .product-card:hover { box-shadow: 0 8px 12px rgba(0,0,0,0.1); }
    .product-emoji { font-size: 4rem; margin-bottom: 0.75rem; text-align: center; }
    .product-title { font-size: 1.2rem; font-weight: 700; color: #1f2937; margin-top: 0; margin-bottom: 0.5rem; }
    .product-description { font-size: 0.9rem; color: #6b7280; flex-grow: 1; margin-bottom: 1rem; height: 3.5rem; overflow: hidden; }
    .product-price { font-size: 1rem; font-weight: 600; color: #1f2937; margin-bottom: 0.75rem; }
    .credits-amount { font-weight: 900; color: #ffc107; font-size: 1.1rem; }
    
    /* 5. Cart Summary Box */
    .summary-box {
        background-color: white; padding: 1rem; border-radius: 0.5rem; border: 2px solid #00bcd4;
        box-shadow: 0 4px 8px rgba(0,0,0,0.1);
    }
    .summary-box h3 { color: #1f2937; margin-top: 0; padding-bottom: 0.5rem; border-bottom: 1px solid #eee; }
    .summary-box p { display: flex; justify-content: space-between; font-size: 1rem; color: #6b7280; margin: 0.5rem 0; }
    .summary-box .total-cost { font-weight: 700; color: #1f2937; font-size: 1.2rem; margin-top: 1rem; padding-top: 0.5rem; border-top: 1px dashed #ddd; }
    .summary-box .credits-amount { font-size: 1.2rem; }

    /* 6. Worker Stats Dashboard */
    .worker-stats-container {
        display: flex; justify-content: space-between; background-color: white;
        padding: 1rem; border-radius: 8px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 2rem;
    }
    .worker-stats-3col > div { text-align: center; flex: 1; border-right: 1px solid #eee; padding: 0 0.5rem; }
    .worker-stats-3col > div:last-child { border-right: none; }
    .worker-stats-3col p { margin: 0; font-size: 0.9rem; color: #6b7280; font-weight: 600; }
    .worker-stats-3col h4 { margin: 0.25rem 0 0 0; font-size: 1.2rem; font-weight: 900; color: #1f2937; }
    .worker-service-title {
        font-size: 2.5rem; font-weight: 900; color: #1f2937; text-align: left;
        margin-top: 1rem; margin-bottom: 0.5rem; border-left: 5px solid #8000ff; padding-left: 10px;
    }
    .worker-subtitle { text-align: left; color: #6b7280; font-size: 1.125rem; margin-bottom: 1.5rem; }

    /* 7. Streamlit Component Overrides - BUTTON FIXES */

    /* FIX: Style for Login/Register Tab Buttons */
    button[key='login_tab'], button[key='register_tab'] {
        background-color: #f0f2f6 !important;
        color: #31333F !important;
        border: 1px solid #d1d5db !important;
        font-weight: 600 !important;
    }

    /* FIX: General Primary Button Style (Citizen Teal) */
    .stButton > button:not([key='login_tab']):not([key='register_tab']):not([key*='worker']) {
        background: linear-gradient(to right, #00bcd4, #4dd0e1) !important;
        color: white !important;
        border: none !important;
        font-weight: 700 !important;
    }
    
    /* FIX: Worker Primary Button Style (Purple) */
    .stButton > button[key*='worker_'], button[key*='dash_scan_btn'], button[key*='dash_complaint_worker_btn'], button[key*='dash_tracking_worker_btn'] {
        background: linear-gradient(to right, #8000ff, #9933ff) !important;
        color: white !important;
        border: none !important;
        font-weight: 700 !important;
    }

    .form-label { font-size: 0.9rem; font-weight: 600; color: #1f2937; margin-top: 1rem; margin-bottom: 0.25rem; display: block; }
    .worker-registration-text { text-align: center; color: #6b7280; font-size: 0.8rem; margin-top: 1.5rem; margin-bottom: 0; }

    /* Footer */
    .footer-text {
        text-align: center; padding: 1rem 0; border-top: 1px solid #e5e7eb; color: #9ca3af;
        font-size: 0.875rem; position: fixed; bottom: 0; left: 0; width: 100%;
        background-color: #f8f8f8; z-index: 1000;
    }
    div.block-container { padding-bottom: 5rem; }
    .block-container { max-width: 900px; padding-left: 1rem; padding-right: 1rem; }
    </style>
    """
    st.markdown(custom_css, unsafe_allow_html=True)
    
    # --- Footer ---
    st.markdown('<div class="footer-text">Powered by <span>Brain Bots</span></div>', unsafe_allow_html=True)

    # --- Page Rendering Logic ---
    if st.session_state['page'] == 'hub':
        st.markdown('<p class="header-title citizen-color-text" style="margin-top: 1.5rem; margin-left: 1rem;">Swayam Portal</p>', unsafe_allow_html=True)
        render_hub_page()
    elif st.session_state['page'] == 'citizen':
        render_citizen_page()
    elif st.session_state['page'] == 'worker':
        render_worker_page()
        
    # Citizen Service Pages
    elif st.session_state['page'] == 'recycled_products':
        render_recycled_products()
    elif st.session_state['page'] == 'shopping_cart':
        render_shopping_cart()
    elif st.session_state['page'] == 'report_complaint':
        render_report_complaint()
    elif st.session_state['page'] == 'maps_tracking':
        render_maps_tracking()
    elif st.session_state['page'] == 'community_system':
        render_community_system()

if __name__ == '__main__':
    main()