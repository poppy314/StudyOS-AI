"""Dashboard growth level and XP badge."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout

from services.growth_service import GrowthLevel


class GrowthBadge(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("growthCard")
        self.level_label = QLabel("Lv1 Beginner")
        self.level_label.setObjectName("growthLevel")
        self.xp_label = QLabel("0 XP")
        self.xp_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)

        header = QHBoxLayout()
        header.addWidget(self.level_label)
        header.addStretch()
        header.addWidget(self.xp_label)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.addLayout(header)
        layout.addWidget(self.progress)

    def set_growth(self, growth: GrowthLevel) -> None:
        self.level_label.setText(f"Lv{growth.level} {growth.name}")
        self.xp_label.setText(f"{growth.total_xp} XP")
        self.progress.setValue(growth.progress_percent)
