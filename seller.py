import streamlit as st
import requests
import json
import base64
from PIL import Image
import io
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

# 1. Seller Portal Page Setup
st.set_page_config(page_title="NcMart Seller Center - Shop Portal", page_icon="🏪", layout="wide")

# 2. Tomar Ager Exact Google Sheet API URL Ekhane Boshao
API_URL = "https://script.google.com/macros/s/AKfycbwXCDIDws3oi5DOGNidoZYqUVlOt2r9hMc82eiMvTcakJVVqJl3wdr_OTMv5xMhLIXY/exec"

# Daraz Pro Seller Center CSS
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

def process_uploaded_image(uploaded_file):
    img = Image.open(uploaded_file)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((320, 320))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=70)
    b64_str = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64_str}"

# 3. Persistent Seller Login
if "seller_user" not in st.session_state:
    st.session_state.seller_user = st.query_params.get("s_user")
if "seller_shop" not in st.session_state:
    st.session_state.seller_shop = st.query_params.get("s_shop")

# 4. Seller Login & Registration
if not st.session_state.seller_user:
    st.markdown('<div class="daraz-nav"><h2>🏪 NcMart Seller Center</h2><p>Grow your business with NcMart | Manage your shop & orders</p></div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 2.5, 1])
    with c2:
        tab_login, tab_reg = st.tabs(["🔑 Seller Login", "📝 Register New Shop"])
        with tab_login:
            with st.form("seller_login_form"):
                u_name = st.text_input("Seller Username")
                u_pass = st.text_input("Password", type="password")
                if st.form_submit_button("🔓 Login to My Shop", type="primary", use_container_width=True):
                    st.cache_data.clear()
                    users = fetch_sheet("Users")
                    found = next((u for u in users if str(u.get("Username")) == u_name and str(u.get("Password")) == u_pass and u.get("Role") == "Seller"), None)
                    if found:
                        if found.get("Status") == "Active":
                            st.session_state.seller_user = found.get("Username")
                            st.session_state.seller_shop = found.get("ShopName")
                            st.query_params["s_user"] = found.get("Username")
                            st.query_params["s_shop"] = found.get("ShopName")
                            st.rerun()
                        elif found.get("Status") == "Pending":
                            st.warning("⏳ **Verification Pending:** Admin verification takes **3 to 4 hours**.")
                        else:
                            st.error("🚫 Your seller account is Blocked.")
                    else:
                        st.error("❌ Invalid Seller Username or Password!")

        with tab_reg:
            st.info("ℹ️ After registration, our Admin team will verify your shop details within **3 to 4 hours**.")
            with st.form("seller_reg_form", clear_on_submit=True):
                reg_shop = st.text_input("Shop / Business Name *")
                reg_user = st.text_input("Choose Username *")
                reg_pass = st.text_input("Create Password *", type="password")
                if st.form_submit_button("📩 Submit Shop Registration", type="primary", use_container_width=True):
                    if not reg_shop or not reg_user or not reg_pass:
                        st.error("⚠️ Please fill in all fields!")
                    else:
                        st.cache_data.clear()
                        users = fetch_sheet("Users")
                        if any(str(u.get("Username")) == reg_user for u in users):
                            st.error("❌ Username already taken!")
                        else:
                            if post_live_data({"sheet": "Users", "action": "add", "row": [reg_user, reg_pass, "Seller", reg_shop, "Pending"]}):
                                st.success("🎉 **Registration Submitted!** Please wait **3 to 4 hours** for Admin approval.")
    st.stop()

# 5. Seller Dashboard Header
h1, h2 = st.columns([5.5, 1])
with h1:
    st.markdown(f'<div class="daraz-nav"><h2>🏪 {st.session_state.seller_shop} (Seller Dashboard)</h2><p><span class="live-dot"></span>Auto-Sync Live | Account: <b>{st.session_state.seller_user}</b></p></div>', unsafe_allow_html=True)
with h2:
    st.write("")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.seller_user = None
        st.session_state.seller_shop = None
        st.query_params.clear()
        st.rerun()

# 6. Seller Control Tabs (Add product is outside fragment so form never resets while typing!)
t1, t2, t3 = st.tabs([
    "➕ Add New Product",
    "📦 My Products (Live Status)",
    "🚚 My Shop Orders (Live)"
])

with t1:
    settings_init = fetch_sheet("Settings")
    curr_init = next((str(i["Value"]) for i in settings_init if str(i.get("Key")) == "currency"), "Rs.")
    st.subheader("➕ Submit Product with Device Photo")
    with st.form("seller_add_prod", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            p_name = st.text_input("Product Name *")
            p_cat = st.selectbox("Category *", ["Electronics", "Fashion", "Home & Living", "Gadgets", "Accessories"])
            p_stock = st.number_input("Stock Quantity *", min_value=1, value=10)
        with c2:
            p_old = st.number_input(f"Regular Price ({curr_init}) *", min_value=1, value=1500)
            p_price = st.number_input(f"Selling Price ({curr_init}) *", min_value=1, value=1200)
            p_file = st.file_uploader("Upload Product Photo from Device *", type=["jpg", "jpeg", "png", "webp"])
        p_desc = st.text_area("Product Description *")
        if st.form_submit_button("✅ Submit Product", type="primary", use_container_width=True):
            if not p_name or not p_desc or p_file is None:
                st.error("⚠️ Please enter Product Name, Description, and upload a Photo!")
            else:
                prod_id = f"PRD-{datetime.now().strftime('%H%M%S')}"
                encoded_img = process_uploaded_image(p_file)
                payload = {
                    "sheet": "Products",
                    "action": "add",
                    "row": [prod_id, st.session_state.seller_user, p_name, p_cat, p_old, p_price, p_stock, p_desc, encoded_img, "Pending", "Default"]
                }
                if post_live_data(payload):
                    st.success(f"🎉 **{p_name}** submitted! Admin will see it automatically in 4 seconds.")

# Auto-refreshing fragment for Products & Orders (Form typing won't be interrupted!)
@st.fragment(run_every=4)
def seller_live_sync():
    st.cache_data.clear()
    data_map = fetch_all_parallel(["Settings", "Products", "Orders"])
    settings_dict = {str(item["Key"]): str(item["Value"]) for item in data_map["Settings"] if "Key" in item}
    curr = settings_dict.get("currency", "Rs.")

    my_products = [p for p in data_map["Products"] if str(p.get("Seller")) == st.session_state.seller_user]
    my_orders = [o for o in data_map["Orders"] if str(o.get("Seller")) == st.session_state.seller_user]

    with t2:
        st.subheader(f"📦 Your Listed Products ({len(my_products)})")
        if len(my_products) == 0:
            st.info("You haven't added any products yet.")
        else:
            for p in reversed(my_products):
                col_i, col_d, col_s = st.columns([1.2, 4, 1.8])
                img_src = str(p.get("Image", ""))
                if img_src.startswith("data:image") or img_src.startswith("http"):
                    col_i.image(img_src, use_container_width=True)
                else:
                    col_i.write("🖼️ No Image")
                col_d.markdown(f"**{p.get('Name')}** ({p.get('Category')})")
                col_d.write(f"Price: **{curr} {p.get('Price')}** (Old: ~~{curr} {p.get('OldPrice')}~~) | Stock: {p.get('Stock')}")
                col_d.caption(p.get("Desc"))
                status = p.get("Status")
                if status == "Approved":
                    col_s.success("🟢 Live on Store")
                elif status == "Pending":
                    col_s.warning("🟡 Pending Check")
                else:
                    col_s.error("🔴 Rejected")
                st.divider()

    with t3:
        confirmed_orders = [o for o in my_orders if o.get("Status") == "Confirmed"]
        cod_pending_orders = [o for o in my_orders if o.get("Status") == "Pending"]
        if len(confirmed_orders) > 0:
            st.success(f"🔔 **NEW CONFIRMED ORDER:** {len(confirmed_orders)} Confirmed Order(s) ready for packing!")
        if len(cod_pending_orders) > 0:
            st.warning(f"📞 **ACTION REQUIRED (COD):** {len(cod_pending_orders)} Cash on Delivery Order(s) waiting for confirmation!")

        st.subheader(f"🚚 Orders Received ({len(my_orders)})")
        if len(my_orders) == 0:
            st.info("No orders received for your shop yet.")
        else:
            for o in reversed(my_orders):
                oc1, oc2, oc3 = st.columns([3, 3, 2])
                with oc1:
                    st.markdown(f"**Order ID:** `{o.get('OrderID')}`")
                    st.write(f"👤 **{o.get('CustomerName')}**")
                    st.write(f"📞 **{o.get('Phone')}** | 📍 {o.get('City')}, {o.get('Address')}")
                with oc2:
                    st.write(f"🛍️ **Items:** {o.get('Items')}")
                    st.write(f"💰 **Total:** {curr} {o.get('Total')}")
                    st.caption(f"💳 Payment: {o.get('Payment')} | 🕒 {o.get('Time')}")
                with oc3:
                    cur_status = str(o.get("Status", "Pending"))
                    if cur_status == "Pending":
                        st.warning("🟡 COD: Needs Confirmation")
                        if st.button("✅ Confirm COD Order", type="primary", key=f"conf_{o['_rowIndex']}", use_container_width=True):
                            post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": "Confirmed"})
                            st.rerun()
                        if st.button("❌ Cancel Order", key=f"canc_{o['_rowIndex']}", use_container_width=True):
                            post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": "Cancelled"})
                            st.rerun()
                    elif cur_status == "Confirmed":
                        st.success("🟢 Order Confirmed!")
                        if st.button("🚚 Mark Out for Delivery", type="primary", key=f"ship_{o['_rowIndex']}", use_container_width=True):
                            post_live_data({"sheet": "Orders", "action": "updateCell", "rowIndex": o["_rowIndex"], "colIndex": 9, "value": "Out for Delivery"})
                            st.rerun()
                    else:
                        st.info(f"Status: **{cur_status}**")
                st.divider()

seller_live_sync()
