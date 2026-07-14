"""Generate portable personal growth reports independently from the UI."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from services.growth_service import GrowthService
from services.statistics_service import StatisticsService
from services.study_service import StudyService
from services.task_service import TaskService


class ReportService:
    def __init__(self, study: StudyService, statistics: StatisticsService,
                 growth: GrowthService, tasks: TaskService) -> None:
        self.study = study
        self.statistics = statistics
        self.growth = growth
        self.tasks = tasks

    def generate_markdown(self) -> str:
        profile = self.study.get_user()
        growth = self.growth.get_growth_level()
        subject_minutes = self.tasks.get_completed_minutes_by_subject()
        goals = self.study.list_goals()
        ai_goals = [goal.progress for goal in goals if "ai" in goal.title.lower()]
        ai_progress = round(sum(ai_goals) / len(ai_goals), 1) if ai_goals else 0
        active_days = self.statistics.get_active_study_days()
        total_minutes = self.statistics.get_total_study_minutes()
        lines = [
            "# StudyOS AI Growth Report", "",
            f"Generated: {date.today().isoformat()}",
            f"Learner: {profile.name if profile else 'Not configured'}", "",
            "## Learning Overview", "",
            f"- Active learning days: {active_days}",
            f"- Cumulative study time: {self._duration(total_minutes)}", "",
            "## Subject Time", "",
        ]
        lines.extend(f"- {subject}: {minutes} min" for subject, minutes in subject_minutes.items())
        lines += [
            "", "## Vocabulary", "",
            f"- English words: {self.statistics.get_words_count_by_language('English')}",
            f"- Spanish words: {self.statistics.get_words_count_by_language('Spanish')}",
            f"- Total reviews: {self.statistics.get_review_count()}",
            f"- Mastered words: {self.statistics.get_mastered_words_count()}", "",
            "## Goals and Growth", "",
            f"- Goal completion rate: {self.statistics.get_goal_completion_rate():.1f}%",
            f"- Level: Lv{growth.level} {growth.name}",
            f"- XP: {growth.total_xp}",
            f"- AI project progress: {ai_progress}%", "",
        ]
        if active_days == 0:
            lines += ["> Start your first learning session", ""]
        return "\n".join(lines)

    def export_markdown(self, path: str | Path) -> Path:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(self.generate_markdown(), encoding="utf-8")
        return destination

    @staticmethod
    def _duration(minutes: int) -> str:
        hours, remaining = divmod(minutes, 60)
        return f"{hours} h {remaining} min" if hours else f"{remaining} min"
