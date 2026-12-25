import streamlit as st
import requests
import json
import base64
from PIL import Image
import io

# 1. Master Admin Page Setup (Daraz-style professional config)
st.set_page_config(page_title="NcMart Master Admin HQ", page_icon="👑", layout="wide")

# 2. Tomar Ager Exact Google Sheet API Connection URL
API_URL = "https://script.google.com/macros/s/AKfycbwXCDIDws3oi5DOGNidoZYqUVlOt2r9hMc82eiMvTcakJVVqJl3wdr_OTMv5xMhLIXY/exec"

# Daraz-Style Orange & Clean Responsive CSS
st.markdown("""
<style>
    .daraz-header {
        background: linear-gradient(90deg, #F85606 0%, #FF7833 100%);
        padding: 16px 22px;
        border-radius: 10px;
        color: white;
        margin-bottom: 12px;
        box-shadow: 0 4px 10px rgba(248, 86, 6, 0.2);
    }
    .daraz-header h2 { color: white !important; margin: 0 !important; font-size: 1.6rem !important; }
    .daraz-header p { color: #FFF3EC !important; margin: 4px 0 0 0 !important; font-size: 0.9rem !important; }
    .stButton > button {
        border-radius: 6px !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetric"] {
        background-color: #FFF8F5;
        border: 1px solid #FFD8C4;
        padding: 12px;
        border-radius: 8px;
    }
    @media (max-width: 768px) {
        .block-container { padding: 1.2rem 0.8rem !important; }
        div[data-testid="column"] { width: 100% !important; flex: 1 1 100% !important; min-width: 100% !important; }
        .stButton > button { width: 100% !important; min-height: 44px !important; }
    }
</style>
""", unsafe_allow_html=True)

# Real-time data fetch korar function
@st.cache_data(ttl=2, show_spinner=False)
def get_live_data(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=10)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

# Google Sheet-e data pathanor function
def post_live_data(payload):
    try:
        res = requests.post(API_URL, data=json.dumps(payload), timeout=10)
        st.cache_data.clear()
        return res.status_code == 200
    except Exception:
        return False

# QR code image compress kore base64 bananor function
def process_qr_image(uploaded_file):
    img = Image.open(uploaded_file)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((300, 300))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=75)
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64_str}"

# 3. Persistent Master Admin Login (Modern st.query_params)
if "master_logged_in" not in st.session_state:
    st.session_state.master_logged_in = (st.query_params.get("m_auth") == "1")

if not st.session_state.master_logged_in:
    st.markdown('<div class="daraz-header"><h2>👑 NcMart Master Admin Portal</h2><p>Restricted Access: Platform Owner HQ Only</p></div>', unsafe_allow_html=True)
    
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        with st.form("master_login"):
            u_name = st.text_input("Master Username", placeholder="master")
            u_pass = st.text_input("Master Password", type="password", placeholder="1234")
            if st.form_submit_button("🔐 Login to Master HQ", type="primary", use_container_width=True):
                st.cache_data.clear()
                users = get_live_data("Users")
                valid = any(str(u.get("Username")) == u_name and str(u.get("Password")) == u_pass and u.get("Role") == "MasterAdmin" and u.get("Status") == "Active" for u in users)
                if valid:
                    st.session_state.master_logged_in = True
                    st.query_params["m_auth"] = "1"
                    st.rerun()
                else:
                    st.error("❌ Invalid Master Admin Credentials!")
    st.stop()

# 4. Load Real-Time Data
settings_data = get_live_data("Settings")
users_data = get_live_data("Users")
products_data = get_live_data("Products")
orders_data = get_live_data("Orders")
payments_data = get_live_data("PaymentMethods")

settings_dict = {str(item["Key"]): str(item["Value"]) for item in settings_data if "Key" in item}
curr = settings_dict.get("currency", "Rs.")
default_country = settings_dict.get("default_payment_country", "Nepal")

# 5. Daraz-Style Master Admin Header
h1, h2 = st.columns([5, 1])
with h1:
    st.markdown(f'<div class="daraz-header"><h2>👑 NcMart Master Admin HQ</h2><p>Default Country: <b>{default_country}</b> | Active Currency: <b>{curr}</b></p></div>', unsafe_allow_html=True)
with h2:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.master_logged_in = False
        st.query_params.clear()
        st.rerun()

# 6. Platform-Wide Analytics
m1, m2, m3, m4 = st.columns(4)
total_rev = sum(float(o.get("Total", 0)) for o in orders_data if str(o.get("Total", "")).replace('.','',1).isdigit())
m1.metric("👥 Staff & Sellers", len(users_data))
m2.metric("📦 Total Products", len(products_data))
m3.metric("🏦 Saved Accounts", len(payments_data))
m4.metric("💰 Total Sales", f"{curr} {total_rev:,.0f}")

st.divider()

# 7. Separate Clean Functional Tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🏦 Account Details",
    "💱 Global Currency",
    "🚚 Delivery Settings",
    "👥 Sellers & Admins",
    "📊 Live Overview"
])

# --- TAB 1: ACCOUNT DETAILS ---
with tab1:
    st.subheader("🏦 Add & Manage Your Receiving Accounts (Country by Country)")
    ac_col1, ac_col2 = st.columns([1.6, 2.4])
    
    with ac_col1:
        st.markdown("### ➕ Add New Account")
        with st.form("add_account_form", clear_on_submit=True):
            acc_country = st.selectbox("Select Country *", ["Nepal", "India", "Bangladesh", "USA / International", "UAE", "UK"])
            acc_method = st.text_input("Payment Method Name *", placeholder="e.g., eSewa, Khalti, Google Pay, PhonePe, Bank Transfer")
            acc_info = st.text_area("Account / UPI / Bank Details *", placeholder="e.g., Account Name: NC | eSewa ID: 98XXXXXXXX OR Bank A/C: 123456789")
            acc_qr = st.file_uploader("Upload QR Code Photo (Optional)", type=["jpg", "jpeg", "png", "webp"])
            
            if st.form_submit_button("💾 Save to Account Details", type="primary", use_container_width=True):
                if not acc_method.strip() or not acc_info.strip():
                    st.error("⚠️ Payment Method Name and Account Details are required!")
                else:
                    qr_str = process_qr_image(acc_qr) if acc_qr is not None else ""
                    payload = {
                        "sheet": "PaymentMethods",
                        "action": "add",
                        "row": [acc_country, acc_method.strip(), acc_info.strip(), qr_str, "No", "Active"]
                    }
                    if post_live_data(payload):
                        st.success(f"🎉 **{acc_method} ({acc_country})** added!")
                        st.rerun()

    with ac_col2:
        st.markdown("### 📋 Your Saved Accounts by Country")
        if len(payments_data) == 0:
            st.info("No accounts added yet.")
        else:
            saved_countries = sorted(list(set(str(p.get("Country")) for p in payments_data if p.get("Country"))))
            for c_name in saved_countries:
                st.markdown(f"#### 🌍 {c_name}")
                c_accounts = [p for p in payments_data if str(p.get("Country")) == c_name]
                for pm in c_accounts:
                    p1, p2, p3, p4 = st.columns([1.2, 3, 1.5, 1])
                    qr_val = str(pm.get("QR_Image", ""))
                    if qr_val.startswith("data:image") or qr_val.startswith("http"):
                        p1.image(qr_val, use_container_width=True)
                    else:
                        p1.write("💳 No QR")
                    p2.markdown(f"**{pm.get('MethodName')}**")
                    p2.caption(pm.get("AccountDetails"))
                    p3.write("🟢 Active" if pm.get("Status") == "Active" else "⚪ Off")
                    if p4.button("🗑️", key=f"del_acc_{pm['_rowIndex']}"):
                        post_live_data({"sheet": "PaymentMethods", "action": "deleteRow", "rowIndex": pm["_rowIndex"]})
                        st.rerun()
                st.divider()

# --- TAB 2: GLOBAL CURRENCY & COUNTRY PAYMENT ---
with tab2:
    st.subheader("💱 1. Store Currency Setting")
    curr_row = next((s for s in settings_data if str(s.get("Key")) == "currency"), None)
    cur_options = ["Rs.", "₹", "৳", "$", "€", "£"]
    c_sel1, c_sel2 = st.columns([2.5, 1.5])
    with c_sel1:
        selected_curr = st.selectbox("Select Active Store Currency:", cur_options, index=cur_options.index(curr) if curr in cur_options else 0)
    with c_sel2:
        st.write("")
        st.write("")
        if st.button("💾 Update Currency", type="primary", use_container_width=True):
            if curr_row:
                post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": curr_row["_rowIndex"], "colIndex": 2, "value": selected_curr})
            else:
                post_live_data({"sheet": "Settings", "action": "add", "row": ["currency", selected_curr]})
            st.rerun()

    st.divider()

    st.subheader("🌍 2. Default Country & Auto-Loaded Payment Methods")
    all_countries = ["Nepal", "India", "Bangladesh", "USA / International", "UAE", "UK"]
    dc1, dc2 = st.columns([2.5, 1.5])
    with dc1:
        chosen_country = st.selectbox("Select Default Country:", all_countries, index=all_countries.index(default_country) if default_country in all_countries else 0)
    with dc2:
        st.write("")
        st.write("")
        if chosen_country == default_country:
            st.success(f"⭐ **{chosen_country}** is Active Default")
        else:
            if st.button(f"⭐ Set {chosen_country} as Default", type="primary", use_container_width=True):
                def_row = next((s for s in settings_data if str(s.get("Key")) == "default_payment_country"), None)
                if def_row:
                    post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": def_row["_rowIndex"], "colIndex": 2, "value": chosen_country})
                else:
                    post_live_data({"sheet": "Settings", "action": "add", "row": ["default_payment_country", chosen_country]})
                st.rerun()

    country_methods = [pm for pm in payments_data if str(pm.get("Country")) == chosen_country]
    st.markdown(f"#### ☑️ Payment Methods Loaded from Account Details for **{chosen_country}**:")
    if len(country_methods) == 0:
        st.warning(f"⚠️ No accounts saved for **{chosen_country}** yet! Add them in **🏦 Account Details** tab first.")
    else:
        for pm in country_methods:
            mc1, mc2, mc3 = st.columns([3, 3, 2])
            is_on = (pm.get("Status") == "Active")
            checked = mc1.checkbox(f"**{pm.get('MethodName')}**", value=is_on, key=f"auto_chk_{pm['_rowIndex']}")
            mc2.caption(f"Account: {pm.get('AccountDetails')}")
            if checked != is_on:
                new_status = "Active" if checked else "Inactive"
                post_live_data({"sheet": "PaymentMethods", "action": "updateCell", "rowIndex": pm["_rowIndex"], "colIndex": 6, "value": new_status})
                st.rerun()
            mc3.write("🟢 Showing on Consumer Site" if is_on else "⚪ Hidden")
            st.divider()

    st.markdown("#### 🎯 Particular Product Payment Country Override")
    if len(products_data) > 0:
        override_opts = ["Default"] + all_countries
        for prod in products_data:
            pc1, pc2, pc3 = st.columns([3.5, 2, 1.5])
            pc1.write(f"**{prod.get('Name')}** *(Seller: {prod.get('Seller')})*")
            cur_pc = str(prod.get("PaymentCountry")) if str(prod.get("PaymentCountry")) in override_opts else "Default"
            sel_pc = pc2.selectbox("Region", override_opts, index=override_opts.index(cur_pc), key=f"pc_{prod['_rowIndex']}", label_visibility="collapsed")
            if pc3.button("💾 Apply", key=f"save_pc_{prod['_rowIndex']}"):
                post_live_data({"sheet": "Products", "action": "updateCell", "rowIndex": prod["_rowIndex"], "colIndex": 11, "value": sel_pc})
                st.rerun()

# --- TAB 3: DELIVERY SETTINGS ---
with tab3:
    st.subheader("🚚 Store Delivery Charge & Free Shipping Rules")
    del_charge_row = next((s for s in settings_data if str(s.get("Key")) == "delivery_charge"), None)
    free_lim_row = next((s for s in settings_data if str(s.get("Key")) == "free_delivery_limit"), None)
    cur_del = int(float(del_charge_row["Value"])) if del_charge_row else 100
    cur_free = int(float(free_lim_row["Value"])) if free_lim_row else 2000
    
    with st.form("delivery_settings_form"):
        d1, d2 = st.columns(2)
        new_del_charge = d1.number_input(f"Standard Delivery Charge ({curr})", min_value=0, value=cur_del, step=10)
        new_free_limit = d2.number_input(f"Minimum Order for FREE Delivery ({curr})", min_value=0, value=cur_free, step=100)
        if st.form_submit_button("💾 Save Delivery Settings", type="primary", use_container_width=True):
            if del_charge_row:
                post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": del_charge_row["_rowIndex"], "colIndex": 2, "value": str(new_del_charge)})
            else:
                post_live_data({"sheet": "Settings", "action": "add", "row": ["delivery_charge", str(new_del_charge)]})
            if free_lim_row:
                post_live_data({"sheet": "Settings", "action": "updateCell", "rowIndex": free_lim_row["_rowIndex"], "colIndex": 2, "value": str(new_free_limit)})
            else:
                post_live_data({"sheet": "Settings", "action": "add", "row": ["free_delivery_limit", str(new_free_limit)]})
            st.rerun()

# --- TAB 4: SELLERS & ADMINS ---
with tab4:
    col_add, col_list = st.columns([1.5, 2.5])
    with col_add:
        st.subheader("➕ Add Seller or Admin")
        with st.form("create_user_form", clear_on_submit=True):
            new_user = st.text_input("Username *")
            new_pass = st.text_input("Password *")
            new_role = st.selectbox("Select Role *", ["Seller", "Admin"])
            new_shop = st.text_input("Shop Name / Department *")
            if st.form_submit_button("✅ Create Account", type="primary", use_container_width=True):
                if new_user and new_pass and new_shop:
                    st.cache_data.clear()
                    if not any(str(u.get("Username")) == new_user for u in users_data):
                        post_live_data({"sheet": "Users", "action": "add", "row": [new_user, new_pass, new_role, new_shop, "Active"]})
                        st.rerun()
                    else:
                        st.error("❌ Username exists!")

    with col_list:
        st.subheader("📋 Registered Sellers & Admins")
        for u in users_data:
            u1, u2, u3, u4 = st.columns([2, 2, 2, 2])
            u1.write(f"**{u.get('Username')}** ({u.get('Role')})")
            u2.write(f"🏪 {u.get('ShopName')}")
            u3.write(f"Status: **{u.get('Status')}**")
            with u4:
                if u.get("Role") != "MasterAdmin":
                    new_st = "Blocked" if u.get("Status") == "Active" else "Active"
                    if st.button("🚫 Block" if u.get("Status") == "Active" else "✅ Activate", key=f"usr_{u.get('Username')}"):
                        post_live_data({"sheet": "Users", "action": "updateCell", "rowIndex": u["_rowIndex"], "colIndex": 5, "value": new_st})
                        st.rerun()
            st.divider()

# --- TAB 5: LIVE OVERVIEW ---
with tab5:
    st.subheader("📦 All Products")
    st.dataframe(products_data, use_container_width=True)
    st.subheader("🚚 All Orders")
    st.dataframe(orders_data, use_container_width=True)
