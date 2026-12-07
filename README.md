# Port & Container Management System

A Python desktop application for managing port operations in one place: ships,
containers, warehouse storage, customs inspection and billing, operational
reports, and delivery/truck exit.

## Why it exists

Port operations are often tracked across paper forms and disconnected
spreadsheets. This system replaces that with a single workflow, so staff can see
the same container status, storage location, customs decision, invoice, and
delivery record — with access levels that match each user's responsibilities.

## Main features

- **Ships & containers** — register ships, add containers, assign or unassign
  them, and track status from arrival to delivery.
- **Storage management** — allocate containers to warehouses and monitor
  capacity, weight, refrigerated-cargo, and hazardous-cargo rules.
- **Customs & billing** — inspect containers, record holds or rejections,
  calculate fees, and issue invoices.
- **Reports & search** — browse ships and containers, filter records, and
  export summary reports.
- **Delivery & truck exit** — create delivery notes and complete the exit
  workflow.
- **Role-based access** — admin users manage data; read-only users can view
  records and run permitted actions.

## Requirements

- Python 3
- Tkinter

On Debian/Ubuntu, install Tkinter if it is not already available:

```bash
sudo apt install python3-tk
```

## Run

```bash
python3 main.py
```

## Dark mode

Click **Dark mode** / **Light mode** on the login screen or application header.
The active theme applies across all open views, tabs, tables, forms, and dialogs
without resetting current work. The choice is saved for future launches.

- `PORT_THEME=dark` or `PORT_THEME=light` chooses the starting theme for a run.
- `PORT_THEME` overrides the saved preference until you toggle the theme.
- `PORT_ROLE=admin` or `PORT_ROLE=user` starts with an explicit role instead of
  the login screen; `PORT_ROLE=admin python3 main.py` works as before.

Saved preference location: `~/.config/port-management-system/preferences.json`.

## Demo accounts

| Username | Password | Access |
|---|---|---|
| `manager` | `manager123` | Admin |
| `officer` | `officer123` | Read-only |

## Run tests

```bash
python3 -m unittest discover -s tests
```
