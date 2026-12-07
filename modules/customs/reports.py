"""Exports: CSV reports and a printable HTML invoice (open in a browser, then Print > Save as PDF)."""
import csv
from html import escape
from modules.customs.i18n import tr, col_title, is_rtl

COLS_C = ["id", "ship", "type", "cat", "value", "declared", "actual", "days", "status"]
COLS_I = ["number", "container_id", "duty", "insp", "store", "vat", "total", "issued_by", "created_at"]


def write_csv(path, rows, columns):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: opens cleanly in Excel (Arabic too)
        w = csv.writer(f)
        w.writerow([col_title(c) for c in columns])
        w.writerows([[r.get(c, "") for c in columns] for r in rows])
    return len(rows)


def invoice_html(inv, c):
    rtl = is_rtl()
    rows = [(tr("Customs duty"), inv["duty"]), (tr("Inspection fee"), inv["insp"]), (tr("Storage"), inv["store"]), (tr("VAT"), inv["vat"])]
    body = "".join(f"<tr><td>{escape(n)}</td><td class='n'>{v:,.2f}</td></tr>" for n, v in rows)
    return f"""<!doctype html><html{' dir="rtl" lang="ar"' if rtl else ''}><head><meta charset="utf-8"><title>{escape(inv['number'])}</title>
<style>body{{font-family:Segoe UI,Tahoma,Arial,sans-serif;max-width:640px;margin:40px auto;color:#111827}}
h1{{color:#2563eb;margin:0}}table{{width:100%;border-collapse:collapse;margin-top:16px}}
td{{padding:10px;border-bottom:1px solid #e4e8ee}}.n{{text-align:{'left' if rtl else 'right'}}}.t td{{font-weight:700;background:#e8f0fe;color:#2563eb}}
.m{{color:#6b7280;font-size:14px}}</style></head><body>
<h1>{tr("Customs Invoice")}</h1><p class="m">{escape(inv['number'])} &middot; {escape(inv['created_at'])} &middot; {escape(tr("issued by {x}", x=str(inv['issued_by'])))}</p>
<p><b>{tr("Container:")}</b> {escape(c.id)} &middot; {escape(c.ship)} &middot; {escape(tr(c.type))} &middot; {escape(tr(c.cat))}</p>
<table>{body}<tr class="t"><td>{tr("Total (EGP)")}</td><td class="n">{inv['total']:,.2f}</td></tr></table></body></html>"""
