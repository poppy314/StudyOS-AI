"""Main application shell and navigation."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import AppSettings, settings
from services.growth_service import GrowthService
from services.planner_service import PlannerService
from services.material_ai_service import MaterialAIService
from services.statistics_service import StatisticsService
from services.study_room_service import StudyRoomService
from services.study_service import StudyService
from services.task_service import TaskService
from services.vocabulary_service import VocabularyService
from services.settings_service import SettingsService
from services.report_service import ReportService
from services.backup_service import BackupService
from services.data_export_service import DataExportService
from services.demo_data_service import DemoDataService
from ui.dashboard_page import DashboardPage
from ui.goals_page import GoalsPage
from ui.onboarding_dialog import OnboardingDialog
from ui.planner_page import PlannerPage
from ui.study_room_page import StudyRoomPage
from ui.statistics_page import StatisticsPage
from ui.tasks_page import TasksPage
from ui.vocabulary_page import VocabularyPage
from ui.settings_page import SettingsPage
from ui.report_page import ReportPage


class MainWindow(QMainWindow):
    """Top-level StudyOS AI window with persistent left navigation."""

    NAVIGATION_ITEMS = (
        "Dashboard",
        "Planner",
        "Tasks",
        "Goals",
        "Vocabulary",
        "Study Room",
        "Projects",
        "Statistics",
        "Report",
        "Settings",
    )

    def __init__(
        self,
        study_service: StudyService,
        vocabulary_service: VocabularyService,
        study_room_service: StudyRoomService,
        growth_service: GrowthService,
        statistics_service: StatisticsService,
        task_service: TaskService,
        planner_service: PlannerService,
        material_ai_service: MaterialAIService,
        settings_service: SettingsService,
        report_service: ReportService,
        backup_service: BackupService,
        export_service: DataExportService,
        demo_service: DemoDataService,
        app_settings: AppSettings = settings,
    ) -> None:
        super().__init__()
        self.study_service = study_service
        self.vocabulary_service = vocabulary_service
        self.study_room_service = study_room_service
        self.growth_service = growth_service
        self.statistics_service = statistics_service
        self.task_service = task_service
        self.planner_service = planner_service
        self.material_ai_service = material_ai_service
        self.settings_service = settings_service
        self.report_service = report_service
        self.backup_service = backup_service
        self.export_service = export_service
        self.demo_service = demo_service
        self.app_settings = app_settings
        self.startup_cancelled = False
        self.navigation_buttons: dict[str, QPushButton] = {}
        self._configure_window()
        self._build_ui()
        self._apply_styles()
        self._run_first_start_setup()

    def _configure_window(self) -> None:
        self.setWindowTitle(self.app_settings.app_name)
        self.resize(
            self.app_settings.window_width,
            self.app_settings.window_height,
        )
        self.setMinimumSize(860, 560)

    def _build_ui(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_sidebar())

        self.pages = QStackedWidget()
        self.dashboard_page = DashboardPage(
            self.study_service, self.growth_service, self.task_service
        )
        self.planner_page = PlannerPage(self.planner_service)
        self.tasks_page = TasksPage(self.task_service)
        self.goals_page = GoalsPage(self.study_service)
        self.vocabulary_page = VocabularyPage(self.vocabulary_service)
        self.study_room_page = StudyRoomPage(
            self.study_room_service, self.material_ai_service
        )
        self.statistics_page = StatisticsPage(self.statistics_service)
        self.report_page = ReportPage(self.report_service)
        self.settings_page = SettingsPage(
            self.settings_service, self.backup_service,
            self.export_service, self.demo_service,
        )
        self.goals_page.goals_changed.connect(self.dashboard_page.refresh)
        self.planner_page.tasks_created.connect(self.dashboard_page.refresh)
        self.tasks_page.tasks_changed.connect(self.dashboard_page.refresh)
        self.study_room_page.tasks_created.connect(self.dashboard_page.refresh)
        self.study_room_page.tasks_created.connect(self.tasks_page.refresh)
        self.settings_page.settings_changed.connect(self.dashboard_page.refresh)
        self.settings_page.settings_changed.connect(self.report_page.refresh)
        self.settings_page.data_changed.connect(self._refresh_data_pages)
        self.pages.addWidget(self.dashboard_page)
        self.pages.addWidget(self.planner_page)
        self.pages.addWidget(self.tasks_page)
        self.pages.addWidget(self.goals_page)
        self.pages.addWidget(self.vocabulary_page)
        self.pages.addWidget(self.study_room_page)
        self.pages.addWidget(self.statistics_page)
        self.pages.addWidget(self.report_page)
        self.pages.addWidget(self.settings_page)
        root_layout.addWidget(self.pages, 1)

        self.setCentralWidget(root)
        self._show_page("Dashboard")

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)

        brand = QLabel("StudyOS AI")
        brand.setObjectName("brand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 24, 14, 20)
        layout.setSpacing(8)
        layout.addWidget(brand)
        layout.addSpacing(20)

        for name in self.NAVIGATION_ITEMS:
            button = QPushButton(name)
            button.setObjectName("navButton")
            implemented_pages = (
                "Dashboard",
                "Planner",
                "Tasks",
                "Goals",
                "Vocabulary",
                "Study Room",
                "Statistics",
                "Report",
                "Settings",
            )
            button.setCheckable(name in implemented_pages)
            button.setEnabled(name in implemented_pages)
            button.clicked.connect(lambda checked=False, page=name: self._show_page(page))
            self.navigation_buttons[name] = button
            layout.addWidget(button)

        layout.addStretch()
        version = QLabel(f"Version {self.app_settings.app_version}")
        version.setObjectName("sidebarVersion")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)
        return sidebar

    def _show_page(self, name: str) -> None:
        page_indexes = {
            "Dashboard": 0,
            "Planner": 1,
            "Tasks": 2,
            "Goals": 3,
            "Vocabulary": 4,
            "Study Room": 5,
            "Statistics": 6,
            "Report": 7,
            "Settings": 8,
        }
        if name not in page_indexes:
            return
        self.pages.setCurrentIndex(page_indexes[name])
        for button_name, button in self.navigation_buttons.items():
            if button.isCheckable():
                button.setChecked(button_name == name)
        if name == "Dashboard":
            self.dashboard_page.refresh()
        elif name == "Planner":
            self.planner_page.refresh()
        elif name == "Tasks":
            self.tasks_page.refresh()
        elif name == "Goals":
            self.goals_page.refresh()
        elif name == "Vocabulary":
            self.vocabulary_page.refresh()
        elif name == "Study Room":
            self.study_room_page.refresh()
        elif name == "Statistics":
            self.statistics_page.refresh()
        elif name == "Report":
            self.report_page.refresh()
        elif name == "Settings":
            self.settings_page.refresh()

    def _run_first_start_setup(self) -> None:
        if self.study_service.get_user() is not None:
            return
        dialog = OnboardingDialog(self.study_service, self)
        if dialog.exec() == OnboardingDialog.DialogCode.Accepted:
            self.dashboard_page.refresh()
            self.goals_page.refresh()
            self.settings_page.refresh()
            self.report_page.refresh()
        else:
            self.startup_cancelled = True

    def _refresh_data_pages(self) -> None:
        self.dashboard_page.refresh()
        self.goals_page.refresh()
        self.vocabulary_page.refresh()
        self.tasks_page.refresh()
        self.study_room_page.refresh()
        self.statistics_page.refresh()
        self.report_page.refresh()

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget { background: #f5f7fb; color: #1f2937; }
            #sidebar { background: #172033; }
            #brand { color: white; font-size: 20px; font-weight: 700; }
            #sidebarVersion { color: #718096; }
            #navButton {
                color: #cbd5e1; background: transparent; border: 0;
                border-radius: 7px; padding: 11px 12px; text-align: left;
            }
            #navButton:hover:enabled { background: #24324a; color: white; }
            #navButton:checked { background: #4f6df5; color: white; }
            #navButton:disabled { color: #556176; }
            #pageTitle { font-size: 25px; font-weight: 700; }
            #sectionTitle { font-size: 18px; font-weight: 600; }
            #statCard, #goalCard, #activityCard, #growthCard, #progressCard,
            #plannerCard {
                background: white; border: 1px solid #e5e9f2; border-radius: 10px;
            }
            #statValue { font-size: 25px; font-weight: 700; color: #4f6df5; }
            #progressValue { font-size: 20px; font-weight: 700; color: #304ac2; }
            #growthCard { background: #eef2ff; border-color: #dce4ff; }
            #growthLevel { font-size: 20px; font-weight: 700; color: #304ac2; }
            #activityDate { color: #4f6df5; font-weight: 600; min-width: 45px; }
            #plannerPriority { color: #d97706; font-weight: 600; }
            #goalTitle { font-weight: 600; }
            #reviewCard {
                background: white; border: 1px solid #e5e9f2; border-radius: 12px;
            }
            #wordCardButton {
                background: #f8faff; border: 1px solid #dce4ff;
                border-radius: 10px; font-size: 30px; font-weight: 700;
            }
            #forgotButton { background: #fee2e2; color: #991b1b; padding: 9px; }
            #vagueButton { background: #fef3c7; color: #92400e; padding: 9px; }
            #masteredButton { background: #dcfce7; color: #166534; padding: 9px; }
            #mutedText { color: #718096; }
            #onboardingHeading { font-size: 19px; font-weight: 700; }
            QPushButton#primaryButton {
                background: #4f6df5; color: white; border: 0;
                border-radius: 6px; padding: 8px 18px;
            }
            QPushButton#primaryButton:hover { background: #3f5bd8; }
            QLineEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QComboBox {
                background: white; border: 1px solid #d7dce5;
                border-radius: 5px; padding: 6px;
            }
            QTableWidget { background: white; border: 1px solid #e5e9f2; }
            QHeaderView::section { background: #edf1f7; padding: 7px; border: 0; }
            """
        )
