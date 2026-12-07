"""SQLite persistence layer (tables: users, containers, inspections, invoices, audit_log, settings)."""
import hashlib, hmac, os, sqlite3
from datetime import datetime
from modules.customs.logic import Container, Checks

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL, salt TEXT NOT NULL,
  role TEXT NOT NULL CHECK(role IN ('officer','manager')));
CREATE TABLE IF NOT EXISTS containers(
  id TEXT PRIMARY KEY, ship TEXT NOT NULL, type TEXT NOT NULL, cat TEXT NOT NULL,
  value REAL NOT NULL, declared REAL NOT NULL, actual REAL NOT NULL, days INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','cleared','hold','rejected')));
CREATE TABLE IF NOT EXISTS inspections(
  id INTEGER PRIMARY KEY AUTOINCREMENT, container_id TEXT NOT NULL REFERENCES containers(id),
  officer TEXT NOT NULL, docs INTEGER, seal INTEGER, label INTEGER, prohibited INTEGER,
  status TEXT NOT NULL, reasons TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS invoices(
  id INTEGER PRIMARY KEY AUTOINCREMENT, number TEXT UNIQUE,
  container_id TEXT UNIQUE NOT NULL REFERENCES containers(id),
  duty REAL, insp REAL, store REAL, vat REAL, total REAL, issued_by TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, username TEXT, action TEXT NOT NULL, details TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""

DEMO_CONTAINERS = [
    Container("CNT-101", "MV Nile Star", "normal", "electronics", 80000, 12000, 12100, 3),
    Container("CNT-102", "MV Nile Star", "reefer", "food", 30000, 9000, 9050, 8),
    Container("CNT-103", "MV Delta", "hazard", "chemicals", 55000, 15000, 15800, 2),
    Container("CNT-104", "MV Delta", "normal", "clothes", 42000, 7000, 7010, 16),
    Container("CNT-105", "MV Alex", "normal", "machinery", 120000, 20000, 20000, 1),
]


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hash_pw(password, salt_hex):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 100_000).hex()


def _to_container(r):
    return Container(r["id"], r["ship"], r["type"], r["cat"], r["value"], r["declared"], r["actual"], r["days"])


class Database:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    # ---- users
    def create_user(self, username, password, role):
        salt = os.urandom(16).hex()
        with self.conn:
            self.conn.execute("INSERT INTO users(username,password_hash,salt,role) VALUES(?,?,?,?)",
                              (username, hash_pw(password, salt), salt, role))

    def verify_user(self, username, password):
        r = self.conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if r and hmac.compare_digest(r["password_hash"], hash_pw(password, r["salt"])):
            return {"username": r["username"], "role": r["role"]}
        return None

    def user_count(self):
        return self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    # ---- containers
    def add_container(self, c):
        with self.conn:
            self.conn.execute("INSERT INTO containers(id,ship,type,cat,value,declared,actual,days) VALUES(?,?,?,?,?,?,?,?)",
                              (c.id, c.ship, c.type, c.cat, c.value, c.declared, c.actual, c.days))

    def update_container(self, c):
        with self.conn:
            self.conn.execute("UPDATE containers SET ship=?,type=?,cat=?,value=?,declared=?,actual=?,days=? WHERE id=?",
                              (c.ship, c.type, c.cat, c.value, c.declared, c.actual, c.days, c.id))

    def get_container(self, cid):
        r = self.conn.execute("SELECT * FROM containers WHERE id=?", (cid,)).fetchone()
        return (_to_container(r), r["status"]) if r else None

    def list_containers(self, search="", status=""):
        q, args = "SELECT * FROM containers WHERE 1=1", []
        if search:
            q += " AND (id LIKE ? OR ship LIKE ? OR cat LIKE ?)"
            args += [f"%{search}%"] * 3
        if status:
            q += " AND status=?"
            args.append(status)
        return [(_to_container(r), r["status"]) for r in self.conn.execute(q + " ORDER BY id", args)]

    def set_status(self, cid, status):
        with self.conn:
            self.conn.execute("UPDATE containers SET status=? WHERE id=?", (status, cid))

    def status_counts(self):
        out = {"pending": 0, "cleared": 0, "hold": 0, "rejected": 0}
        for r in self.conn.execute("SELECT status, COUNT(*) n FROM containers GROUP BY status"):
            out[r["status"]] = r["n"]
        return out

    # ---- inspections
    def save_inspection(self, cid, officer, k, status, reasons):
        with self.conn:
            self.conn.execute("INSERT INTO inspections(container_id,officer,docs,seal,label,prohibited,status,reasons,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
                              (cid, officer, k.docs, k.seal, k.label, k.prohibited, status, "; ".join(reasons), now()))

    def last_inspection(self, cid):
        r = self.conn.execute("SELECT * FROM inspections WHERE container_id=? ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
        if not r:
            return None
        return {"checks": Checks(bool(r["docs"]), bool(r["seal"]), bool(r["label"]), bool(r["prohibited"])),
                "status": r["status"], "reasons": r["reasons"], "officer": r["officer"], "at": r["created_at"]}

    # ---- invoices
    def add_invoice(self, cid, fees, user):
        with self.conn:
            cur = self.conn.execute("INSERT INTO invoices(container_id,duty,insp,store,vat,total,issued_by,created_at) VALUES(?,?,?,?,?,?,?,?)",
                                    (cid, fees["duty"], fees["insp"], fees["store"], fees["vat"], fees["total"], user, now()))
            number = f"INV-{cur.lastrowid + 1000:05d}"
            self.conn.execute("UPDATE invoices SET number=? WHERE id=?", (number, cur.lastrowid))
        return self.get_invoice(cid)

    def get_invoice(self, cid):
        r = self.conn.execute("SELECT * FROM invoices WHERE container_id=?", (cid,)).fetchone()
        return dict(r) if r else None

    def list_invoices(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM invoices ORDER BY id")]

    def revenue(self):
        return self.conn.execute("SELECT COALESCE(SUM(total),0) FROM invoices").fetchone()[0]

    # ---- audit & settings
    def log(self, username, action, details=""):
        with self.conn:
            self.conn.execute("INSERT INTO audit_log(ts,username,action,details) VALUES(?,?,?,?)", (now(), username, action, details))

    def audit(self, limit=300):
        return [dict(r) for r in self.conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))]

    def get_setting(self, key, default=None):
        r = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

    def set_setting(self, key, value):
        with self.conn:
            self.conn.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))


def seed_demo(db):
    """Demo users (officer/officer123, manager/manager123) and sample containers on first run."""
    if db.user_count() == 0:
        db.create_user("officer", "officer123", "officer")
        db.create_user("manager", "manager123", "manager")
    if not db.list_containers():
        for c in DEMO_CONTAINERS:
            db.add_container(c)
