import streamlit as st
import requests
import json
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

# 1. Consumer Website Page Setup
st.set_page_config(page_title="NcMart - Online Shopping Mega Store", page_icon="🛍️", layout="wide")

# 2. Tomar Exact Google Sheet API URL Ekhane Boshao
API_URL = "https://script.google.com/macros/s/AKfycbwXCDIDws3oi5DOGNidoZYqUVlOt2r9hMc82eiMvTcakJVVqJl3wdr_OTMv5xMhLIXY/exec"

# Daraz Pro HTML/CSS Design
st.markdown("""
<meta name="google-site-verification" content="jAL36Tff4UQJWZK_f2QV3fj5Fj3aaYgAgosmMs9HzDo" />
<style>
    .daraz-banner {
        background: linear-gradient(90deg, #F85606 0%, #FF6B1A 100%);
        padding: 15px 22px;
        border-radius: 10px;
        color: white;
        margin-bottom: 14px;
        box-shadow: 0 4px 12px rgba(248, 86, 6, 0.25);
    }
    .daraz-banner h3 { color: white !important; margin: 0 !important; font-size: 1.25rem !important; }
    .daraz-banner p { color: #FFF3EC !important; margin: 4px 0 0 0 !important; font-size: 0.9rem !important; }
    .price-tag { color: #F85606; font-size: 1.35rem; font-weight: 800; margin: 4px 0; }
    .disc-badge { background-color: #FFF0E8; color: #F85606; padding: 2px 6px; border-radius: 4px; font-weight: 700; font-size: 0.8rem; }
    .stButton > button { border-radius: 6px !important; font-weight: 600 !important; padding: 0.35rem 0.5rem !important; }
    @media (max-width: 768px) {
        .block-container { padding: 1rem 0.7rem !important; }
        div[data-testid="column"] { width: 100% !important; flex: 1 1 100% !important; min-width: 100% !important; }
        .stButton > button { width: 100% !important; min-height: 44px !important; }
    }
</style>
""", unsafe_allow_html=True)

# 100ms Instant Cache
@st.cache_data(ttl=60, show_spinner=False)
def fetch_sheet(sheet_name):
    try:
        res = requests.get(f"{API_URL}?sheet={sheet_name}", timeout=8)
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return []

def fetch_sheet_fresh(sheet_name):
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

# Auto-deduct stock from Google Sheet Products tab (Column 7 = Stock)
def deduct_product_stocks(ordered_items_dict):
    fresh_products = fetch_sheet_fresh("Products")
    fresh_map = {str(p.get("ID")): p for p in fresh_products}
    for pid, bought_qty in ordered_items_dict.items():
        if pid in fresh_map:
            prod = fresh_map[pid]
            cur_stock = int(float(prod.get("Stock", 0)))
            new_stock = max(0, cur_stock - int(bought_qty))
            post_live_data({
                "sheet": "Products",
                "action": "updateCell",
                "rowIndex": prod["_rowIndex"],
                "colIndex": 7,
                "value": str(new_stock)
            })

# 3. Persistent Login & State
if "cust_user" not in st.session_state:
    st.session_state.cust_user = st.query_params.get("user")
if "cust_name" not in st.session_state:
    st.session_state.cust_name = st.query_params.get("name")
if "cart" not in st.session_state:
    st.session_state.cart = {}
if "direct_order_item" not in st.session_state:
    st.session_state.direct_order_item = None
if "show_auth" not in st.session_state:
    st.session_state.show_auth = False
if "pending_payment_order" not in st.session_state:
    st.session_state.pending_payment_order = None

# 4. Parallel Load Store Data
data_map = fetch_all_parallel(["Settings", "Products", "PaymentMethods"])
settings_dict = {str(item["Key"]): str(item["Value"]) for item in data_map["Settings"] if "Key" in item}

CURRENCY = settings_dict.get("currency", "Rs.")
DELIVERY_CHARGE = int(float(settings_dict.get("delivery_charge", 100)))
FREE_DELIVERY_LIMIT = int(float(settings_dict.get("free_delivery_limit", 2000)))
DEFAULT_PAY_COUNTRY = settings_dict.get("default_payment_country", "Nepal")

products = [p for p in data_map["Products"] if p.get("Status") == "Approved"]
product_map = {str(p.get("ID")): p for p in products}
all_payments = [pm for pm in data_map["PaymentMethods"] if pm.get("Status") == "Active"]

# --- SAME-PAGE POP-UP MODAL WINDOW FOR CART & DIRECT ORDER ---
@st.dialog("🛍️ NcMart Checkout & Order Window", width="large")
def open_checkout_modal(mode="cart"):
    if mode == "direct" and st.session_state.direct_order_item:
        d_pid = st.session_state.direct_order_item["pid"]
        d_qty = st.session_state.direct_order_item["qty"]
        active_items = {d_pid: d_qty} if d_pid in product_map else {}
        st.caption("⚡ Express Direct Order (Item not added to your saved cart)")
    else:
        active_items = st.session_state.cart
        st.caption("🛒 Your Shopping Cart Items")

    if len(active_items) == 0:
        st.info("Your cart is empty! Add products from the store first.")
        return

    c_left, c_right = st.columns([1.3, 1.2])
    subtotal = 0
    target_country = DEFAULT_PAY_COUNTRY

    with c_left:
        st.markdown("#### 1️⃣ Selected Items")
        for pid, qty in list(active_items.items()):
            if pid in product_map:
                item = product_map[pid]
                max_stock = int(float(item.get("Stock", 0)))
                p_region = str(item.get("PaymentCountry", "Default"))
                if p_region and p_region != "Default" and p_region != "None":
                    target_country = p_region
                price = float(item.get("Price", 0))
                item_total = price * qty
                subtotal += item_total

                r1, r2, r3, r4, r5 = st.columns([3.2, 1.8, 0.9, 0.8, 0.9])
                r1.write(f"**{item.get('Name')}**")
                r2.write(f"{CURRENCY} {item_total:,.0f}")
                if r3.button("➖", key=f"dlg_m_{mode}_{pid}"):
                    if mode == "direct":
                        if st.session_state.direct_order_item["qty"] > 1:
                            st.session_state.direct_order_item["qty"] -= 1
                        else:
                            st.session_state.direct_order_item = None
                    else:
                        if st.session_state.cart[pid] > 1:
                            st.session_state.cart[pid] -= 1
                        else:
                            del st.session_state.cart[pid]
                    st.rerun()
                r4.write(f"**{qty}**")
                if r5.button("➕", key=f"dlg_p_{mode}_{pid}", disabled=(qty >= max_stock)):
                    if mode == "direct":
                        st.session_state.direct_order_item["qty"] += 1
                    else:
                        st.session_state.cart[pid] += 1
                    st.rerun()
                st.divider()

        shipping = 0 if subtotal >= FREE_DELIVERY_LIMIT else DELIVERY_CHARGE
        grand_total = subtotal + shipping
        st.write(f"**Subtotal:** {CURRENCY} {subtotal:,.0f} | **Delivery:** {'FREE' if shipping == 0 else f'{CURRENCY} {shipping}'}")
        st.markdown(f"### 💰 Total: **{CURRENCY} {grand_total:,.0f}**")

    with c_right:
        st.markdown("#### 2️⃣ Delivery & Payment")
        if not st.session_state.cust_user:
            st.warning("🔒 Please **Login or Create a Free Account** to place your order!")
            if st.button("🔑 Login / Register Now", type="primary", use_container_width=True, key=f"dlg_login_{mode}"):
                st.session_state.show_auth = True
                st.rerun()
        else:
            applicable_gateways = [pm for pm in all_payments if str(pm.get("Country")).lower() == target_country.lower()]
            gateway_map = {f"{pm['MethodName']}": pm for pm in applicable_gateways}
            payment_options = ["Cash on Delivery (COD)"] + list(gateway_map.keys())

            c_name = st.text_input("Full Name *", value=st.session_state.cust_name, key=f"dlg_name_{mode}")
            c_phone = st.text_input("Mobile Number *", value=st.session_state.cust_user if str(st.session_state.cust_user).isdigit() else "", key=f"dlg_phone_{mode}")
            c_city = st.text_input("City / District *", placeholder="e.g., Kathmandu, Kirtipur", key=f"dlg_city_{mode}")
            c_addr = st.text_area("Full Delivery Address *", height=70, key=f"dlg_addr_{mode}")
            pay_m = st.radio(f"Payment Method ({target_country}) *", payment_options, key=f"dlg_pay_{mode}")

            btn_label = "✅ Place COD Order" if pay_m == "Cash on Delivery (COD)" else f"💳 Proceed to {pay_m}"
            if st.button(btn_label, type="primary", use_container_width=True, key=f"dlg_submit_{mode}"):
                if not c_name or not c_phone or not c_city or not c_addr:
                    st.error("⚠️ Please fill in all required fields!")
                else:
                    seller_groups = {}
                    ordered_qty_snapshot = dict(active_items)
                    for p, q in ordered_qty_snapshot.items():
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
                        deduct_product_stocks(ordered_qty_snapshot)
                        if mode == "direct":
                            st.session_state.direct_order_item = None
                        else:
                            st.session_state.cart = {}
                        st.balloons()
                        st.success("🎉 **COD Order Placed & Stock Updated!** Waiting for Seller confirmation.")
                        time.sleep(1.5)
                        st.rerun()
                    else:
                        st.session_state.pending_payment_order = {
                            "gateway_info": gateway_map[pay_m],
                            "grand_total": float(grand_total),
                            "paid_so_far": 0.0,
                            "verified_trxs": [],
                            "pay_alert_msg": "",
                            "pay_alert_type": "",
                            "cust_tag": cust_tag,
                            "phone": c_phone, "city": c_city, "addr": c_addr, "time": time_now,
                            "seller_orders": seller_orders,
                            "mode": mode, "ordered_qty": ordered_qty_snapshot
                        }
                        st.rerun()

# 5. Top Navigation Bar
total_items = sum(st.session_state.cart.values())
col_logo, col_search, col_auth, col_cart, col_ref = st.columns([2, 3.8, 1.8, 1.4, 0.6])

with col_logo:
    st.markdown("## 🛍️ <span style='color:#F85606;'>**NcMart**</span>", unsafe_allow_html=True)
    st.caption("Online Shopping Mega Store")

with col_search:
    search_query = st.text_input("Search", label_visibility="collapsed", placeholder="🔍 Search in NcMart (Watch, Shoes, Phone)...")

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
    if st.button(f"🛒 Cart ({total_items})", type="primary" if total_items > 0 else "secondary", use_container_width=True):
        open_checkout_modal("cart")

with col_ref:
    st.write("")
    if st.button("🔄", help="Refresh store"):
        st.cache_data.clear()
        st.rerun()

# 6. Customer Login & Instant Register Box
if st.session_state.show_auth and not st.session_state.cust_user:
    with st.container(border=True):
        a1, a2, a3 = st.columns([1, 2.5, 1])
        with a2:
            t_login, t_reg = st.tabs(["🔑 Customer Login", "📝 Create Free Account"])
            with t_login:
                with st.form("cust_login_form"):
                    l_user = st.text_input("Username or Mobile Number")
                    l_pass = st.text_input("Password", type="password")
                    if st.form_submit_button("🔓 Login to NcMart", type="primary", use_container_width=True):
                        st.cache_data.clear()
                        users = fetch_sheet("Users")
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
                            users = fetch_sheet("Users")
                            if any(str(u.get("Username")) == r_user for u in users):
                                st.error("❌ Already registered! Please Login.")
                            else:
                                if post_live_data({"sheet": "Users", "action": "add", "row": [r_user, r_pass, "Customer", r_name, "Active"]}):
                                    st.success("🎉 Registration Successful! Switch to Login tab.")

# 7. DIGITAL PAYMENT GATEWAY PAGE (EXACT AMOUNT MATCH, PARTIAL DUE BOX & OVERPAYMENT BLOCK)
if st.session_state.pending_payment_order is not None:
    p_data = st.session_state.pending_payment_order
    pm_info = p_data["gateway_info"]
    paid_so_far = float(p_data.get("paid_so_far", 0.0))
    remaining_due = float(p_data["grand_total"]) - paid_so_far

    st.markdown(f'<div class="daraz-banner"><h3>💳 Pay via {pm_info["MethodName"]} ({pm_info["Country"]})</h3><p>Order Total: <b>{CURRENCY} {p_data["grand_total"]:,.0f}</b> | Paid: <b>{CURRENCY} {paid_so_far:,.0f}</b> | Remaining Due: <b>{CURRENCY} {remaining_due:,.0f}</b></p></div>', unsafe_allow_html=True)

    # Show persistent alert if previous payment was partial or overpaid
    if p_data.get("pay_alert_msg"):
        if p_data.get("pay_alert_type") == "partial":
            st.warning(p_data["pay_alert_msg"])
        elif p_data.get("pay_alert_type") == "overpaid":
            st.error(p_data["pay_alert_msg"])

    pay_c1, pay_c2 = st.columns([1.5, 2.5])
    with pay_c1:
        qr_link = str(pm_info.get("QR_Image", ""))
        if qr_link.startswith("http") or qr_link.startswith("data:image"):
            st.image(qr_link, caption=f"Scan to Pay via {pm_info['MethodName']}", use_container_width=True)
        else:
            st.warning("📷 No QR Image uploaded for this method.")
        st.success(f"**Receiving Account / Bank Details:**\n\n{pm_info['AccountDetails']}")
        if len(p_data.get("verified_trxs", [])) > 0:
            st.info(f"✅ **Verified Trx so far:** {', '.join(p_data['verified_trxs'])}")

    with pay_c2:
        if paid_so_far > 0:
            st.subheader(f"Pay Remaining Due: {CURRENCY} {remaining_due:,.0f}")
            st.write(f"1. Send the remaining **{CURRENCY} {remaining_due:,.0f}** to the NcMart account shown on the left.")
            st.write(f"2. Enter the **New Transaction ID** for **{CURRENCY} {remaining_due:,.0f}** below:")
        else:
            st.subheader("Complete Payment & Verify Transaction")
            st.write(f"1. Send exactly **{CURRENCY} {remaining_due:,.0f}** to the NcMart account shown on the left.")
            st.write("2. Enter your **Transaction ID / UTR / Reference Number** below (Verification takes **3 to 5 minutes**):")

        trx_code = st.text_input(
            f"Enter Trx ID for {CURRENCY} {remaining_due:,.0f} *",
            placeholder="e.g., 0A9B8C7D6E",
            key=f"trx_input_box_{len(p_data.get('verified_trxs', []))}"
        )
        b_pay1, b_pay2 = st.columns(2)
        
        if b_pay1.button("✅ Verify Payment & Confirm Order", type="primary", use_container_width=True):
            clean_input = trx_code.strip().upper()
            if len(clean_input) < 4:
                st.error("⚠️ Please enter a valid Transaction ID!")
            else:
                status_box = st.empty()
                prog_bar = st.progress(0)
                matched_row = None
                max_wait_sec = 300  # 5 minutes
                check_interval = 10 # Check every 10 seconds
                
                for elapsed in range(0, max_wait_sec + 1, check_interval):
                    rem_sec = max_wait_sec - elapsed
                    mins, secs = divmod(rem_sec, 60)
                    status_box.warning(f"⏳ **Verifying Transaction `{clean_input}` with NcMart HQ...** Please wait **3 to 5 minutes** while we confirm your SMS receipt. (**{mins:02d}:{secs:02d}** remaining)")
                    prog_bar.progress(min(int((elapsed / max_wait_sec) * 100), 100))
                    
                    all_trx = fetch_sheet_fresh("Transactions")
                    for tx in all_trx:
                        db_trx = str(tx.get("TrxID", "")).strip().upper()
                        db_status = str(tx.get("Status", "")).strip()
                        if db_trx == clean_input and db_status == "Unused":
                            matched_row = tx
                            break
                    
                    if matched_row is not None:
                        break
                    if elapsed < max_wait_sec:
                        time.sleep(check_interval)
                
                prog_bar.empty()
                if matched_row is not None:
                    raw_amt = str(matched_row.get("Amount", "0")).strip()
                    db_amt = float(raw_amt) if raw_amt.replace('.', '', 1).isdigit() else 0.0
                    # If Master saved 0 (Any), treat as exact remaining due
                    actual_paid = remaining_due if db_amt == 0 else db_amt

                    # CASE A: OVERPAYMENT (Paid > Remaining Due)
                    if actual_paid > remaining_due + 0.01:
                        p_data["pay_alert_msg"] = f"❌ Your Trx amount ({CURRENCY} {actual_paid:,.0f}) does not match the payable amount ({CURRENCY} {remaining_due:,.0f}). Please contact Customer Care!"
                        p_data["pay_alert_type"] = "overpaid"
                        st.session_state.pending_payment_order = p_data
                        st.rerun()

                    # CASE B: PARTIAL PAYMENT (Paid < Remaining Due)
                    elif actual_paid < remaining_due - 0.01:
                        first_order_id = list(p_data["seller_orders"].values())[0]["order_id"]
                        # Mark this partial Trx ID as Used
                        post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 4, "value": "Used"})
                        post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 5, "value": f"{first_order_id} (Partial)"})
                        
                        new_paid_total = paid_so_far + actual_paid
                        new_due = float(p_data["grand_total"]) - new_paid_total
                        p_data["paid_so_far"] = new_paid_total
                        p_data["verified_trxs"].append(f"{clean_input} ({CURRENCY} {actual_paid:,.0f})")
                        p_data["pay_alert_msg"] = f"⚠️ You paid {CURRENCY} {new_paid_total:,.0f}. Remaining due is {CURRENCY} {new_due:,.0f}. Please pay the remaining {CURRENCY} {new_due:,.0f} and enter the new Trx ID below!"
                        p_data["pay_alert_type"] = "partial"
                        st.session_state.pending_payment_order = p_data
                        st.rerun()

                    # CASE C: EXACT PAYMENT MATCH (Paid == Remaining Due)
                    else:
                        first_order_id = list(p_data["seller_orders"].values())[0]["order_id"]
                        post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 4, "value": "Used"})
                        post_live_data({"sheet": "Transactions", "action": "updateCell", "rowIndex": matched_row["_rowIndex"], "colIndex": 5, "value": first_order_id})
                        
                        all_trxs_list = p_data.get("verified_trxs", []) + [f"{clean_input} ({CURRENCY} {actual_paid:,.0f})"]
                        trx_summary = " + ".join(all_trxs_list)
                        
                        for seller_id, order_info in p_data["seller_orders"].items():
                            row_data = [
                                order_info["order_id"], p_data["cust_tag"], p_data["phone"], p_data["city"], p_data["addr"],
                                order_info["items_str"], order_info["total"], f"{pm_info['MethodName']} (Paid | Trx: {trx_summary})",
                                "Confirmed", p_data["time"], seller_id
                            ]
                            post_live_data({"sheet": "Orders", "action": "add", "row": row_data})
                        
                        deduct_product_stocks(p_data.get("ordered_qty", {}))
                        
                        if p_data.get("mode") == "direct":
                            st.session_state.direct_order_item = None
                        else:
                            st.session_state.cart = {}
                        st.session_state.pending_payment_order = None
                        st.balloons()
                        st.success("🎉 **Full Payment Verified, Order Confirmed & Stock Updated!** Seller has been notified.")
                        time.sleep(2)
                        st.rerun()
                else:
                    status_box.error(f"❌ **Invalid Trx ID (`{clean_input}`) or Verification Timeout!** No matching payment found within 5 minutes.")
                    
        if b_pay2.button("❌ Cancel Payment", use_container_width=True):
            st.session_state.pending_payment_order = None
            st.rerun()
    st.stop()

# Daraz-Style Flash Sale Hero Banner
st.markdown(f'<div class="daraz-banner"><h3>⚡ NcMart FLASH SALE & FREE DELIVERY!</h3><p>Enjoy FREE Home Delivery on orders above <b>{CURRENCY} {FREE_DELIVERY_LIMIT:,}</b> | Click <b>⚡ Order Now</b> for instant checkout</p></div>', unsafe_allow_html=True)

# 8. Main Store Tabs
if st.session_state.cust_user:
    store_tab, order_tab = st.tabs(["🛍️ Browse Store", "📦 My Orders"])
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
                    
                    avail_stock = int(float(product.get("Stock", 0)))
                    if avail_stock > 0:
                        st.caption(f"🏪 {product.get('Seller')} | Stock: **{avail_stock}**")
                    else:
                        st.caption(f"🏪 {product.get('Seller')} | **🚫 Out of Stock**")
                        
                    old_p = float(product.get("OldPrice", 0))
                    new_p = float(product.get("Price", 0))
                    st.markdown(f'<div class="price-tag">{CURRENCY} {new_p:,.0f}</div>', unsafe_allow_html=True)
                    if old_p > new_p:
                        disc = int(((old_p - new_p) / old_p) * 100)
                        st.markdown(f"~~{CURRENCY} {old_p:,.0f}~~ <span class='disc-badge'>-{disc}% OFF</span>", unsafe_allow_html=True)
                    with st.expander("📄 Details"):
                        st.write(product.get("Desc"))
                    
                    pid = str(product.get("ID"))
                    cur_in_cart = st.session_state.cart.get(pid, 0)
                    
                    if avail_stock <= 0:
                        st.button("🚫 Out of Stock", disabled=True, key=f"oos_{pid}", use_container_width=True)
                    else:
                        b_cart, b_now = st.columns(2)
                        with b_cart:
                            if st.button("🛒 Cart", key=f"add_{pid}", disabled=(cur_in_cart >= avail_stock), use_container_width=True):
                                st.session_state.cart[pid] = cur_in_cart + 1
                                st.rerun()
                        with b_now:
                            if st.button("⚡ Order Now", type="primary", key=f"now_{pid}", use_container_width=True):
                                st.session_state.direct_order_item = {"pid": pid, "qty": 1}
                                open_checkout_modal("direct")

# 9. Customer Order Tracking Tab
if order_tab is not None:
    with order_tab:
        st.subheader(f"📦 Order History for {st.session_state.cust_name}")
        all_orders = fetch_sheet("Orders")
        my_orders = [o for o in all_orders if f"[@{st.session_state.cust_user}]" in str(o.get("CustomerName", ""))]
        if len(my_orders) == 0:
            st.info("You haven't placed any orders yet.")
        else:
            for o in reversed(my_orders):
                st.info(f"**Order ID:** `{o.get('OrderID')}` | **Items:** {o.get('Items')} | **Total:** {CURRENCY} {o.get('Total')} | **Payment:** {o.get('Payment')} | **Status:** **{o.get('Status')}**")
