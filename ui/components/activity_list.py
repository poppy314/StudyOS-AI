"""Recent learning activity list component."""

from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from services.statistics_service import RecentActivity


class ActivityList(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.items_layout = QVBoxLayout(self)
        self.items_layout.setContentsMargins(0, 0, 0, 0)
        self.items_layout.setSpacing(10)

    def set_activities(self, activities: list[RecentActivity]) -> None:
        self._clear()
        if not activities:
            label = QLabel("Start your first learning session")
            label.setObjectName("mutedText")
            self.items_layout.addWidget(label)
            return
        for activity in activities:
            self.items_layout.addWidget(self._activity_card(activity))

    def item_count(self) -> int:
        return self.items_layout.count()

    def _clear(self) -> None:
        while self.items_layout.count():
            item = self.items_layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()

    @staticmethod
    def _activity_card(activity: RecentActivity) -> QFrame:
        card = QFrame()
        card.setObjectName("activityCard")
        date_label = QLabel(activity.occurred_at.strftime("%m-%d"))
        date_label.setObjectName("activityDate")
        type_label = QLabel(activity.activity_type)
        type_label.setObjectName("goalTitle")
        detail_label = QLabel(f"{activity.title} · {activity.detail}")
        detail_label.setObjectName("mutedText")

        layout = QHBoxLayout(card)
        layout.addWidget(date_label)
        layout.addWidget(type_label)
        layout.addWidget(detail_label, 1)
        return card
