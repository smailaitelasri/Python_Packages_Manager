from __future__ import annotations

"""NuitkaTab + shared utilities (ICONS / CommandWorker / load_venvs_txt).
Correctifs :
• boucle data : `cmd.append(...)` + variable correcte `data`.
• boucle plugins : utilise `cmd.extend(["--enable-plugin", plug])` (plus conforme).
• robustesse : vérifie si dossier sortie existe, sinon le crée.
"""

from pathlib import Path
from typing import Callable, Dict, List

from PyQt5.QtCore import pyqtSignal, QObject, QProcess
from PyQt5.QtWidgets import QProgressBar

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QLineEdit,
    QTextEdit,
    QPushButton,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QCheckBox,
    QCompleter,
)

VENVS_FILE = "envs.txt"
ICONS = {"ok": "✅", "err": "❌", "warn": "⚠️", "run": "🚀", "ref": "🔄"}


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def load_venvs_txt(path: str | Path = VENVS_FILE) -> Dict[str, Path]:
    mapping: Dict[str, Path] = {}
    p = Path(path)
    if not p.exists():
        return mapping
    for line in p.read_text(encoding="utf-8").splitlines():
        if not (line := line.strip()) or line.startswith("#") or "=" not in line:
            continue
        k, v = (s.strip() for s in line.split("=", 1))
        mapping[k] = Path(v)
    return mapping


class CommandWorker(QObject):
    """Generic async runner with robust decoding."""

    log = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, cmd: List[str]):
        super().__init__()
        self.proc = QProcess()
        self.proc.setProgram(cmd[0])
        self.proc.setArguments(cmd[1:])
        self.proc.readyReadStandardOutput.connect(self._out)
        self.proc.readyReadStandardError.connect(self._err)
        self.proc.finished.connect(self._done)

    @staticmethod
    def _dec(buf: bytes) -> str:
        try:
            return buf.decode("utf-8")
        except UnicodeDecodeError:
            return buf.decode("latin-1", errors="replace")

    def _out(self):
        txt = self._dec(bytes(self.proc.readAllStandardOutput())).rstrip()
        if txt:
            self.log.emit(txt)

    def _err(self):
        txt = self._dec(bytes(self.proc.readAllStandardError())).rstrip()
        if txt:
            self.log.emit(txt)

    def _done(self, code: int, _):
        emoji = ICONS["ok"] if code == 0 else ICONS["err"]
        self.log.emit(f"{emoji} Exit code {code}")
        self.finished.emit()

    def start(self):
        self.proc.start()


# ---------------------------------------------------------------------------
# GUI Tab
# ---------------------------------------------------------------------------

class NuitkaTab(QWidget):
    """Tab that lets user build an EXE from a Python script using Nuitka."""

    def __init__(self, get_venvs: Callable[[], Dict[str, Path]]):
        super().__init__()
        self.get_venvs = get_venvs
        self._workers: List[CommandWorker] = []
        self._build_ui()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Python exe selector
        self.python_selector = QComboBox()
        btn_refresh = QPushButton(ICONS["ref"])
        btn_refresh.clicked.connect(self.update_python_list)
        row = QHBoxLayout(); row.addWidget(self.python_selector); row.addWidget(btn_refresh)
        layout.addWidget(QLabel("Python with Nuitka:")); layout.addLayout(row)

        # Script path
        self.le_script = QLineEdit(); self.le_script.setPlaceholderText("script.py")
        row = QHBoxLayout(); row.addWidget(self.le_script); row.addWidget(QPushButton("…", clicked=self._browse_script))
        layout.addWidget(QLabel("Script:")); layout.addLayout(row)

        # Output directory
        self.le_outdir = QLineEdit(); self.le_outdir.setPlaceholderText("build/")
        row = QHBoxLayout(); row.addWidget(self.le_outdir); row.addWidget(QPushButton("…", clicked=self._browse_outdir))
        layout.addWidget(QLabel("Output dir:")); layout.addLayout(row)

        # Mode + console option
        self.cb_mode = QComboBox(); self.cb_mode.addItems(["standalone", "onefile"])
        self.chk_console = QCheckBox("Disable console"); self.chk_console.setChecked(True)
        row = QHBoxLayout(); row.addWidget(QLabel("Mode:")); row.addWidget(self.cb_mode); row.addWidget(self.chk_console)
        layout.addLayout(row)

        # Plugins
        self.le_plugins = QLineEdit(); self.le_plugins.setPlaceholderText("pyqt5,numpy")
        layout.addWidget(QLabel("Plugins:")); layout.addWidget(self.le_plugins)

        # Data files
        self.le_data = QLineEdit(); self.le_data.setPlaceholderText("src/*.png=imgs;assets/*=assets")
        layout.addWidget(QLabel("Data files:")); layout.addWidget(self.le_data)

        # Icon
        self.le_icon = QLineEdit(); self.le_icon.setPlaceholderText("app.ico")
        row = QHBoxLayout(); row.addWidget(self.le_icon); row.addWidget(QPushButton("…", clicked=self._browse_icon))
        layout.addWidget(QLabel("Icon:")); layout.addLayout(row)

        # Extra args
        self.le_extra = QLineEdit(); self.le_extra.setPlaceholderText("--lto=yes, --include-package=numpy")
        layout.addWidget(QLabel("Extra args:")); layout.addWidget(self.le_extra)

        # Build button & log
        btn_build = QPushButton("Build")
        btn_build.clicked.connect(self._on_build)
        layout.addWidget(btn_build)

        self.log = QTextEdit(readOnly=True)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)      # on masque « 0 % »
        self.progress.setRange(0, 0)             # mode indéterminé (animation infinie)
        layout.addWidget(self.progress)
        self.progress.hide()                     # on la cache au repos
        layout.addWidget(self.log)


        # completers
        for le in (self.le_script, self.le_outdir, self.le_icon):
            le.setCompleter(QCompleter())

        self.update_python_list()

    # ------------------------------------------------------------------
    # Update helpers
    # ------------------------------------------------------------------
    def update_python_list(self):
        current = self.python_selector.currentText()
        self.python_selector.blockSignals(True)
        self.python_selector.clear()
        for path in self.get_venvs().values():
            self.python_selector.addItem(str(path))
        idx = self.python_selector.findText(current)
        if idx >= 0:
            self.python_selector.setCurrentIndex(idx)
        self.python_selector.blockSignals(False)

    # ------------------------------------------------------------------
    # File dialogs
    # ------------------------------------------------------------------
    def _browse_script(self):
        f, _ = QFileDialog.getOpenFileName(self, "Script", str(Path.home()), "Python (*.py)")
        if f:
            self.le_script.setText(f)

    def _browse_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "Output", str(Path.home()))
        if d:
            self.le_outdir.setText(d)

    def _browse_icon(self):
        f, _ = QFileDialog.getOpenFileName(self, "Icon", str(Path.home()), "Icons (*.ico)")
        if f:
            self.le_icon.setText(f)

    # ------------------------------------------------------------------
    # Build action
    # ------------------------------------------------------------------
    def _on_build(self):
        py = Path(self.python_selector.currentText())
        sc = Path(self.le_script.text())
        od = Path(self.le_outdir.text())
        if not (py.exists() and sc.exists()):
            self.log.append(f"{ICONS['err']} Invalid paths")
            return
        od.mkdir(parents=True, exist_ok=True)

        cmd = [str(py), "-m", "nuitka", "--onefile" if self.cb_mode.currentText()=="onefile" else "--standalone"]
        if self.chk_console.isChecked():
            cmd.append("--windows-console-mode=disable")
        # plugins
        for plug in [p.strip() for p in self.le_plugins.text().split(',') if p.strip()]:
            cmd.append(f"--enable-plugin={plug}")  
        # data files
        for data in [d.strip() for d in self.le_data.text().split(';') if d.strip()]:
            cmd.append(f"--include-data-files={data}")
        # icon
        if (ico := self.le_icon.text().strip()):
            cmd.append(f"--windows-icon-from-ico={ico}")
        # extra
        if (extra := self.le_extra.text().strip()):
            cmd.append(extra.split(","))
        # output dir & script
        cmd.append(f"--output-dir={od}")
        cmd.append(str(sc))

        self._run(cmd)

    # ------------------------------------------------------------------
    # Run helper
    # ------------------------------------------------------------------
    def _run(self, cmd: List[str]):
        self.log.append(f"{ICONS['run']} {' '.join(cmd)}")
        # ➜ on montre la barre
        self.progress.show()
        worker = CommandWorker(cmd)
        worker.log.connect(self.log.append)
        worker.finished.connect(lambda: self.progress.hide())
        worker.finished.connect(lambda: self._workers.remove(worker))
        self._workers.append(worker)
        worker.start()
