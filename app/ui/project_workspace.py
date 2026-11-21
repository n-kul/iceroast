from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QListWidget, QListWidgetItem, QPushButton, QLabel, QTabWidget,
    QTableWidget, QTableWidgetItem, QMessageBox, QInputDialog,
    QFormLayout, QDialog, QLineEdit, QTextEdit, QComboBox,
    QDialogButtonBox, QHeaderView
)

from app.database.database import Database


class TextEntryDialog(QDialog):
    """Small reusable dialog for entering a set of labelled text fields."""

    def __init__(self, title, fields, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(440)
        self.inputs = {}

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        for key, label, multiline in fields:
            if multiline:
                widget = QTextEdit()
                widget.setFixedHeight(90)
            else:
                widget = QLineEdit()
            self.inputs[key] = widget
            form.addRow(label, widget)

        layout.addLayout(form)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self):
        result = {}
        for key, widget in self.inputs.items():
            if isinstance(widget, QTextEdit):
                result[key] = widget.toPlainText().strip()
            else:
                result[key] = widget.text().strip()
        return result


class ProjectWorkspace(QMainWindow):
    """Local engineering project workspace backed by the ICEROAST SQLite DB."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = Database()
        self.active_project_id = None
        self.setWindowTitle("ICEROAST | Project Workspace")
        self.resize(1180, 760)
        self._build_ui()
        self._apply_style()
        self.refresh_projects()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("PROJECT WORKSPACE")
        title.setObjectName("pageTitle")
        subtitle = QLabel("STRUCTURED ENGINEERING DATA")
        subtitle.setObjectName("pageSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        self.project_name_label = QLabel("No project selected")
        self.project_name_label.setObjectName("projectName")
        header.addWidget(self.project_name_label)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Project navigation
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("PROJECTS"))

        self.project_list = QListWidget()
        self.project_list.currentItemChanged.connect(self._project_selected)
        left_layout.addWidget(self.project_list, 1)

        self.add_project_button = QPushButton("+ New Project")
        self.add_project_button.clicked.connect(self.add_project)
        left_layout.addWidget(self.add_project_button)
        left.setMinimumWidth(210)
        left.setMaximumWidth(280)
        splitter.addWidget(left)

        # Main project view
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)

        self.tabs = QTabWidget()
        self.overview_table = self._make_table(
            ["Metric", "Count / Status"]
        )
        self.subsystems_table = self._make_table(
            ["Subsystem", "Description", "ID"]
        )
        self.components_table = self._make_table(
            ["Component", "Subsystem", "Part number", "Manufacturer", "Description"]
        )
        self.requirements_table = self._make_table(
            ["ID", "Title", "Subsystem", "Priority", "Status", "Verification"]
        )
        self.interfaces_table = self._make_table(
            ["Interface", "Source", "Destination", "Type", "Specification"]
        )
        self.verification_table = self._make_table(
            ["Requirement ID", "Method", "Result", "Evidence", "Notes"]
        )

        self.tabs.addTab(self.overview_table, "Overview")
        self.tabs.addTab(self.subsystems_table, "Subsystems")
        self.tabs.addTab(self.components_table, "Components")
        self.tabs.addTab(self.requirements_table, "Requirements")
        self.tabs.addTab(self.interfaces_table, "Interfaces")
        self.tabs.addTab(self.verification_table, "Verification")
        right_layout.addWidget(self.tabs, 1)

        action_row = QHBoxLayout()
        self.add_subsystem_button = QPushButton("+ Subsystem")
        self.add_component_button = QPushButton("+ Component")
        self.add_requirement_button = QPushButton("+ Requirement")
        self.add_interface_button = QPushButton("+ Interface")
        self.refresh_button = QPushButton("Refresh")

        self.add_subsystem_button.clicked.connect(self.add_subsystem)
        self.add_component_button.clicked.connect(self.add_component)
        self.add_requirement_button.clicked.connect(self.add_requirement)
        self.add_interface_button.clicked.connect(self.add_interface)
        self.refresh_button.clicked.connect(self.refresh_active_project)

        for button in (
            self.add_subsystem_button,
            self.add_component_button,
            self.add_requirement_button,
            self.add_interface_button,
            self.refresh_button,
        ):
            action_row.addWidget(button)

        right_layout.addLayout(action_row)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, 1)

        self._set_project_actions_enabled(False)

    def _make_table(self, headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        table.horizontalHeader().setStretchLastSection(True)
        return table

    def _apply_style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #101116;
                color: #e7e9ee;
                font-family: Segoe UI;
                font-size: 13px;
            }
            QLabel#pageTitle {
                font-size: 22px;
                font-weight: bold;
            }
            QLabel#pageSubtitle {
                color: #858b98;
                font-size: 10px;
                letter-spacing: 2px;
            }
            QLabel#projectName {
                color: #e99553;
                font-size: 15px;
                font-weight: bold;
            }
            QListWidget, QTableWidget {
                background: #171a21;
                alternate-background-color: #1d2028;
                border: 1px solid #30343d;
                border-radius: 8px;
                gridline-color: #30343d;
            }
            QListWidget::item {
                padding: 9px;
                border-radius: 5px;
            }
            QListWidget::item:selected {
                background: #34303a;
                border-left: 3px solid #df7d35;
            }
            QHeaderView::section {
                background: #252832;
                color: #e7e9ee;
                padding: 8px;
                border: none;
                border-right: 1px solid #383d48;
            }
            QTabWidget::pane {
                border: 1px solid #30343d;
                border-radius: 8px;
                background: #15171e;
            }
            QTabBar::tab {
                background: #20232b;
                padding: 9px 14px;
                margin-right: 3px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background: #34303a;
                color: #ffffff;
            }
            QPushButton {
                background: #df7d35;
                color: white;
                border: none;
                border-radius: 7px;
                padding: 9px 12px;
                font-weight: bold;
            }
            QPushButton:hover { background: #ed9149; }
            QPushButton:disabled { background: #55545a; color: #aaa; }
            QLineEdit, QTextEdit, QComboBox {
                background: #20232b;
                color: #e7e9ee;
                border: 1px solid #383d48;
                border-radius: 6px;
                padding: 7px;
            }
        """)

    def _set_project_actions_enabled(self, enabled):
        for button in (
            self.add_subsystem_button,
            self.add_component_button,
            self.add_requirement_button,
            self.add_interface_button,
            self.refresh_button,
        ):
            button.setEnabled(enabled)

    def refresh_projects(self):
        selected_id = self.active_project_id
        self.project_list.blockSignals(True)
        self.project_list.clear()
        projects = self.db.list_projects()

        selected_item = None
        for project in projects:
            item = QListWidgetItem(project["name"])
            item.setData(Qt.ItemDataRole.UserRole, project["id"])
            self.project_list.addItem(item)
            if project["id"] == selected_id:
                selected_item = item

        if selected_item is not None:
            self.project_list.setCurrentItem(selected_item)
        elif self.project_list.count():
            self.project_list.setCurrentRow(0)
        else:
            self.active_project_id = None
            self.project_name_label.setText("No project selected")
            self._set_project_actions_enabled(False)
            self._clear_tables()

        self.project_list.blockSignals(False)

        current = self.project_list.currentItem()
        if current is not None:
            self._load_project(current.data(Qt.ItemDataRole.UserRole))

    def _project_selected(self, current, previous):
        if current is not None:
            self._load_project(current.data(Qt.ItemDataRole.UserRole))

    def _load_project(self, project_id):
        project = self.db.get_project(project_id)
        if not project:
            return

        self.active_project_id = project_id
        self.project_name_label.setText(project["name"])
        self._set_project_actions_enabled(True)

        subsystems = self.db.list_subsystems(project_id)
        components = self.db.list_components(project_id)
        requirements = self.db.list_requirements(project_id)
        interfaces = self.db.list_interfaces(project_id)

        self._populate(self.subsystems_table, [
            [s["name"], s["description"], s["id"]]
            for s in subsystems
        ])
        self._populate(self.components_table, [
            [
                c["name"], c["subsystem_name"] or "Unassigned",
                c["part_number"], c["manufacturer"], c["description"]
            ]
            for c in components
        ])
        self._populate(self.requirements_table, [
            [
                r["requirement_key"], r["title"],
                r["subsystem_name"] or "Unassigned",
                r["priority"], r["status"], r["verification_method"]
            ]
            for r in requirements
        ])
        self._populate(self.interfaces_table, [
            [
                i["name"], i["source_component_name"] or "TBD",
                i["destination_component_name"] or "TBD",
                i["interface_type"], i["specification"]
            ]
            for i in interfaces
        ])

        verification_rows = []
        for requirement in requirements:
            records = self.db.list_verification_records(requirement["id"])
            for record in records:
                verification_rows.append([
                    requirement["requirement_key"],
                    record["method"],
                    record["result"],
                    record["evidence_reference"],
                    record["notes"],
                ])
        self._populate(self.verification_table, verification_rows)

        overview_rows = [
            ["Description", project["description"] or "Not provided"],
            ["Project status", project["status"]],
            ["Subsystems", str(len(subsystems))],
            ["Components", str(len(components))],
            ["Requirements", str(len(requirements))],
            ["Interfaces", str(len(interfaces))],
            ["Verification records", str(len(verification_rows))],
        ]
        self._populate(self.overview_table, overview_rows)

    def _populate(self, table, rows):
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                item = QTableWidgetItem(str(value if value is not None else ""))
                item.setToolTip(item.text())
                table.setItem(row_index, column_index, item)

    def _clear_tables(self):
        for table in (
            self.overview_table, self.subsystems_table,
            self.components_table, self.requirements_table,
            self.interfaces_table, self.verification_table,
        ):
            table.setRowCount(0)

    def refresh_active_project(self):
        if self.active_project_id:
            self._load_project(self.active_project_id)

    def add_project(self):
        dialog = TextEntryDialog(
            "Create project",
            [
                ("name", "Project name", False),
                ("description", "Description", True),
            ],
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        values = dialog.values()
        if not values["name"]:
            QMessageBox.warning(self, "Missing name", "Enter a project name.")
            return

        project_id = self.db.create_project(
            values["name"], values["description"]
        )
        self.active_project_id = project_id
        self.refresh_projects()

    def _subsystem_options(self):
        return self.db.list_subsystems(self.active_project_id)

    def _component_options(self):
        return self.db.list_components(self.active_project_id)

    def _choose_subsystem(self, parent=None):
        subsystems = self._subsystem_options()
        if not subsystems:
            QMessageBox.information(
                self, "No subsystems",
                "Create a subsystem first, or leave this item unassigned."
            )
            return None

        names = ["Unassigned"] + [s["name"] for s in subsystems]
        choice, accepted = QInputDialog.getItem(
            self, "Select subsystem", "Subsystem:", names, 0, False
        )
        if not accepted or choice == "Unassigned":
            return None

        return next(s["id"] for s in subsystems if s["name"] == choice)

    def add_subsystem(self):
        if not self.active_project_id:
            return

        dialog = TextEntryDialog(
            "Add subsystem",
            [
                ("name", "Subsystem name", False),
                ("description", "Description", True),
            ],
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        values = dialog.values()
        if not values["name"]:
            QMessageBox.warning(self, "Missing name", "Enter a subsystem name.")
            return

        try:
            self.db.add_subsystem(
                self.active_project_id, values["name"], values["description"]
            )
            self.refresh_active_project()
        except Exception as error:
            QMessageBox.critical(self, "Could not add subsystem", str(error))

    def add_component(self):
        if not self.active_project_id:
            return

        dialog = TextEntryDialog(
            "Add component",
            [
                ("name", "Component name", False),
                ("part_number", "Part number", False),
                ("manufacturer", "Manufacturer", False),
                ("description", "Description", True),
            ],
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        values = dialog.values()
        if not values["name"]:
            QMessageBox.warning(self, "Missing name", "Enter a component name.")
            return

        subsystem_id = self._choose_subsystem()
        try:
            self.db.add_component(
                self.active_project_id,
                values["name"],
                subsystem_id,
                values["part_number"],
                values["manufacturer"],
                values["description"],
            )
            self.refresh_active_project()
        except Exception as error:
            QMessageBox.critical(self, "Could not add component", str(error))

    def add_requirement(self):
        if not self.active_project_id:
            return

        dialog = TextEntryDialog(
            "Add requirement",
            [
                ("key", "Requirement ID", False),
                ("title", "Title", False),
                ("description", "Shall statement / description", True),
                ("rationale", "Rationale", True),
                ("verification", "Verification method", False),
            ],
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        values = dialog.values()
        if not values["key"] or not values["title"] or not values["description"]:
            QMessageBox.warning(
                self, "Missing information",
                "Requirement ID, title and description are required."
            )
            return

        subsystem_id = self._choose_subsystem()
        priority, ok = QInputDialog.getItem(
            self, "Requirement priority", "Priority:",
            ["low", "medium", "high", "critical"], 1, False
        )
        if not ok:
            return

        try:
            self.db.add_requirement(
                self.active_project_id,
                values["key"],
                values["title"],
                values["description"],
                subsystem_id=subsystem_id,
                rationale=values["rationale"],
                priority=priority,
                verification_method=values["verification"] or "TBD",
            )
            self.refresh_active_project()
        except Exception as error:
            QMessageBox.critical(self, "Could not add requirement", str(error))

    def add_interface(self):
        if not self.active_project_id:
            return

        dialog = TextEntryDialog(
            "Add interface",
            [
                ("name", "Interface name", False),
                ("type", "Interface type (I2C, SPI, UART...)", False),
                ("specification", "Specification / constraints", True),
            ],
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        values = dialog.values()
        if not values["name"]:
            QMessageBox.warning(self, "Missing name", "Enter an interface name.")
            return

        components = self._component_options()
        component_names = ["TBD"] + [c["name"] for c in components]

        source_name, ok = QInputDialog.getItem(
            self, "Interface source", "Source component:",
            component_names, 0, False
        )
        if not ok:
            return

        destination_name, ok = QInputDialog.getItem(
            self, "Interface destination", "Destination component:",
            component_names, 0, False
        )
        if not ok:
            return

        source_id = next(
            (c["id"] for c in components if c["name"] == source_name), None
        )
        destination_id = next(
            (c["id"] for c in components if c["name"] == destination_name), None
        )

        try:
            self.db.add_interface(
                self.active_project_id,
                values["name"],
                source_id,
                destination_id,
                values["type"] or "other",
                values["specification"],
            )
            self.refresh_active_project()
        except Exception as error:
            QMessageBox.critical(self, "Could not add interface", str(error))
