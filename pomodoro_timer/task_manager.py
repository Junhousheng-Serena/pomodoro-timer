from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Callable, Optional


class Task:
    def __init__(
        self, task_id: str, text: str, completed: bool = False, created_at: str = ""
    ):
        self.id = task_id
        self.text = text
        self.completed = completed
        self.created_at = created_at or datetime.now().isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Task:
        return cls(
            task_id=d.get("id", str(uuid.uuid4())),
            text=d.get("text", ""),
            completed=d.get("completed", False),
            created_at=d.get("created_at", ""),
        )


class TaskManager:
    def __init__(self, tasks_data: Optional[list[dict[str, Any]]] = None):
        self.tasks: list[Task] = []
        self._on_change: Optional[Callable[[], None]] = None
        if tasks_data:
            for td in tasks_data:
                self.tasks.append(Task.from_dict(td))

    def set_on_change(self, callback: Callable[[], None]) -> None:
        self._on_change = callback

    def _notify(self) -> None:
        if self._on_change:
            self._on_change()

    def add_task(self, text: str) -> Task:
        task = Task(task_id=str(uuid.uuid4()), text=text.strip())
        self.tasks.append(task)
        self._notify()
        return task

    def delete_task(self, task_id: str) -> None:
        self.tasks = [t for t in self.tasks if t.id != task_id]
        self._notify()

    def toggle_task(self, task_id: str) -> Optional[Task]:
        for t in self.tasks:
            if t.id == task_id:
                t.completed = not t.completed
                self._notify()
                return t
        return None

    def get_tasks(self) -> list[Task]:
        return list(self.tasks)

    def get_active_tasks(self) -> list[Task]:
        return [t for t in self.tasks if not t.completed]

    def to_dict_list(self) -> list[dict[str, Any]]:
        return [t.to_dict() for t in self.tasks]
