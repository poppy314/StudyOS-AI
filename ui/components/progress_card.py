"""Compact summary of today's learning progress."""

from PyQt6.QtWidgets import QFrame, QGridLayout, QLabel


class ProgressCard(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("progressCard")
        self.values: dict[str, QLabel] = {}
        layout = QGridLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        definitions = (
            ("study", "Study Time"),
            ("reviews", "Vocabulary Review"),
            ("goals", "Goal Progress"),
        )
        for column, (key, title) in enumerate(definitions):
            title_label = QLabel(title)
            title_label.setObjectName("mutedText")
            value_label = QLabel("0")
            value_label.setObjectName("progressValue")
            self.values[key] = value_label
            layout.addWidget(title_label, 0, column)
            layout.addWidget(value_label, 1, column)

    def set_data(self, study_minutes: int, reviews: int, goal_rate: float) -> None:
        self.values["study"].setText(f"{study_minutes} min")
        self.values["reviews"].setText(str(reviews))
        self.values["goals"].setText(f"{goal_rate:g}%")
