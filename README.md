# Port & Container Management System — Role #2: Ships & Containers

A simple Python/Tkinter app for managing ships, containers, assignments, and
container status. It contains the Role #2 module and the shared core code.

## How to run

Install Tkinter if needed:

```bash
sudo apt install python3-tk
```

Run as admin:

```bash
python3 main.py
```

Run in read-only mode:

```bash
PORT_ROLE=user python3 main.py
```

## Folder structure

```text
swe-project/
├── main.py
├── core/
│   ├── models.py
│   ├── exceptions.py
│   ├── interfaces.py
│   └── __init__.py
├── modules/
│   └── ships_containers/
│       ├── permissions.py
│       ├── repository.py
│       ├── service.py
│       ├── views.py
│       └── __init__.py
├── diagrams/
│   └── class_diagram_ships_containers.puml
├── README.md
└── .gitignore
```

## Team roles

| Role | Area |
|---|---|
| Role #1 | Login & Roles |
| Role #2 | Ships & Containers |
| Role #3 | Warehouse & Inventory |
| Role #4 | Customs & Billing |
| Role #5 | Database, Search & Reports |
| Role #6 | Delivery & Testing |

## Shared team rules

- Everyone commits their own work with clear commit messages.
- Everyone writes documentation for the part they built.
- Everyone presents and explains their own part in the demo.
