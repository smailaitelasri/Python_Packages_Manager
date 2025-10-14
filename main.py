from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from PyQt5.QtWidgets import QApplication, QTabWidget, QVBoxLayout, QWidget

from pack_installer import InstallerTab
from to_exe import VENVS_FILE, NuitkaTab, load_venvs_txt
from venv_creator import VenvCreatorTab


# ──────────────────────────────────────────────────────────────────────
# GLOBAL : découvreur d’interpréteurs Python installés (Windows `py -0p`)
# ──────────────────────────────────────────────────────────────────────
def discover_virtualenvs(base_dirs=None) -> List[str]:
    """
    Parcourt les dossiers usuels (.venv, .virtualenvs, etc.)
    et retourne une liste de chemins vers python.exe valides.
    """
    import os
    from pathlib import Path

    base_dirs = base_dirs or [
        Path.home() / "venvs",
    ]
    found = []
    for base in base_dirs:
        if not base.exists():
            continue
        for exe in base.glob("**/Scripts/python.exe"):
            if exe.is_file():
                found.append(str(exe.resolve()))
    return found

def discover_windows_pythons() -> List[Tuple[str, str]]:
    """
    Retourne une liste [(version, chemin_exe), ...] via `py -0p`.
    Ex. : [("3.9", "C:\\Python39\\python.exe"), ("3.12", "..."), ...]
    """
    try:
        out = subprocess.check_output(["py", "-0p"], text=True, errors="ignore")
        pattern = r"-V:([\w/\.]+)\s+\*?\s+(.*?python.exe)"
        matches = re.findall(pattern, out, flags=re.IGNORECASE)
        return matches
    except Exception:
        return []  # rien trouvé ou pas sous Windows


# Exposé aux onglets :
def get_available_pythons() -> List[str]:
    """
    Fusionne :
    • tous les chemins présents dans envs.txt
    • tous les exécu­tables trouvés par discover_windows_pythons()
    Renvoie une liste de chemins uniques (strings).
    """
    paths = {str(p) for p in load_venvs_txt().values()}
    paths.update({exe for _, exe in discover_windows_pythons()})
    paths.update(discover_virtualenvs())
    return sorted(paths)


# ──────────────────────────────────────────────────────────────────────
class InstallerApp(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Venv Manager & Nuitka Builder")
        self.resize(780, 590)

        # état partagé
        self._venvs_mtime = 0.0
        self.venvs: Dict[str, Path] = {}

        # UI
        self.tabs = QTabWidget(self)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs)

        # onglets
        self.installer_tab = InstallerTab(
            get_venvs=self.get_venvs, refresh=self.refresh_venvs
        )
        self.nuitka_tab = NuitkaTab(get_venvs=self.get_venvs)
        self.venv_creator_tab = VenvCreatorTab(
            get_venvs=self.get_venvs,
            get_pythons=get_available_pythons,  # ⇦ nouveau callback
            refresh_callback=lambda: self.refresh_venvs(force=True),
        )

        self.tabs.addTab(self.installer_tab, "Install")
        self.tabs.addTab(self.nuitka_tab, "Build EXE")
        self.tabs.addTab(self.venv_creator_tab, "Create venv")

        self.refresh_venvs(force=True)

    # helpers identiques …
    def get_venvs(self) -> Dict[str, Path]:
        """
        Retourne les environnements virtuels connus.
        Si aucun env n'est encore enregistré dans envs.txt,
        on retourne les interpréteurs Python détectés sur le système.
        """
        if not self.venvs:
            # fallback : tous les Python disponibles (découverts automatiquement)
            detected = get_available_pythons()
            return {str(p): Path(p) for p in detected}
        return self.venvs

    def refresh_venvs(self, force: bool = False):
        path = Path(VENVS_FILE)
        if not path.exists():
            return
        mtime = path.stat().st_mtime
        if not force and mtime == self._venvs_mtime:
            return
        self._venvs_mtime = mtime
        self.venvs = load_venvs_txt(path)
        self.installer_tab.update_venv_list()
        self.nuitka_tab.update_python_list()
        self.venv_creator_tab.refresh_python_selector()  # ← met à jour la liste


# main inchangé
def main() -> None:
    app = QApplication(sys.argv)
    win = InstallerApp()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
