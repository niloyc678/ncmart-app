import streamlit as st
import requests
import json
from concurrent.futures import ThreadPoolExecutor

# 1. Operation Admin Page Setup
st.set_page_config(page_title="NcMart Admin Panel - Verification & Operations", page_icon="🛡️", layout="wide")

# 2. Tomar Ager Exact Google Sheet API URL Ekhane Boshao
API_URL = "https://script.google.com/macros/s/AKfycbwXCDIDws3oi5DOGNidoZYqUVlOt2r9hMc82eiMvTcakJVVqJl3wdr_OTMv5xMhLIXY/exec"

# Daraz Pro HTML/CSS Theme
st.markdown("""
<style>
    .daraz-nav {
        background: linear-gradient(90deg, #F85606 0%, #FF6B1A 100%);
        padding: 14px 22px;
        border-radius: 10px;
        color: white;
        margin-bottom: 12px;
        box-shadow: 0 4px 12px rgba(248, 86, 6, 0.25);
    }
    .daraz-nav h2 { color: white !important; margin: 0 !important; font-size: 1.5rem !important; }
    .daraz-nav p { color: #FFF3EC !important; margin: 2px 0 0 0 !important; font-size: 0.85rem !important; }
    .live-dot { height: 10px; width: 10px; background-color: #22c55e; border-radius: 50%; display: inline-block; margin-right: 6px; }
    .stButton > button { border-radius: 6px !important; font-weight: 600 !important; transition: 0.1s !important; }
    @media (max-width: 768px) {
        .block-container { padding: 1rem 0.7rem !important; }
        div[data-testid="column"] { width: 100% !important; flex: 1 1 100% !important; min-width: 100% !important; }
        .stButton > button { width: 100% !important; min-height: 44px !important; }
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=15, show_spinner=False)
def fetch_sheet(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=8)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

def fetch_all_parallel(sheet_list):
    with ThreadPoolExecutor(max_workers=len(sheet_list)) as executor:
        results = list(executor.map(fetch_sheet, sheet_list))
    return dict(zip(sheet_list, results))

def post_live_data(payload):
    try:
        res = requests.post(API_URL, data=json.dumps(payload), timeout=8)
        st.cache_data.clear()
        return res.status_code == 200
    except Exception:
        return False

# 3. Persistent Admin Login Only
if "op_admin_user" not in st.session_state:
    st.session_state.op_admin_user = st.query_params.get("a_user")

if not st.session_state.op_admin_user:
    st.markdown('<div class="daraz-nav"><h2>🛡️ NcMart Operations Admin Login</h2><p>Authorized Moderators & Admins Only</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        with st.form("op_admin_login"):
            u_name = st.text_input("Admin Username")
            u_pass = st.text_input("Admin Password", type="password")
            if st.form_submit_button("🔐 Login to Admin Panel", type="primary", use_container_width=True):
                st.cache_data.clear()
                users = fetch_sheet("Users")
                valid = any(
                    str(u.get("Username")) == u_name and str(u.get("Password")) == u_pass and u.get("Role") in ["Admin", "MasterAdmin"] and u.get("Status") == "Active"
                    for u in users
                )
                if valid:
                    st.session_state.op_admin_user = u_name
                    st.query_params["a_user"] = u_name
                    st.rerun()
                else:
                    st.error("❌ Access Denied! Invalid Admin Credentials.")
    st.stop()

# 4. Admin Header
h1, h2 = st.columns([5.5, 1])
with h1:
    st.markdown(f'<div class="daraz-nav"><h2>🛡️ NcMart Operations & Verification Admin</h2><p><span class="live-dot"></span>Auto-Sync Live | Moderator: <b>{st.session_state.op_admin_user}</b></p></div>', unsafe_allow_html=True)
with h2:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.op_admin_user = None
        st.query_params.clear()
        st.rerun()

# 5. Live Auto-Refreshing Admin Queue (Updates every 4 seconds without refresh!)
@st.fragment(run_every=4)
def admin_live_queue():
    st.cache_data.clear()
    data_map = fetch_all_parallel(["Settings", "Users", "Products", "Orders"])
    settings_data = data_map["Settings"]
    users_data = data_map["Users"]
    products_data = data_map["Products"]
    orders_data = data_map["Orders"]

    settings_dict = {str(item["Key"]): str(item["Value"]) for item in settings_data if "Key" in item}
    curr = settings_dict.get("currency", "Rs.")

    pending_sellers = [u for u in users_data if u.get("Role") == "Seller" and u.get("Status") == "Pending"]
    pending_prods = [p for p in products_data if p.get("Status") == "Pending"]

    tab1, tab2, tab3 = st.tabs([
        f"🏪 Seller Verifications ({len(pending_sellers)})",
        f"📦 Product Approvals ({len(pending_prods)})",
        f"🚚 Order Delivery Control ({len(orders_data)})"
    ])

    with tab1:
        st.subheader("🏪 New Seller Applications")
        if len(pending_sellers) == 0:
            st.success("✅ No pending seller registrations right now.")
        else:
            for s in pending_sellers:
                c1, c2, c3 = st.columns([3, 2, 2])
                c1.write(f"**Shop Name:** {s.get('ShopName')} | **Username:** `{s.get('Username')}`")
                c2.warning("⏳ Waiting for Admin Check")
                with c3:
                    b1, b2 = st.columns(2)
                    if b1.button("✅ Approve", type="primary", key=f"app_sel_{s['_rowIndex']}"):
                        post_live_data({"sheet": "Users", "action": "updateCell", "rowIndex": s["_rowIndex"], "colIndex": 5, "value": "Active"})
                        st.rerun()
                    if b2.button("❌ Reject", key=f"rej_sel_{s['_rowIndex']}"):
                        post_live_data({"sheet": "Users", "action": "updateCell", "rowIndex": s["_rowIndex"], "colIndex": 5, "value": "Blocked"})
                        st.rerun()
                st.divider()

    with tab2:
        st.subheader("📦 Seller Products Waiting for Quality Check")
        if len(pending_prods) == 0:
            st.success("✅ All submitted products have been reviewed!")
        else:
            for p in pending_prods:
                ci, cd, ca = st.columns([1.2, 3.8, 2])
                img_src = str(p.get("Image", ""))
                if img_src.startswith("data:image") or img_src.startswith("http"):
                    ci.image(img_src, use_container_width=True)
                else:
                    ci.write("🖼️ No Image")
                cd.markdown(f"**{p.get('Name')}** *(Seller: `{p.get('Seller')}`)*")
                cd.write(f"Category: {p.get('Category')} | Price: **{curr} {p.get('Price')}** | Stock: {p.get('Stock')}")
                cd.caption(p.get("Desc"))
                with ca:
                    if st.button("✅ Approve & Publish", type="primary", key=f"app_prd_{p['_rowIndex']}", use_container_width=True):
                        post_live_data({"sheet": "Products", "action": "updateCell", "rowIndex": p["_rowIndex"], "colIndex": 10, "value": "Approved"})
                        st.rerun()
                    if st.button("❌ Reject Product", key=f"rej_prd_{p['_rowIndex']}", use_container_width=True):
                        post_live_data({"sheet": "Products", "action": "updateCell", "rowIndex": p["_rowIndex"], "colIndex": 10, "value": "Rejected"})
                        st.rerun()
                st.divider()

    with tab3:
        st.subheader("🚚 Customer Orders & Delivery Status")
        if len(orders_data) == 0:
            st.info("No customer orders yet.")
        else:
            for o in reversed(orders_data):
                o1, o2, o3 = st.columns([3, 3, 2])
                o1.write(f"**ID:** `{o.get('OrderID')}` | **{o.get('CustomerName')}** ({o.get('Phone')})")
                o1.caption(f"📍 {o.get('City')} - {o.get('Address')}")
                o2.write(f"🛍️ {o.get('Items')}")
                o2.write(f"💰 **{curr} {o.get('Total')}** ({o.get('Payment')})")
                with o3:
                    statuses = ["Pending", "Confirmed", "Out for Delivery", "Delivered", "Cancelled"]
                    cur_st = o.get("Status") if o.get("Status") in statuses else "Pending"
                    new_st = st.selectbox("Status", statuses, index=statuses.index(cur_st), key=f"ord_{o['_rowIndex']}")
                    if new_st != cur_st:
                        post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": new_st})
                        st.rerun()
                st.divider()

admin_live_queue()
