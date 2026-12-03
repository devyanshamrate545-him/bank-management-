import json
import os
import random
import string

import streamlit as st

DB_FILE = "data.json"

st.set_page_config(page_title="Bank Management System", page_icon="🏦", layout="centered")


# ---------------------------------------------------------------- backend
def load_data():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r") as fs:
                return json.load(fs)
        except (json.JSONDecodeError, OSError):
            st.warning("Could not read data.json. Starting empty.")
    return []


def save_data(data):
    with open(DB_FILE, "w") as fs:
        json.dump(data, fs, indent=2)


def generate_accountno(data):
    existing = {u["accountNo."] for u in data}
    while True:
        chars = (
            random.choices(string.digits, k=3)
            + random.choices(string.ascii_letters, k=2)
            + random.choices("!@#$%^&*()", k=2)
        )
        random.shuffle(chars)
        acc = "".join(chars)
        if acc not in existing:
            return acc


def find_user(data, account_no, pin):
    pin = str(pin).strip()
    if not pin.isdigit():
        return None
    for u in data:
        if u["accountNo."] == account_no.strip() and u["pin"] == int(pin):
            return u
    return None


def to_int(value):
    try:
        return int(str(value).strip())
    except ValueError:
        return None


# ---------------------------------------------------------------- UI
st.title("🏦 Bank Management System")

data = load_data()
st.caption(f"{len(data)} account(s) on file")

tabs = st.tabs(["Create", "Deposit", "Withdraw", "Details", "Update", "Delete"])

# ---- Create
with tabs[0]:
    with st.form("create_form", clear_on_submit=False):
        name = st.text_input("Name")
        age = st.number_input("Age", min_value=0, max_value=120, value=18, step=1)
        contact = st.text_input("Contact number")
        email = st.text_input("Email ID")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create account", use_container_width=True)

    if submitted:
        contact_i = to_int(contact)
        if not name.strip() or not email.strip():
            st.error("Name and email are required.")
        elif contact_i is None:
            st.error("Contact must be a number.")
        elif age < 18:
            st.error("Bank account cannot be created (must be 18 or older).")
        elif not (pin.isdigit() and len(pin) == 4):
            st.error("PIN must be exactly 4 digits.")
        else:
            info = {
                "name": name.strip(),
                "age": int(age),
                "contact": contact_i,
                "email": email.strip(),
                "pin": int(pin),
                "accountNo.": generate_accountno(data),
                "balance": 0,
            }
            data.append(info)
            save_data(data)
            st.success("Bank account created successfully!")
            st.info(f"Save your account number: **{info['accountNo.']}**")
            st.json(info)

# ---- Deposit
with tabs[1]:
    st.caption("Maximum deposit per transaction: 10,000")
    with st.form("deposit_form"):
        acc = st.text_input("Account number", key="dep_acc")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4, key="dep_pin")
        amount = st.number_input("Amount", min_value=0, step=100, key="dep_amt")
        ok = st.form_submit_button("Deposit", use_container_width=True)
    if ok:
        user = find_user(data, acc, pin)
        if not user:
            st.error("No such user exists.")
        elif amount <= 0:
            st.error("Amount must be greater than zero.")
        elif amount > 10000:
            st.error("Sorry, too big an amount (max 10,000).")
        else:
            user["balance"] += int(amount)
            save_data(data)
            st.success(f"Money deposited successfully. New balance: {user['balance']}")

# ---- Withdraw
with tabs[2]:
    with st.form("withdraw_form"):
        acc = st.text_input("Account number", key="wd_acc")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4, key="wd_pin")
        amount = st.number_input("Amount", min_value=0, step=100, key="wd_amt")
        ok = st.form_submit_button("Withdraw", use_container_width=True)
    if ok:
        user = find_user(data, acc, pin)
        if not user:
            st.error("No such user exists.")
        elif amount <= 0:
            st.error("Amount must be greater than zero.")
        elif user["balance"] < amount:
            st.error("Insufficient funds...")
        else:
            user["balance"] -= int(amount)
            save_data(data)
            st.success(f"Money withdrawn successfully. New balance: {user['balance']}")

# ---- Details
with tabs[3]:
    with st.form("details_form"):
        acc = st.text_input("Account number", key="det_acc")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4, key="det_pin")
        ok = st.form_submit_button("Show details", use_container_width=True)
    if ok:
        user = find_user(data, acc, pin)
        if not user:
            st.error("No such user exists.")
        else:
            c1, c2 = st.columns(2)
            c1.metric("Balance", user["balance"])
            c2.metric("Account No.", user["accountNo."])
            st.table({
                "Field": ["Name", "Age", "Contact", "Email"],
                "Value": [user["name"], user["age"], user["contact"], user["email"]],
            })

# ---- Update
with tabs[4]:
    st.caption("Leave a field empty to keep it unchanged. Account number and balance can't be edited.")
    with st.form("update_form"):
        acc = st.text_input("Account number", key="up_acc")
        pin = st.text_input("Current 4-digit PIN", type="password", max_chars=4, key="up_pin")
        st.divider()
        new_name = st.text_input("New name")
        new_age = st.text_input("New age")
        new_contact = st.text_input("New contact")
        new_email = st.text_input("New email")
        new_pin = st.text_input("New PIN", type="password", max_chars=4)
        ok = st.form_submit_button("Update details", use_container_width=True)
    if ok:
        user = find_user(data, acc, pin)
        if not user:
            st.error("No such user exists.")
        else:
            changes, error = {}, None
            if new_name.strip():
                changes["name"] = new_name.strip()
            if new_email.strip():
                changes["email"] = new_email.strip()
            for key, raw in [("age", new_age), ("contact", new_contact)]:
                if raw.strip():
                    val = to_int(raw)
                    if val is None:
                        error = f"{key.capitalize()} must be a number."
                    else:
                        changes[key] = val
            if "age" in changes and changes["age"] < 18:
                error = "Age must be 18 or older."
            if new_pin.strip():
                if new_pin.isdigit() and len(new_pin) == 4:
                    changes["pin"] = int(new_pin)
                else:
                    error = "PIN must be exactly 4 digits."
            if error:
                st.error(error)
            elif not changes:
                st.info("Nothing to update.")
            else:
                user.update(changes)
                save_data(data)
                st.success("Details updated successfully.")

# ---- Delete
with tabs[5]:
    st.warning("This permanently removes your account.")
    with st.form("delete_form"):
        acc = st.text_input("Account number", key="del_acc")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4, key="del_pin")
        confirm = st.checkbox("I really want to delete my account")
        ok = st.form_submit_button("Delete account", use_container_width=True)
    if ok:
        user = find_user(data, acc, pin)
        if not user:
            st.error("No such user exists.")
        elif not confirm:
            st.info("Bypassed. Tick the confirmation box to delete.")
        else:
            data.remove(user)
            save_data(data)
            st.success("User deleted successfully.")