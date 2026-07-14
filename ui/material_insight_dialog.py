"""Display-only material intelligence result with task creation action."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)

from services.ai.provider import MaterialInsight


class MaterialInsightDialog(QDialog):
    add_tasks_requested = pyqtSignal()

    def __init__(self, insight: MaterialInsight, parent=None) -> None:
        super().__init__(parent)
        self.insight = insight
        self.setWindowTitle("Material Intelligence")
        self.resize(620, 560)
        layout = QVBoxLayout(self)

        title = QLabel(insight.title)
        title.setObjectName("sectionTitle")
        layout.addWidget(title)
        layout.addWidget(QLabel(f"Difficulty: {insight.difficulty}"))
        layout.addWidget(QLabel("Summary"))
        summary = QTextBrowser()
        summary.setPlainText(insight.summary)
        summary.setMaximumHeight(140)
        layout.addWidget(summary)
        layout.addWidget(QLabel("Keywords: " + ", ".join(insight.keywords)))

        layout.addWidget(QLabel("Learning steps"))
        steps = QListWidget()
        steps.addItems(insight.learning_steps)
        layout.addWidget(steps)

        layout.addWidget(QLabel("Recommended tasks"))
        tasks = QListWidget()
        tasks.addItems(
            f"{item.title} · {item.subject} · {item.duration_minutes} min"
            for item in insight.recommended_tasks
        )
        layout.addWidget(tasks)

        self.add_tasks_button = QPushButton("Add Recommended Tasks")
        self.add_tasks_button.setObjectName("primaryButton")
        self.add_tasks_button.clicked.connect(self._request_tasks)
        layout.addWidget(self.add_tasks_button)
        close_buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close_buttons.rejected.connect(self.reject)
        layout.addWidget(close_buttons)

    def _request_tasks(self) -> None:
        self.add_tasks_button.setEnabled(False)
        self.add_tasks_requested.emit()
