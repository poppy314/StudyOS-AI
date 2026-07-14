"""Learning-task creation, scheduling, and completion operations."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime

from database.db import DatabaseManager
from database.models import Task


class TaskService:
    """Keep task persistence and validation outside the UI layer."""

    SUBJECTS = ("AI", "English", "Spanish", "Other")

    def __init__(
        self,
        database: DatabaseManager,
        now_provider: Callable[[], datetime] | None = None,
    ) -> None:
        self.database = database
        self._now_provider = now_provider or datetime.now

    def create_task(
        self,
        title: str,
        description: str = "",
        subject: str = "Other",
        task_date: date | None = None,
        duration_minutes: int = 30,
        priority: int = 2,
        xp_reward: int = 10,
    ) -> Task:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Task title is required")
        if subject not in self.SUBJECTS:
            raise ValueError(f"Subject must be one of: {', '.join(self.SUBJECTS)}")
        if duration_minutes <= 0:
            raise ValueError("Task duration must be greater than zero")
        if priority not in (1, 2, 3):
            raise ValueError("Task priority must be 1, 2, or 3")
        if xp_reward < 0:
            raise ValueError("Task XP reward cannot be negative")

        now = self._now_provider()
        scheduled_date = task_date or now.date()
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks
                    (title, description, subject, date, duration_minutes,
                     status, priority, xp_reward, created_time)
                VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
                """,
                (
                    clean_title,
                    description.strip(),
                    subject,
                    scheduled_date.isoformat(),
                    duration_minutes,
                    priority,
                    xp_reward,
                    now.isoformat(timespec="seconds"),
                ),
            )
        return self.get_task(cursor.lastrowid)  # type: ignore[arg-type]

    def get_task(self, task_id: int) -> Task:
        row = self.database.connect().execute(
            "SELECT * FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise LookupError(f"Task {task_id} does not exist")
        return Task.from_row(row)

    def get_today_tasks(self, today: date | None = None) -> list[Task]:
        target_date = today or self._now_provider().date()
        rows = self.database.connect().execute(
            """
            SELECT * FROM tasks
            WHERE date = ?
            ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END,
                     priority DESC, id
            """,
            (target_date.isoformat(),),
        ).fetchall()
        return [Task.from_row(row) for row in rows]

    def list_pending_tasks(self) -> list[Task]:
        rows = self.database.connect().execute(
            """
            SELECT * FROM tasks
            WHERE status = 'pending'
            ORDER BY date, priority DESC, id
            """
        ).fetchall()
        return [Task.from_row(row) for row in rows]

    def complete_task(self, task_id: int) -> Task:
        with self.database.transaction() as connection:
            cursor = connection.execute(
                "UPDATE tasks SET status = 'completed' WHERE id = ?",
                (task_id,),
            )
            if cursor.rowcount == 0:
                raise LookupError(f"Task {task_id} does not exist")
        return self.get_task(task_id)

    def get_completed_tasks_count(self) -> int:
        row = self.database.connect().execute(
            "SELECT COUNT(*) FROM tasks WHERE status = 'completed'"
        ).fetchone()
        return int(row[0])

    def get_completed_task_xp(self) -> int:
        row = self.database.connect().execute(
            """
            SELECT COALESCE(SUM(xp_reward), 0)
            FROM tasks WHERE status = 'completed'
            """
        ).fetchone()
        return int(row[0])
