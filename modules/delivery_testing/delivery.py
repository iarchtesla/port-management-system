from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from core.models import Container, ContainerStatus
from modules.ships_containers.repository import InMemoryContainerRepository


class DeliveryError(Exception):
    """Raised when a delivery workflow step is invalid."""


@dataclass
class DeliveryNote:
    container_id: str
    truck_id: str = ""
    destination: str = ""
    status: str = "pending"  # pending | cleared | delivered | rejected
    inspected_by: Optional[str] = None
    inspected_at: Optional[str] = None
    delivered_at: Optional[str] = None
    notes: str = ""


class DeliveryService:
    """Delivery-note workflow for customs-cleared containers."""

    def __init__(self, container_repository: InMemoryContainerRepository) -> None:
        self.container_repository = container_repository
        self._notes: dict[str, DeliveryNote] = {}

    # ------------------------------------------------------------------ #
    def _require_container(self, container_id: str) -> Container:
        container = self.container_repository.get(container_id)
        if container is None:
            raise DeliveryError(f"Container {container_id} was not found")
        return container

    # ------------------------------------------------------------------ #
    def create_note(
        self,
        container_id: str,
        truck_id: str = "",
        destination: str = "",
    ) -> DeliveryNote:
        container = self._require_container(container_id)
        if container.status not in (
            ContainerStatus.CLEARED,
            ContainerStatus.DELIVERED,
        ):
            raise DeliveryError(
                f"Container {container_id} must be cleared by customs before delivery"
            )
        if container_id in self._notes:
            return self._notes[container_id]

        note = DeliveryNote(
            container_id=container_id,
            truck_id=truck_id.strip(),
            destination=destination.strip(),
            status="delivered"
            if container.status == ContainerStatus.DELIVERED
            else "cleared",
            delivered_at=datetime.now().isoformat()
            if container.status == ContainerStatus.DELIVERED
            else None,
        )
        self._notes[container_id] = note
        return note

    # ------------------------------------------------------------------ #
    def get_note(self, container_id: str) -> Optional[DeliveryNote]:
        return self._notes.get(container_id)

    def list_notes(self) -> list[DeliveryNote]:
        return sorted(self._notes.values(), key=lambda note: note.container_id)

    # ------------------------------------------------------------------ #
    def complete_delivery(
        self,
        container_id: str,
        truck_id: str = "",
        destination: str = "",
    ) -> DeliveryNote:
        note = self._notes.get(container_id)
        if note is None:
            note = self.create_note(container_id, truck_id, destination)
        if note.status == "rejected":
            raise DeliveryError(f"Container {container_id} was rejected by customs")
        if note.status == "delivered":
            return note

        container = self._require_container(container_id)
        if container.status not in (
            ContainerStatus.CLEARED,
            ContainerStatus.DELIVERED,
        ):
            raise DeliveryError(
                f"Container {container_id} is not cleared for delivery"
            )

        if truck_id:
            note.truck_id = truck_id.strip()
        if destination:
            note.destination = destination.strip()
        note.status = "delivered"
        note.delivered_at = datetime.now().isoformat()

        # Reflect the physical hand-over in the shared container status.
        if container.status != ContainerStatus.DELIVERED:
            updated = Container(
                container_id=container.container_id,
                ship_id=container.ship_id,
                container_type=container.container_type,
                weight=container.weight,
                status=ContainerStatus.DELIVERED,
            )
            self.container_repository.update(updated)

        return note

    # ------------------------------------------------------------------ #
    def reject(self, container_id: str, reason: str = "") -> DeliveryNote:
        note = self._notes.get(container_id)
        if note is None:
            note = self.create_note(container_id)
        note.status = "rejected"
        note.notes = reason
        return note
