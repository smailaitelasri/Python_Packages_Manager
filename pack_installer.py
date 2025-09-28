from __future__ import annotations

"""pack_installer.py — InstallerTab avec barre de progression + bouton « Show ».

Nouveautés :
────────────
• Ajout d’un bouton **Show** permettant d’afficher les infos d’un package
  ( `pip show <pkg>` ) ou la liste complète (`pip list`) si aucun nom n’est
  saisi.
• Les boutons **Install** et **Show** partagent la même barre de progression.
"""

from pathlib import Path
from typing import Callable, Dict, List

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QComboBox,
    QHBoxLayout,
    QProgressBar,
    QCompleter,
)

from to_exe import ICONS, CommandWorker


class InstallerTab(QWidget):
    """Tab responsible for installing packages via pip in selected virtualenv."""

    def __init__(self, get_venvs: Callable[[], Dict[str, Path]], refresh: Callable[[], None]):
        super().__init__()
        self.get_venvs = get_venvs
        self.ask_refresh = refresh
        self._workers: List[CommandWorker] = []
        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Venv selector + refresh
        self.venv_selector = QComboBox()
        btn_refresh = QPushButton(ICONS["ref"])
        btn_refresh.clicked.connect(self.ask_refresh)
        row = QHBoxLayout(); row.addWidget(self.venv_selector); row.addWidget(btn_refresh)
        layout.addWidget(QLabel("Virtual environment:")); layout.addLayout(row)

        # Packages entry
        self.pkg_edit = QLineEdit(); self.pkg_edit.setPlaceholderText("numpy, pandas==2.2.0")
        layout.addWidget(QLabel("Packages:")); layout.addWidget(self.pkg_edit)

        # Action buttons (Install & Show)
        btn_install = QPushButton("Install")
        btn_install.clicked.connect(self._on_install)
        btn_show = QPushButton("Show")
        btn_show.clicked.connect(self._on_show)
        row_btn = QHBoxLayout(); row_btn.addWidget(btn_install); row_btn.addWidget(btn_show)
        layout.addLayout(row_btn)

        # Log output
        self.log = QTextEdit(readOnly=True)
        layout.addWidget(self.log)

        # Progress bar indeterminate
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.hide()
        layout.addWidget(self.progress)

        # Completer on pkg_edit
        self.pkg_edit.setCompleter(QCompleter())

        self.update_venv_list()

    # ------------------------------------------------------------------
    # Update venv list (called by parent)
    # ------------------------------------------------------------------
    def update_venv_list(self):
        current = self.venv_selector.currentText()
        self.venv_selector.blockSignals(True)
        self.venv_selector.clear()
        for name in self.get_venvs().keys():
            self.venv_selector.addItem(name)
        idx = self.venv_selector.findText(current)
        if idx >= 0:
            self.venv_selector.setCurrentIndex(idx)
        self.venv_selector.blockSignals(False)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _on_install(self):
        self._execute_pip(subcommand="install")

    def _on_show(self):
        """Show package info or list all installed packages."""
        self._execute_pip(subcommand="show", fallback_list=True)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _execute_pip(self, subcommand: str, fallback_list: bool = False):
        """Run `pip subcommand packages...` in selected env.

        If *fallback_list* and no package provided, uses `pip list` instead.
        """
        venv_name = self.venv_selector.currentText()
        python_path = self.get_venvs().get(venv_name)
        if not python_path:
            self.log.append(f"{ICONS['err']} Invalid venv selection")
            return
        pkgs = [p.strip() for p in self.pkg_edit.text().split(',') if p.strip()]
        if fallback_list and not pkgs:
            cmd = [str(python_path), "-m", "pip", "list"]
        else:
            if not pkgs:
                self.log.append(f"{ICONS['warn']} No packages specified")
                return
            cmd = [str(python_path), "-m", "pip", subcommand, *pkgs]
        self._run(cmd)

    def _run(self, cmd: List[str]):
        self.log.append(f"{ICONS['run']} {' '.join(cmd)}")
        self.progress.show()

        worker = CommandWorker(cmd)
        worker.log.connect(self.log.append)
        worker.finished.connect(lambda: (self.progress.hide(), self._workers.remove(worker)))
        self._workers.append(worker)
        worker.start()