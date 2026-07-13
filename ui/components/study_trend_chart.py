"""Matplotlib canvas for the Dashboard seven-day study trend."""

from __future__ import annotations

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from services.statistics_service import StudyTrendPoint


class StudyTrendChart(FigureCanvasQTAgg):
    """Render daily study minutes without performing statistics queries."""

    def __init__(self, parent=None) -> None:
        self.figure = Figure(figsize=(7, 2.5), dpi=100, tight_layout=True)
        super().__init__(self.figure)
        self.setParent(parent)
        self.axes = self.figure.add_subplot(111)

    def render(self, points: list[StudyTrendPoint]) -> None:
        labels = [point.day.strftime("%m-%d") for point in points]
        minutes = [point.study_seconds / 60 for point in points]

        self.axes.clear()
        self.axes.plot(
            labels,
            minutes,
            color="#4f6df5",
            marker="o",
            linewidth=2.2,
        )
        self.axes.fill_between(labels, minutes, color="#dce4ff", alpha=0.7)
        self.axes.set_ylabel("Minutes")
        self.axes.set_ylim(bottom=0)
        self.axes.grid(axis="y", alpha=0.2)
        self.axes.spines[["top", "right"]].set_visible(False)
        self.figure.patch.set_facecolor("#ffffff")
        self.axes.set_facecolor("#ffffff")
        self.draw_idle()
