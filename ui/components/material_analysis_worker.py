"""Qt worker that isolates synchronous material analysis from the UI thread."""

from PyQt6.QtCore import QObject, pyqtSignal, pyqtSlot

from services.material_ai_service import MaterialAIService


class MaterialAnalysisWorker(QObject):
    finished = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, service: MaterialAIService, material_id: int) -> None:
        super().__init__()
        self.service = service
        self.material_id = material_id

    @pyqtSlot()
    def run(self) -> None:
        try:
            self.finished.emit(self.service.analyze_material(self.material_id))
        except Exception:
            self.failed.emit("Material analysis could not be completed.")
