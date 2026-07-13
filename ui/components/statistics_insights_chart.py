"""Matplotlib overview charts for Statistics 1.0."""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from services.statistics_service import StatisticsOverview


class StatisticsInsightsChart(FigureCanvasQTAgg):
    """Render vocabulary, review, goal, and learning-type summaries."""

    def __init__(self, parent=None) -> None:
        self.figure = Figure(figsize=(8, 6), dpi=100, tight_layout=True)
        super().__init__(self.figure)
        self.setParent(parent)
        self.axes = self.figure.subplots(2, 2)

    def render(self, overview: StatisticsOverview) -> None:
        vocabulary_axis, review_axis, goal_axis, type_axis = self.axes.flat
        for axis in self.axes.flat:
            axis.clear()

        vocabulary = overview.vocabulary_growth
        vocabulary_axis.bar(
            vocabulary.keys(),
            vocabulary.values(),
            color=("#4f6df5", "#8b5cf6", "#94a3b8", "#22c55e"),
        )
        vocabulary_axis.set_title("Vocabulary Growth")
        vocabulary_axis.set_ylabel("Words")
        vocabulary_axis.tick_params(axis="x", rotation=20)

        reviews = overview.review_counts
        review_axis.bar(
            reviews.keys(), reviews.values(), color=("#38bdf8", "#f59e0b")
        )
        review_axis.set_title("Review Counts")
        review_axis.set_ylabel("Reviews")

        goal = overview.goal_analysis
        self._pie_or_empty(
            goal_axis,
            (goal.completed, goal.in_progress, goal.not_started),
            ("Completed", "In progress", "Not started"),
            ("#22c55e", "#f59e0b", "#cbd5e1"),
        )
        goal_axis.set_title(f"Goal Completion · {goal.completion_rate:g}%")

        learning_types = overview.learning_type_distribution
        self._pie_or_empty(
            type_axis,
            tuple(learning_types.values()),
            tuple(learning_types.keys()),
            ("#4f6df5", "#8b5cf6"),
        )
        type_axis.set_title("Learning Type Activity")

        self.figure.patch.set_facecolor("#ffffff")
        for axis in self.axes.flat:
            axis.set_facecolor("#ffffff")
            axis.spines[["top", "right"]].set_visible(False)
        self.draw_idle()

    @staticmethod
    def _pie_or_empty(
        axis: Axes,
        values: tuple[int, ...],
        labels: tuple[str, ...],
        colors: tuple[str, ...],
    ) -> None:
        if sum(values) == 0:
            axis.text(0.5, 0.5, "No data", ha="center", va="center")
            axis.set_xticks([])
            axis.set_yticks([])
            return
        axis.pie(
            values,
            labels=labels,
            colors=colors,
            autopct="%1.0f%%",
            startangle=90,
            wedgeprops={"width": 0.45},
        )
