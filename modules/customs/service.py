"""Service layer (CustomsService in the Sequence Diagram): permissions, rules, audit trail."""
import json
from dataclasses import dataclass
from modules.customs import logic as L
from modules.customs.logic import Container, CustomsError, evaluate, calc_fees, overdue
from modules.customs import reports


class PermissionDenied(CustomsError):
    pass


PERMS = {
    "officer": {"view", "inspect", "invoice", "export"},
    "manager": {"view", "inspect", "invoice", "export", "edit_container", "settings"},
}


@dataclass
class User:
    username: str
    role: str


class CustomsService:
    def __init__(self, db):
        self.db = db
        self._load_settings()

    # ---- security
    def login(self, username, password):
        u = self.db.verify_user(username.strip(), password)
        if not u:
            self.db.log(username or "?", "LOGIN_FAILED")
            raise CustomsError("Wrong username or password")
        self.db.log(u["username"], "LOGIN", u["role"])
        return User(u["username"], u["role"])

    def _need(self, user, perm):
        if perm not in PERMS.get(user.role, set()):
            self.db.log(user.username, "DENIED", perm)
            raise PermissionDenied(f"Your role ({user.role}) cannot do this action")

    # ---- containers
    @staticmethod
    def _parse(f):
        try:
            c = Container(str(f["id"]).strip(), str(f["ship"]).strip(), f["type"], f["cat"],
                          float(f["value"]), float(f["declared"]), float(f["actual"]), int(float(f["days"])))
        except (KeyError, ValueError):
            raise CustomsError("Please fill every field with valid numbers")
        if not c.id or not c.ship:
            raise CustomsError("Container ID and vessel are required")
        if c.type not in L.INSPECTION_FEE or c.cat not in L.DUTY:
            raise CustomsError("Unknown container type or category")
        if c.value < 0 or c.declared <= 0 or c.actual < 0 or c.days < 0:
            raise CustomsError("Value, weights and days must be positive")
        return c

    def add_container(self, user, fields):
        self._need(user, "edit_container")
        c = self._parse(fields)
        if self.db.get_container(c.id):
            raise CustomsError(f"Container {c.id} already exists")
        self.db.add_container(c)
        self.db.log(user.username, "ADD_CONTAINER", c.id)
        return c

    def update_container(self, user, fields):
        self._need(user, "edit_container")
        c = self._parse(fields)
        cur = self.db.get_container(c.id)
        if not cur:
            raise CustomsError("Container not found")
        if cur[1] != "pending":
            raise CustomsError("Only containers that are not inspected yet can be edited")
        self.db.update_container(c)
        self.db.log(user.username, "EDIT_CONTAINER", c.id)
        return c

    def get(self, cid):
        r = self.db.get_container(cid)
        if not r:
            raise CustomsError("Container not found")
        return r

    def search(self, text="", status=""):
        return self.db.list_containers(text.strip(), "" if status in ("", "all") else status)

    # ---- inspection & invoice
    def inspect(self, user, cid, checks):
        self._need(user, "inspect")
        c, status = self.get(cid)
        if status in ("cleared", "rejected"):
            raise CustomsError(f"Inspection is final ({status})")
        new, why = evaluate(c, checks)
        self.db.save_inspection(cid, user.username, checks, new, why)
        self.db.set_status(cid, new)
        self.db.log(user.username, "INSPECT", f"{cid} -> {new}" + (f" ({'; '.join(why)})" if why else ""))
        return new, why

    def issue_invoice(self, user, cid):
        self._need(user, "invoice")
        c, status = self.get(cid)
        if status != "cleared":
            raise CustomsError("No invoice for a shipment that is not cleared")
        if self.db.get_invoice(cid):
            raise CustomsError("Invoice already issued for this container")
        inv = self.db.add_invoice(cid, calc_fees(c), user.username)
        self.db.log(user.username, "INVOICE", f"{inv['number']} {cid} total={inv['total']}")
        return inv

    # ---- dashboard & reports
    def dashboard(self):
        rows = self.db.list_containers()
        return {"counts": self.db.status_counts(), "total": len(rows), "revenue": self.db.revenue(),
                "overdue": [c.id for c, s in rows if overdue(c)],
                "invoices": [(i["container_id"], i["total"]) for i in self.db.list_invoices()]}

    def export_containers(self, user, path):
        self._need(user, "export")
        rows = [dict(vars(c), status=s) for c, s in self.db.list_containers()]
        self.db.log(user.username, "EXPORT", f"containers -> {path}")
        return reports.write_csv(path, rows, reports.COLS_C)

    def export_invoices(self, user, path):
        self._need(user, "export")
        self.db.log(user.username, "EXPORT", f"invoices -> {path}")
        return reports.write_csv(path, self.db.list_invoices(), reports.COLS_I)

    def invoice_html(self, cid):
        inv = self.db.get_invoice(cid)
        if not inv:
            raise CustomsError("No invoice issued yet")
        return reports.invoice_html(inv, self.get(cid)[0])

    # ---- settings (manager only)
    def get_settings(self):
        return {"duty": dict(L.DUTY), "inspection_fee": dict(L.INSPECTION_FEE), "cfg": dict(L.CFG)}

    def update_settings(self, user, new):
        self._need(user, "settings")
        try:
            duty = {k: float(v) for k, v in new["duty"].items()}
            fee = {k: float(v) for k, v in new["inspection_fee"].items()}
            cfg = {k: float(v) for k, v in new["cfg"].items()}
        except (KeyError, ValueError, AttributeError):
            raise CustomsError("Settings must be numbers")
        if any(not 0 <= v <= 1 for v in duty.values()) or any(not 0 <= cfg[k] <= 1 for k in ("vat", "tolerance")):
            raise CustomsError("Rates must be between 0 and 1")
        if any(v < 0 for v in fee.values()) or any(cfg[k] < 0 for k in ("free_days", "day_fee", "storage_limit")):
            raise CustomsError("Fees and days cannot be negative")
        cfg["free_days"], cfg["storage_limit"] = int(cfg["free_days"]), int(cfg["storage_limit"])
        self._apply({"duty": duty, "inspection_fee": fee, "cfg": cfg})
        self.db.set_setting("config", json.dumps(self.get_settings()))
        self.db.log(user.username, "SETTINGS", "fee table updated")
        return True

    def _apply(self, s):
        L.DUTY.update(s["duty"])
        L.INSPECTION_FEE.update(s["inspection_fee"])
        L.CFG.update(s["cfg"])

    def _load_settings(self):
        L.reset_defaults()
        raw = self.db.get_setting("config")
        if raw:
            self._apply(json.loads(raw))
