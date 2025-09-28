from __future__ import annotations
"""
VenvCreatorTab – create a virtual environment from an existing Python.
"""

import sys
from pathlib import Path
from typing import Callable, Dict, List

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QTextEdit, QPushButton,
    QHBoxLayout, QFileDialog, QProgressBar, QComboBox
)

from to_exe import ICONS, CommandWorker, VENVS_FILE


class VenvCreatorTab(QWidget):
    def __init__(
        self,
        get_venvs: Callable[[], Dict[str, Path]],
        get_pythons: Callable[[], List[str]],      # ⇦ nouveau
        refresh_callback: Callable[[], None]
    ):
        super().__init__()
        self.get_venvs = get_venvs
        self.get_pythons = get_pythons             # stocké
        self.refresh_callback = refresh_callback
        self._workers: List[CommandWorker] = []
        self._build_ui()


    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        # target folder
        self.le_target = QLineEdit()
        self.le_target.setPlaceholderText(str(Path.home() / "myenv"))
        row = QHBoxLayout()
        row.addWidget(self.le_target)
        row.addWidget(QPushButton("…", clicked=self._browse_target))
        layout.addWidget(QLabel("Target folder:"))
        layout.addLayout(row)

        # base python (combo from existing venvs) + browse
        self.python_selector = QComboBox()
        self.refresh_python_selector()
        btn_refresh = QPushButton(ICONS["ref"])
        btn_refresh.clicked.connect(self.refresh_python_selector)
        btn_browse = QPushButton("…")
        btn_browse.clicked.connect(self._browse_python)
        row = QHBoxLayout()
        row.addWidget(self.python_selector)
        row.addWidget(btn_refresh)
        row.addWidget(btn_browse)
        layout.addWidget(QLabel("Base Python executable:"))
        layout.addLayout(row)

        # env name
        self.le_name = QLineEdit(); self.le_name.setPlaceholderText("env_name")
        layout.addWidget(QLabel("Environment name (for envs.txt):"))
        layout.addWidget(self.le_name)

        # create
        btn_create = QPushButton("Create venv")
        btn_create.clicked.connect(self._on_create)
        layout.addWidget(btn_create)

        # log & progress
        self.log = QTextEdit(readOnly=True); layout.addWidget(self.log)
        self.progress = QProgressBar(); self.progress.setRange(0, 0)
        self.progress.setTextVisible(False); self.progress.hide()
        layout.addWidget(self.progress)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def refresh_python_selector(self):
        current = self.python_selector.currentText()
        self.python_selector.blockSignals(True)
        self.python_selector.clear()
        for path in self.get_pythons():
            self.python_selector.addItem(path)
        idx = self.python_selector.findText(current)
        if idx >= 0:
            self.python_selector.setCurrentIndex(idx)
        self.python_selector.blockSignals(False)
        


    def _browse_target(self):
        d = QFileDialog.getExistingDirectory(self, "Select target directory", str(Path.home()))
        if d:
            self.le_target.setText(d)

    def _browse_python(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Python", str(Path.home()))
        if f:
            # add temporary custom entry
            if self.python_selector.findText(f) == -1:
                self.python_selector.addItem(f)
            self.python_selector.setCurrentText(f)

    # ------------------------------------------------------------------
    # Create action
    # ------------------------------------------------------------------
    def _on_create(self):
        target = Path(self.le_target.text().strip())
        python = Path(self.python_selector.currentText().strip()) if self.python_selector.currentText() else Path(sys.executable)
        name   = self.le_name.text().strip() or target.name

        if not python.exists():
            self.log.append(f"{ICONS['err']} Invalid python executable")
            return
        if target.exists() and any(target.iterdir()):
            self.log.append(f"{ICONS['warn']} Target directory not empty")
            return

        target.parent.mkdir(parents=True, exist_ok=True)
        cmd = [str(python), "-m", "venv", str(target)]
        self.log.append(f"{ICONS['run']} {' '.join(cmd)}")
        self.progress.show()

        worker = CommandWorker(cmd)
        worker.log.connect(self.log.append)
        worker.finished.connect(lambda: self._on_finished(worker, target, name))
        self._workers.append(worker)
        worker.start()

    def _on_finished(self, worker: CommandWorker, target: Path, name: str):
        self.progress.hide()
        self._workers.remove(worker)

        py_path = target / ("Scripts/python.exe" if (target / "Scripts").exists() else "bin/python")
        if py_path.exists():
            with Path(VENVS_FILE).open("a", encoding="utf-8") as fh:
                fh.write(f"{name} = {py_path}\n")
            self.log.append(f"{ICONS['ok']} Registered in {VENVS_FILE}")
            self.refresh_callback()
            self.refresh_python_selector()  # nouveau python dispo
        else:
            self.log.append(f"{ICONS['warn']} venv created, but python not found")
