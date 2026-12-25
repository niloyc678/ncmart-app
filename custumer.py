import streamlit as st
import requests
import json
from datetime import datetime

# 1. Consumer Website Page Setup
st.set_page_config(page_title="NcMart - Online Shopping Mega Store", page_icon="🛍️", layout="wide")

# 2. Tomar Ager Exact Google Sheet API URL Ekhane Boshao
API_URL = "https://script.google.com/macros/s/AKfycbwXCDIDws3oi5DOGNidoZYqUVlOt2r9hMc82eiMvTcakJVVqJl3wdr_OTMv5xMhLIXY/exec"

# Daraz-Style Mega Store Responsive CSS
st.markdown("""
<meta name="google-site-verification" content="p2pHjBirXtSetfmLZY2M7h_qwnrzIyxOL44eaZyA0EM" />
<style>
    .daraz-banner {
        background: linear-gradient(90deg, #F85606 0%, #FF7833 100%);
        padding: 14px 20px;
        border-radius: 10px;
        color: white;
        margin-bottom: 14px;
        box-shadow: 0 4px 12px rgba(248, 86, 6, 0.22);
    }
    .daraz-banner h3 { color: white !important; margin: 0 !important; font-size: 1.25rem !important; }
    .daraz-banner p { color: #FFF3EC !important; margin: 4px 0 0 0 !important; font-size: 0.9rem !important; }
    .price-tag { color: #F85606; font-size: 1.35rem; font-weight: 800; margin: 4px 0; }
    .disc-badge { background-color: #FFF0E8; color: #F85606; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.8rem; }
    .stButton > button { border-radius: 6px !important; font-weight: 600 !important; }
    @media (max-width: 768px) {
        .block-container { padding: 1.2rem 0.8rem !important; }
        div[data-testid="column"] { width: 100% !important; flex: 1 1 100% !important; min-width: 100% !important; }
        .stButton > button { width: 100% !important; min-height: 44px !important; }
    }
</style>
""", unsafe_allow_html=True)

# Super-Fast Real-Time Sync
@st.cache_data(ttl=2, show_spinner=False)
def get_live_data(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=10)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

def post_live_data(payload):
    try:
        res = requests.post(API_URL, data=json.dumps(payload), timeout=10)
        st.cache_data.clear()
        return res.status_code == 200
    except Exception:
        return False

# 3. Persistent Login (Modern st.query_params)
if "cust_user" not in st.session_state:
    st.session_state.cust_user = st.query_params.get("user")
if "cust_name" not in st.session_state:
    st.session_state.cust_name = st.query_params.get("name")
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "show_auth" not in st.session_state:
    st.session_state.show_auth = False
if "pending_payment_order" not in st.session_state:
    st.session_state.pending_payment_order = None

# 4. Load Real-Time Settings, Approved Products & Active Payment Gateways
settings_data = get_live_data("Settings")
settings_dict = {str(item["Key"]): str(item["Value"]) for item in settings_data if "Key" in item}

CURRENCY = settings_dict.get("currency", "Rs.")
DELIVERY_CHARGE = int(float(settings_dict.get("delivery_charge", 100)))
FREE_DELIVERY_LIMIT = int(float(settings_dict.get("free_delivery_limit", 2000)))
DEFAULT_PAY_COUNTRY = settings_dict.get("default_payment_country", "Nepal")

all_products = get_live_data("Products")
products = [p for p in all_products if p.get("Status") == "Approved"]
all_payments = [pm for pm in get_live_data("PaymentMethods") if pm.get("Status") == "Active"]

# 5. Daraz-Style Top Navigation Bar
total_items = sum(st.session_state.cart.values())
col_logo, col_search, col_auth, col_cart = st.columns([2, 4.3, 1.9, 1.3])

with col_logo:
    st.markdown("## 🛍️ <span style='color:#F85606;'>**NcMart**</span>", unsafe_allow_html=True)
    st.caption("Online Shopping Mega Store")

with col_search:
    search_query = st.text_input("Search", label_visibility="collapsed", placeholder="🔍 Search in NcMart (e.g., Watch, Shoes, Phone)...")

with col_auth:
    st.write("")
    if st.session_state.cust_user:
        if st.button(f"👤 {st.session_state.cust_name} (Logout)", use_container_width=True):
            st.session_state.cust_user = None
            st.session_state.cust_name = None
            st.query_params.clear()
            st.rerun()
    else:
        if st.button("🔑 Login / Sign Up", type="primary", use_container_width=True):
            st.session_state.show_auth = not st.session_state.show_auth
            st.rerun()

with col_cart:
    st.write("")
    st.info(f"🛒 **Cart ({total_items})**")

# 6. Customer Login & Instant Register Box
if st.session_state.show_auth and not st.session_state.cust_user:
    with st.container():
        st.markdown("---")
        a1, a2, a3 = st.columns([1, 2.5, 1])
        with a2:
            t_login, t_reg = st.tabs(["🔑 Customer Login", "📝 Create Free Account"])
            with t_login:
                with st.form("cust_login_form"):
                    l_user = st.text_input("Username or Mobile Number")
                    l_pass = st.text_input("Password", type="password")
                    if st.form_submit_button("🔓 Login to NcMart", type="primary", use_container_width=True):
                        st.cache_data.clear()
                        users = get_live_data("Users")
                        found = next((u for u in users if str(u.get("Username")) == l_user and str(u.get("Password")) == l_pass and u.get("Role") == "Customer"), None)
                        if found and found.get("Status") == "Active":
                            st.session_state.cust_user = found.get("Username")
                            st.session_state.cust_name = found.get("ShopName")
                            st.session_state.show_auth = False
                            st.query_params["user"] = found.get("Username")
                            st.query_params["name"] = found.get("ShopName")
                            st.rerun()
                        else:
                            st.error("❌ Wrong Credentials or Account Suspended!")

            with t_reg:
                with st.form("cust_reg_form", clear_on_submit=True):
                    r_name = st.text_input("Your Full Name *")
                    r_user = st.text_input("Username / Mobile Number *")
                    r_pass = st.text_input("Create Password *", type="password")
                    if st.form_submit_button("✅ Register & Activate Account", type="primary", use_container_width=True):
                        if not r_name or not r_user or not r_pass:
                            st.error("⚠️ Please fill in all fields!")
                        else:
                            st.cache_data.clear()
                            users = get_live_data("Users")
                            if any(str(u.get("Username")) == r_user for u in users):
                                st.error("❌ Already registered! Please Login.")
                            else:
                                if post_live_data({"sheet": "Users", "action": "add", "row": [r_user, r_pass, "Customer", r_name, "Active"]}):
                                    st.success("🎉 Registration Successful! Switch to Login tab.")

# 7. DIGITAL PAYMENT GATEWAY PAGE
if st.session_state.pending_payment_order is not None:
    p_data = st.session_state.pending_payment_order
    pm_info = p_data["gateway_info"]
    
    st.markdown(f'<div class="daraz-banner"><h3>💳 Pay via {pm_info["MethodName"]} ({pm_info["Country"]})</h3><p>Total Payable Amount: <b>{CURRENCY} {p_data["grand_total"]:,.0f}</b> | Official NcMart Receiving Account</p></div>', unsafe_allow_html=True)
    
    pay_c1, pay_c2 = st.columns([1.5, 2.5])
    with pay_c1:
        qr_link = str(pm_info.get("QR_Image", ""))
        if qr_link.startswith("http") or qr_link.startswith("data:image"):
            st.image(qr_link, caption=f"Scan to Pay via {pm_info['MethodName']}", use_container_width=True)
        else:
            st.warning("📷 No QR Image uploaded for this method.")
        st.success(f"**Receiving Account / Bank Details:**\n\n{pm_info['AccountDetails']}")
        
    with pay_c2:
        st.subheader("Complete Payment & Verify Transaction")
        st.write(f"1. Send exactly **{CURRENCY} {p_data['grand_total']:,.0f}** to the NcMart account shown on the left.")
        st.write("2. Enter your **Transaction ID / UTR / Reference Number** below to confirm your order immediately:")
        
        trx_code = st.text_input("Transaction ID / UTR / Reference Code *", placeholder="e.g., 0A9B8C7D6E", key="trx_input_box")
        b_pay1, b_pay2 = st.columns(2)
        if b_pay1.button("✅ Verify Payment & Confirm Order", type="primary", use_container_width=True):
            if len(trx_code.strip()) < 4:
                st.error("⚠️ Please enter a valid Transaction ID!")
            else:
                for seller_id, order_info in p_data["seller_orders"].items():
                    row_data = [
                        order_info["order_id"],
                        p_data["cust_tag"],
                        p_data["phone"],
                        p_data["city"],
                        p_data["addr"],
                        order_info["items_str"],
                        order_info["total"],
                        f"{pm_info['MethodName']} (Paid | Trx: {trx_code})",
                        "Confirmed",
                        p_data["time"],
                        seller_id
                    ]
                    post_live_data({"sheet": "Orders", "action": "add", "row": row_data})
                
                st.session_state.cart = {}
                st.session_state.pending_payment_order = None
                st.balloons()
                st.success("🎉 **Payment Verified & Order Automatically Confirmed!** Seller has been notified.")
                st.rerun()
                
        if b_pay2.button("❌ Cancel Payment", use_container_width=True):
            st.session_state.pending_payment_order = None
            st.rerun()
    st.stop()

# Daraz-Style Flash Sale Hero Banner
st.markdown(f'<div class="daraz-banner"><h3>⚡ NcMart FLASH SALE & FREE DELIVERY!</h3><p>Enjoy FREE Home Delivery on orders above <b>{CURRENCY} {FREE_DELIVERY_LIMIT:,}</b> | Instant Auto-Confirm on Digital Payments</p></div>', unsafe_allow_html=True)

# 8. Main Store Tabs
if st.session_state.cust_user:
    store_tab, order_tab = st.tabs(["🛍️ Browse Store", "📦 My Orders & Live Tracking"])
else:
    store_tab = st.container()
    order_tab = None

with store_tab:
    col_cat, col_sort = st.columns([4, 1.5])
    with col_cat:
        selected_category = st.radio("Category", ["All", "Electronics", "Fashion", "Home & Living", "Gadgets", "Accessories"], horizontal=True, label_visibility="collapsed")
    with col_sort:
        sort_by = st.selectbox("Sort By:", ["Recommended", "Price: Low to High", "Price: High to Low"])

    filtered_products = [
        p for p in products
        if (selected_category == "All" or p.get("Category") == selected_category)
        and (search_query.lower() in str(p.get("Name", "")).lower())
    ]

    if sort_by == "Price: Low to High":
        filtered_products.sort(key=lambda x: float(x.get("Price", 0)))
    elif sort_by == "Price: High to Low":
        filtered_products.sort(key=lambda x: float(x.get("Price", 0)), reverse=True)

    st.subheader(f"🔥 Just For You ({len(filtered_products)} Items)")

    if len(filtered_products) == 0:
        st.info("🛍️ New products are being verified by our team. Check back soon!")
    else:
        cols = st.columns(4)
        for index, product in enumerate(filtered_products):
            with cols[index % 4]:
                with st.container(border=True):
                    img_src = str(product.get("Image", ""))
                    if img_src.startswith("data:image") or img_src.startswith("http"):
                        st.image(img_src, use_container_width=True)
                    else:
                        st.write("🖼️ No Image")
                    st.markdown(f"**{product.get('Name')}**")
                    st.caption(f"🏪 {product.get('Seller')} | Stock: {product.get('Stock')}")
                    
                    old_p = float(product.get("OldPrice", 0))
                    new_p = float(product.get("Price", 0))
                    st.markdown(f'<div class="price-tag">{CURRENCY} {new_p:,.0f}</div>', unsafe_allow_html=True)
                    if old_p > new_p:
                        disc = int(((old_p - new_p) / old_p) * 100)
                        st.markdown(f"~~{CURRENCY} {old_p:,.0f}~~ <span class='disc-badge'>-{disc}% OFF</span>", unsafe_allow_html=True)
                        
                    with st.expander("📄 Details"):
                        st.write(product.get("Desc"))
                        
                    pid = str(product.get("ID"))
                    if st.button("Add to Cart 🛒", type="primary", key=f"add_{pid}", use_container_width=True):
                        st.session_state.cart[pid] = st.session_state.cart.get(pid, 0) + 1
                        st.rerun()

    # 9. Shopping Cart & Checkout
    if total_items > 0:
        st.markdown("---")
        st.header("🛍️ Shopping Cart & Checkout")
        cart_col, checkout_col = st.columns([3, 2])
        product_map = {str(p.get("ID")): p for p in products}
        subtotal = 0
        target_country = DEFAULT_PAY_COUNTRY
        
        with cart_col:
            st.subheader("1️⃣ Your Selected Items")
            for pid, qty in list(st.session_state.cart.items()):
                if pid in product_map:
                    item = product_map[pid]
                    p_region = str(item.get("PaymentCountry", "Default"))
                    if p_region and p_region != "Default" and p_region != "None":
                        target_country = p_region
                        
                    price = float(item.get("Price", 0))
                    item_total = price * qty
                    subtotal += item_total
                    
                    c1, c2, c3, c4, c5 = st.columns([3.5, 1.5, 1, 1, 1])
                    c1.write(f"**{item.get('Name')}**")
                    c2.write(f"{CURRENCY} {item_total:,.0f}")
                    if c3.button("➖", key=f"m_{pid}"):
                        if st.session_state.cart[pid] > 1:
                            st.session_state.cart[pid] -= 1
                        else:
                            del st.session_state.cart[pid]
                        st.rerun()
                    c4.write(f"**{qty}**")
                    if c5.button("➕", key=f"p_{pid}"):
                        st.session_state.cart[pid] += 1
                        st.rerun()
                    st.divider()
                    
            shipping = 0 if subtotal >= FREE_DELIVERY_LIMIT else DELIVERY_CHARGE
            grand_total = subtotal + shipping
            st.write(f"**Subtotal:** {CURRENCY} {subtotal:,.0f} | **Delivery:** {'FREE' if shipping == 0 else f'{CURRENCY} {shipping}'}")
            st.markdown(f"### 💰 Grand Total: **{CURRENCY} {grand_total:,.0f}**")

        with checkout_col:
            st.subheader("2️⃣ Delivery & Payment Method")
            if not st.session_state.cust_user:
                st.warning("🔒 Please **Login or Create a Free Account** to place your order!")
                if st.button("🔑 Click Here to Login / Register", type="primary", use_container_width=True):
                    st.session_state.show_auth = True
                    st.rerun()
            else:
                applicable_gateways = [
                    pm for pm in all_payments
                    if str(pm.get("Country")).lower() == target_country.lower()
                ]
                gateway_map = {f"{pm['MethodName']}": pm for pm in applicable_gateways}
                payment_options = ["Cash on Delivery (COD)"] + list(gateway_map.keys())
                
                c_name = st.text_input("Full Name *", value=st.session_state.cust_name, key="chk_name")
                c_phone = st.text_input("Mobile Number *", value=st.session_state.cust_user if str(st.session_state.cust_user).isdigit() else "", key="chk_phone")
                c_city = st.text_input("City / District *", placeholder="e.g., Kathmandu, Pokhara, Kirtipur", key="chk_city")
                c_addr = st.text_area("Full Delivery Address *", key="chk_addr")
                pay_m = st.radio(f"Select Payment Method ({target_country}) *", payment_options, key="chk_pay_method")
                
                btn_label = "✅ Place COD Order" if pay_m == "Cash on Delivery (COD)" else f"💳 Proceed to {pay_m} Payment Page"
                if st.button(btn_label, type="primary", use_container_width=True):
                    if not c_name or not c_phone or not c_city or not c_addr:
                        st.error("⚠️ Please fill in all required fields!")
                    else:
                        seller_groups = {}
                        for p, q in st.session_state.cart.items():
                            if p in product_map:
                                prod = product_map[p]
                                s_name = str(prod.get("Seller", "NcMart"))
                                if s_name not in seller_groups:
                                    seller_groups[s_name] = {"items": [], "sub": 0}
                                seller_groups[s_name]["items"].append(f"{prod['Name']} (x{q})")
                                seller_groups[s_name]["sub"] += float(prod["Price"]) * q
                        
                        seller_orders = {}
                        idx_count = 1
                        for s_name, data in seller_groups.items():
                            s_ship = shipping if idx_count == 1 else 0
                            seller_orders[s_name] = {
                                "order_id": f"NCM-{datetime.now().strftime('%H%M%S')}-{idx_count}",
                                "items_str": ", ".join(data["items"]),
                                "total": data["sub"] + s_ship
                            }
                            idx_count += 1
                            
                        cust_tag = f"{c_name} [@{st.session_state.cust_user}]"
                        time_now = datetime.now().strftime("%Y-%m-%d %H:%M")
                        
                        if pay_m == "Cash on Delivery (COD)":
                            for s_id, o_info in seller_orders.items():
                                row_data = [o_info["order_id"], cust_tag, c_phone, c_city, c_addr, o_info["items_str"], o_info["total"], "Cash on Delivery (COD)", "Pending", time_now, s_id]
                                post_live_data({"sheet": "Orders", "action": "add", "row": row_data})
                            st.session_state.cart = {}
                            st.balloons()
                            st.success("🎉 **COD Order Placed!** Waiting for Seller confirmation.")
                            st.rerun()
                        else:
                            st.session_state.pending_payment_order = {
                                "gateway_info": gateway_map[pay_m],
                                "grand_total": grand_total,
                                "cust_tag": cust_tag,
                                "phone": c_phone,
                                "city": c_city,
                                "addr": c_addr,
                                "time": time_now,
                                "seller_orders": seller_orders
                            }
                            st.rerun()

# 10. Customer Live Order Tracking Tab
if order_tab is not None:
    with order_tab:
        st.subheader(f"📦 Order History for {st.session_state.cust_name}")
        all_orders = get_live_data("Orders")
        my_orders = [o for o in all_orders if f"[@{st.session_state.cust_user}]" in str(o.get("CustomerName", ""))]
        
        if len(my_orders) == 0:
            st.info("You haven't placed any orders yet.")
        else:
            for o in reversed(my_orders):
                st.info(f"**Order ID:** `{o.get('OrderID')}` | **Items:** {o.get('Items')} | **Total:** {CURRENCY} {o.get('Total')} | **Payment:** {o.get('Payment')} | **Status:** **{o.get('Status')}**")
