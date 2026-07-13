"""First-run user profile setup dialog."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
)

from services.study_service import DEFAULT_GOAL_TITLES, StudyService


class OnboardingDialog(QDialog):
    """Collect the local user's profile and initial learning goals."""

    def __init__(self, study_service: StudyService, parent=None) -> None:
        super().__init__(parent)
        self.study_service = study_service
        self.setWindowTitle("Welcome to StudyOS AI")
        self.setMinimumWidth(520)
        self.setModal(True)
        self._build_ui()

    def _build_ui(self) -> None:
        heading = QLabel("Set up your personal learning workspace")
        heading.setObjectName("onboardingHeading")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Your name")

        self.daily_hours_input = QDoubleSpinBox()
        self.daily_hours_input.setRange(0.5, 24.0)
        self.daily_hours_input.setSingleStep(0.5)
        self.daily_hours_input.setValue(2.0)
        self.daily_hours_input.setSuffix(" hours")

        self.goals_input = QTextEdit()
        self.goals_input.setPlainText("\n".join(DEFAULT_GOAL_TITLES))
        self.goals_input.setPlaceholderText("One goal per line")
        self.goals_input.setMinimumHeight(130)

        form = QFormLayout()
        form.addRow("User name", self.name_input)
        form.addRow("Daily learning time", self.daily_hours_input)
        form.addRow("Summer goals", self.goals_input)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Start learning")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)
        layout.addWidget(heading)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _save(self) -> None:
        goal_titles = self.goals_input.toPlainText().splitlines()
        try:
            self.study_service.initialize_user(
                name=self.name_input.text(),
                daily_hours=self.daily_hours_input.value(),
                goal_titles=goal_titles,
            )
        except ValueError as error:
            QMessageBox.warning(self, "Cannot save profile", str(error))
            return
        self.accept()
