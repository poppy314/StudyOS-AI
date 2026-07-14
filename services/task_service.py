"""Learning-task creation, scheduling, and completion operations."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta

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
        clean_title = self._validate_task_values(
            title, subject, duration_minutes, priority, xp_reward
        )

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

    def list_tasks(
        self,
        task_date: date | None = None,
        status: str | None = None,
    ) -> list[Task]:
        if status is not None and status not in ("pending", "completed"):
            raise ValueError("Task status must be pending or completed")
        clauses: list[str] = []
        parameters: list[object] = []
        if task_date is not None:
            clauses.append("date = ?")
            parameters.append(task_date.isoformat())
        if status is not None:
            clauses.append("status = ?")
            parameters.append(status)
        query = "SELECT * FROM tasks"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY date DESC, priority DESC, id DESC"
        rows = self.database.connect().execute(query, parameters).fetchall()
        return [Task.from_row(row) for row in rows]

    def update_task(
        self,
        task_id: int,
        *,
        title: str,
        description: str,
        subject: str,
        duration_minutes: int,
        priority: int,
    ) -> Task:
        clean_title = self._validate_task_values(
            title, subject, duration_minutes, priority, 0
        )
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks
                SET title = ?, description = ?, subject = ?,
                    duration_minutes = ?, priority = ?
                WHERE id = ?
                """,
                (
                    clean_title,
                    description.strip(),
                    subject,
                    duration_minutes,
                    priority,
                    task_id,
                ),
            )
            if cursor.rowcount == 0:
                raise LookupError(f"Task {task_id} does not exist")
        return self.get_task(task_id)

    def delete_task(self, task_id: int) -> None:
        with self.database.transaction() as connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            if cursor.rowcount == 0:
                raise LookupError(f"Task {task_id} does not exist")

    def complete_task(self, task_id: int, completion_note: str = "") -> Task:
        completed_time = self._now_provider().isoformat(timespec="seconds")
        with self.database.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks
                SET status = 'completed', completion_note = ?, completed_time = ?
                WHERE id = ?
                """,
                (completion_note.strip(), completed_time, task_id),
            )
            if cursor.rowcount == 0:
                raise LookupError(f"Task {task_id} does not exist")
        return self.get_task(task_id)

    def get_recent_completion_rate(self, days: int = 7) -> float:
        if days <= 0:
            raise ValueError("Days must be greater than zero")
        first_date = self._now_provider().date() - timedelta(days=days - 1)
        row = self.database.connect().execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS done
            FROM tasks WHERE date >= ? AND date <= ?
            """,
            (first_date.isoformat(), self._now_provider().date().isoformat()),
        ).fetchone()
        return round((row["done"] or 0) / row["total"], 2) if row["total"] else 0.0

    def get_overdue_tasks_count(self) -> int:
        row = self.database.connect().execute(
            """
            SELECT COUNT(*) FROM tasks
            WHERE status = 'pending' AND date < ?
            """,
            (self._now_provider().date().isoformat(),),
        ).fetchone()
        return int(row[0])

    @classmethod
    def _validate_task_values(
        cls,
        title: str,
        subject: str,
        duration_minutes: int,
        priority: int,
        xp_reward: int,
    ) -> str:
        clean_title = title.strip()
        if not clean_title:
            raise ValueError("Task title is required")
        if subject not in cls.SUBJECTS:
            raise ValueError(f"Subject must be one of: {', '.join(cls.SUBJECTS)}")
        if duration_minutes <= 0:
            raise ValueError("Task duration must be greater than zero")
        if priority not in (1, 2, 3):
            raise ValueError("Task priority must be 1, 2, or 3")
        if xp_reward < 0:
            raise ValueError("Task XP reward cannot be negative")
        return clean_title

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

    def get_most_completed_subject(self) -> str | None:
        row = self.database.connect().execute(
            """
            SELECT subject, COUNT(*) AS completed_count FROM tasks
            WHERE status = 'completed'
            GROUP BY subject ORDER BY completed_count DESC, subject LIMIT 1
            """
        ).fetchone()
        return str(row["subject"]) if row else None

    def get_completed_minutes_by_subject(self) -> dict[str, int]:
        rows = self.database.connect().execute(
            """
            SELECT subject, COALESCE(SUM(duration_minutes), 0) AS minutes
            FROM tasks WHERE status = 'completed' GROUP BY subject
            """
        ).fetchall()
        result = {subject: 0 for subject in self.SUBJECTS}
        result.update({str(row["subject"]): int(row["minutes"]) for row in rows})
        return result
