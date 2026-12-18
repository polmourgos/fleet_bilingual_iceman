"""Administrator-only Tkinter dialog for managing central Fleet users."""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from client.permissions import permissions_for_role


def build_user_changes(role=None, active=None, password=None):
    """Build a minimal PATCH payload from explicitly supplied changes."""
    changes = {}
    if role is not None:
        if role not in {"admin", "operator", "viewer"}:
            raise ValueError("Μη έγκυρος ρόλος χρήστη")
        changes["role"] = role
    if active is not None:
        if not isinstance(active, bool):
            raise ValueError("Η κατάσταση χρήστη πρέπει να είναι ενεργή/ανενεργή")
        changes["active"] = active
    if password is not None:
        if len(password) < 12:
            raise ValueError("Ο κωδικός πρέπει να έχει τουλάχιστον 12 χαρακτήρες")
        changes["password"] = password
    if not changes:
        raise ValueError("Δεν επιλέχθηκε αλλαγή")
    return changes


class UserManagementDialog:
    """Modal user manager. All authorization is also enforced by the API."""

    def __init__(self, parent, api_client):
        self.parent = parent
        self.api = api_client
        permissions_for_role(api_client.role).require_admin()
        self.window = tk.Toplevel(parent)
        self.window.title("Διαχείριση χρηστών")
        self.window.geometry("760x440")
        self.window.minsize(650, 360)
        self.window.transient(parent)
        self.window.grab_set()
        self.selected_user = None
        self._build()
        self.refresh()
        self.window.protocol("WM_DELETE_WINDOW", self.window.destroy)

    def _build(self):
        outer = ttk.Frame(self.window, padding=12)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Κεντρικοί χρήστες", font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        columns = ("id", "username", "role", "active", "created")
        self.tree = ttk.Treeview(outer, columns=columns, show="headings", height=12)
        headings = {"id": "ID", "username": "Όνομα χρήστη", "role": "Ρόλος",
                    "active": "Κατάσταση", "created": "Δημιουργήθηκε"}
        widths = {"id": 55, "username": 190, "role": 100, "active": 100, "created": 180}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor="w")
        self.tree.pack(fill="both", expand=True, pady=(8, 10))
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        actions = ttk.Frame(outer)
        actions.pack(fill="x")
        ttk.Button(actions, text="Ανανέωση", command=self.refresh).pack(side="left", padx=(0, 5))
        ttk.Button(actions, text="Νέος χρήστης", command=self.create_user).pack(side="left", padx=5)
        ttk.Button(actions, text="Αλλαγή ρόλου", command=self.change_role).pack(side="left", padx=5)
        ttk.Button(actions, text="Ενεργοποίηση / Απενεργοποίηση", command=self.toggle_active).pack(side="left", padx=5)
        ttk.Button(actions, text="Επαναφορά κωδικού", command=self.reset_password).pack(side="left", padx=5)
        self.status = tk.StringVar(value="")
        ttk.Label(outer, textvariable=self.status).pack(anchor="w", pady=(8, 0))

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        self.selected_user = None
        if selection:
            values = self.tree.item(selection[0], "values")
            self.selected_user = {
                "id": int(values[0]), "username": values[1],
                "role": values[2], "active": values[3] == "Ενεργός",
            }

    def _selected(self):
        if not self.selected_user:
            messagebox.showinfo("Επιλογή χρήστη", "Επίλεξε πρώτα έναν χρήστη.", parent=self.window)
        return self.selected_user

    def _run(self, action):
        try:
            action()
            self.refresh()
            self.status.set("Η ενέργεια ολοκληρώθηκε.")
        except Exception as exc:
            messagebox.showerror("Σφάλμα διαχείρισης χρηστών", str(exc), parent=self.window)

    def refresh(self):
        try:
            users = self.api.list_users()
            for item in self.tree.get_children():
                self.tree.delete(item)
            for user in users:
                created = str(user.get("created_at") or "")
                self.tree.insert("", "end", values=(
                    user["id"], user["username"], user["role"],
                    "Ενεργός" if user["active"] else "Ανενεργός", created,
                ))
            self.selected_user = None
            self.status.set(f"Σύνολο χρηστών: {len(users)}")
        except Exception as exc:
            messagebox.showerror("Αδυναμία φόρτωσης χρηστών", str(exc), parent=self.window)

    def create_user(self):
        username = simpledialog.askstring("Νέος χρήστης", "Όνομα χρήστη:", parent=self.window)
        if username is None:
            return
        password = simpledialog.askstring("Νέος χρήστης", "Κωδικός (τουλάχιστον 12 χαρακτήρες):",
                                          show="*", parent=self.window)
        if password is None:
            return
        role = simpledialog.askstring("Νέος χρήστης", "Ρόλος: admin / operator / viewer",
                                      initialvalue="operator", parent=self.window)
        if role is None:
            return
        try:
            if len(password) < 12:
                raise ValueError("Ο κωδικός πρέπει να έχει τουλάχιστον 12 χαρακτήρες")
            if role not in {"admin", "operator", "viewer"}:
                raise ValueError("Μη έγκυρος ρόλος")
        except ValueError as exc:
            messagebox.showerror("Μη έγκυρα στοιχεία", str(exc), parent=self.window)
            return
        self._run(lambda: self.api.create_user(username.strip(), password, role))

    def change_role(self):
        selected = self._selected()
        if not selected:
            return
        role = simpledialog.askstring("Αλλαγή ρόλου", "Νέος ρόλος: admin / operator / viewer",
                                      initialvalue=selected["role"], parent=self.window)
        if role is None:
            return
        try:
            changes = build_user_changes(role=role)
        except ValueError as exc:
            messagebox.showerror("Μη έγκυρος ρόλος", str(exc), parent=self.window)
            return
        self._run(lambda: self.api.update_user(selected["id"], changes))

    def toggle_active(self):
        selected = self._selected()
        if not selected:
            return
        new_active = not selected["active"]
        verb = "ενεργοποιηθεί" if new_active else "απενεργοποιηθεί"
        if not messagebox.askyesno("Επιβεβαίωση", f"Να {verb} ο χρήστης {selected['username']};",
                                   parent=self.window):
            return
        self._run(lambda: self.api.update_user(
            selected["id"], build_user_changes(active=new_active)
        ))

    def reset_password(self):
        selected = self._selected()
        if not selected:
            return
        password = simpledialog.askstring("Επαναφορά κωδικού",
                                          f"Νέος κωδικός για {selected['username']}:",
                                          show="*", parent=self.window)
        if password is None:
            return
        try:
            changes = build_user_changes(password=password)
        except ValueError as exc:
            messagebox.showerror("Μη έγκυρος κωδικός", str(exc), parent=self.window)
            return
        self._run(lambda: self.api.update_user(selected["id"], changes))
