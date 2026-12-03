import json
import os
import random
import string
import tkinter as tk
from tkinter import ttk, messagebox

DB_FILE = "data.json"


# ---------------------------------------------------------------- backend
class Bank:
    """Same data format as the original console program (data.json)."""

    def __init__(self, path=DB_FILE):
        self.path = path
        self.data = []
        if os.path.exists(path):
            try:
                with open(path, "r") as fs:
                    self.data = json.load(fs)
            except (json.JSONDecodeError, OSError) as err:
                messagebox.showwarning("Data file", f"Could not read {path}: {err}\nStarting empty.")

    def save(self):
        with open(self.path, "w") as fs:
            json.dump(self.data, fs, indent=2)

    def _generate_accountno(self):
        existing = {u["accountNo."] for u in self.data}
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

    def find(self, account_no, pin):
        try:
            pin = int(pin)
        except ValueError:
            return None
        for u in self.data:
            if u["accountNo."] == account_no and u["pin"] == pin:
                return u
        return None

    def create(self, name, age, contact, email, pin):
        info = {
            "name": name,
            "age": age,
            "contact": contact,
            "email": email,
            "pin": pin,
            "accountNo.": self._generate_accountno(),
            "balance": 0,
        }
        self.data.append(info)
        self.save()
        return info

    def delete(self, user):
        self.data.remove(user)
        self.save()


# ---------------------------------------------------------------- UI helpers
class Form(ttk.Frame):
    """A tab with labelled entry fields and one action button."""

    def __init__(self, parent, fields, button_text, command, hint=None):
        super().__init__(parent, padding=20)
        self.entries = {}
        row = 0
        if hint:
            ttk.Label(self, text=hint, foreground="#666", wraplength=380).grid(
                row=row, column=0, columnspan=2, sticky="w", pady=(0, 10))
            row += 1
        for label, key, secret in fields:
            ttk.Label(self, text=label).grid(row=row, column=0, sticky="w", pady=5, padx=(0, 12))
            e = ttk.Entry(self, width=32, show="•" if secret else "")
            e.grid(row=row, column=1, pady=5, sticky="ew")
            self.entries[key] = e
            row += 1
        ttk.Button(self, text=button_text, command=command).grid(
            row=row, column=0, columnspan=2, pady=(16, 0), sticky="ew")
        self.columnconfigure(1, weight=1)

    def get(self, key):
        return self.entries[key].get().strip()

    def clear(self, *keys):
        for k in keys or self.entries:
            self.entries[k].delete(0, tk.END)


# ---------------------------------------------------------------- app
class BankApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bank Management System")
        self.geometry("560x520")
        self.minsize(520, 480)
        self.bank = Bank()

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("TNotebook.Tab", padding=(10, 6))

        ttk.Label(self, text="🏦  Bank Management System", style="Title.TLabel").pack(pady=(14, 6))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=(0, 6))

        auth = [("Account number", "acc", False), ("4-digit PIN", "pin", True)]

        self.create_tab = Form(nb, [
            ("Name", "name", False), ("Age", "age", False),
            ("Contact", "contact", False), ("Email", "email", False),
            ("4-digit PIN", "pin", True),
        ], "Create account", self.create_account, hint="You must be 18 or older.")
        self.deposit_tab = Form(nb, auth + [("Amount", "amount", False)],
                                "Deposit", self.deposit, hint="Maximum deposit per transaction: 10,000.")
        self.withdraw_tab = Form(nb, auth + [("Amount", "amount", False)], "Withdraw", self.withdraw)
        self.details_tab = Form(nb, auth, "Show details", self.show_details)
        self.update_tab = Form(nb, auth + [
            ("New name", "name", False), ("New age", "age", False),
            ("New contact", "contact", False), ("New email", "email", False),
            ("New PIN", "new_pin", True),
        ], "Update details", self.update_details,
            hint="Fill only the fields you want to change. Account number and balance can't be edited.")
        self.delete_tab = Form(nb, auth, "Delete account", self.delete_account,
                               hint="This permanently removes your account.")

        for tab, title in [
            (self.create_tab, "Create"), (self.deposit_tab, "Deposit"),
            (self.withdraw_tab, "Withdraw"), (self.details_tab, "Details"),
            (self.update_tab, "Update"), (self.delete_tab, "Delete"),
        ]:
            nb.add(tab, text=title)

        # output box for details / account info
        self.output = tk.Text(self, height=7, state="disabled", relief="flat",
                              bg="#f4f4f4", font=("Consolas", 10))
        self.output.pack(fill="x", padx=12, pady=(0, 12))

        self.status = ttk.Label(self, text=f"{len(self.bank.data)} account(s) loaded", foreground="#666")
        self.status.pack(pady=(0, 8))

    # ---------- helpers
    def show(self, text):
        self.output.config(state="normal")
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text)
        self.output.config(state="disabled")
        self.status.config(text=f"{len(self.bank.data)} account(s) loaded")

    def login(self, form):
        user = self.bank.find(form.get("acc"), form.get("pin"))
        if not user:
            messagebox.showerror("Login failed", "No such user exists (check account number and PIN).")
        return user

    @staticmethod
    def fmt(user):
        return "\n".join(f"{k} -> {v}" for k, v in user.items())

    # ---------- actions
    def create_account(self):
        f = self.create_tab
        name, email = f.get("name"), f.get("email")
        try:
            age, contact, pin = int(f.get("age")), int(f.get("contact")), int(f.get("pin"))
        except ValueError:
            return messagebox.showerror("Invalid input", "Age, contact and PIN must be numbers.")
        if not name or not email:
            return messagebox.showerror("Invalid input", "Name and email are required.")
        if age < 18:
            return messagebox.showerror("Not allowed", "Bank account cannot be created (under 18).")
        if len(f.get("pin")) != 4:
            return messagebox.showerror("Invalid PIN", "PIN must be exactly 4 digits.")
        info = self.bank.create(name, age, contact, email, pin)
        f.clear()
        self.show("Bank account created successfully...\n\n" + self.fmt(info))
        messagebox.showinfo("Success", f"Account created.\nYour account number: {info['accountNo.']}")

    def _amount(self, form):
        try:
            amt = int(form.get("amount"))
        except ValueError:
            messagebox.showerror("Invalid input", "Amount must be a whole number.")
            return None
        if amt <= 0:
            messagebox.showerror("Invalid input", "Amount must be greater than zero.")
            return None
        return amt

    def deposit(self):
        user = self.login(self.deposit_tab)
        if not user:
            return
        amt = self._amount(self.deposit_tab)
        if amt is None:
            return
        if amt > 10000:
            return messagebox.showerror("Limit exceeded", "Sorry, too big an amount (max 10,000).")
        user["balance"] += amt
        self.bank.save()
        self.deposit_tab.clear("amount")
        self.show(f"Money deposited successfully.\nNew balance: {user['balance']}")

    def withdraw(self):
        user = self.login(self.withdraw_tab)
        if not user:
            return
        amt = self._amount(self.withdraw_tab)
        if amt is None:
            return
        if user["balance"] < amt:
            return messagebox.showerror("Insufficient funds", "Insufficient funds...")
        user["balance"] -= amt
        self.bank.save()
        self.withdraw_tab.clear("amount")
        self.show(f"Money withdrawn successfully.\nNew balance: {user['balance']}")

    def show_details(self):
        user = self.login(self.details_tab)
        if user:
            self.show(self.fmt(user))

    def update_details(self):
        f = self.update_tab
        user = self.login(f)
        if not user:
            return
        changes = {}
        for key, field in [("name", "name"), ("email", "email")]:
            if f.get(field):
                changes[key] = f.get(field)
        for key, field in [("age", "age"), ("contact", "contact"), ("pin", "new_pin")]:
            val = f.get(field)
            if val:
                try:
                    changes[key] = int(val)
                except ValueError:
                    return messagebox.showerror("Invalid input", f"{key.capitalize()} must be a number.")
        if "age" in changes and changes["age"] < 18:
            return messagebox.showerror("Invalid input", "Age must be 18 or older.")
        if "pin" in changes and len(f.get("new_pin")) != 4:
            return messagebox.showerror("Invalid PIN", "PIN must be exactly 4 digits.")
        if not changes:
            return messagebox.showinfo("No changes", "Nothing to update.")
        user.update(changes)
        self.bank.save()
        f.clear("name", "age", "contact", "email", "new_pin")
        f.clear("pin") if "pin" in changes else None
        self.show("Details updated successfully..\n\n" + self.fmt(user))

    def delete_account(self):
        user = self.login(self.delete_tab)
        if not user:
            return
        if messagebox.askyesno("Confirm", "Do you really want to delete your account?"):
            self.bank.delete(user)
            self.delete_tab.clear()
            self.show("User deleted successfully")
        else:
            self.show("Bypassed")


if __name__ == "__main__":
    BankApp().mainloop()