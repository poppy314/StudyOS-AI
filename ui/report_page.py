"""Growth report preview and Markdown export page."""

from PyQt6.QtWidgets import QFileDialog, QLabel, QMessageBox, QPushButton, QTextBrowser, QVBoxLayout, QWidget
from services.report_service import ReportService


class ReportPage(QWidget):
    def __init__(self, service: ReportService) -> None:
        super().__init__(); self.service = service
        title = QLabel("Growth Report"); title.setObjectName("pageTitle")
        self.preview = QTextBrowser()
        export = QPushButton("Export Markdown"); export.setObjectName("primaryButton"); export.clicked.connect(self.export_markdown)
        layout = QVBoxLayout(self); layout.setContentsMargins(32, 28, 32, 28); layout.addWidget(title); layout.addWidget(self.preview, 1); layout.addWidget(export)

    def refresh(self) -> None:
        self.preview.setMarkdown(self.service.generate_markdown())

    def export_markdown(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export Growth Report", "studyos-growth-report.md", "Markdown (*.md)")
        if not path: return
        try: self.service.export_markdown(path)
        except OSError: QMessageBox.warning(self, "Export failed", "The report could not be saved.")
