"""StudyOS AI user interface package."""

from config.qt_runtime import prepare_qt_runtime


# This also protects direct imports such as ``from ui.main_window import ...``.
prepare_qt_runtime()
