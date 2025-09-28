# Python Packages Manager

This Python Packages Manager is a comprehensive desktop application built with PyQt5, designed to streamline your Python development workflow on Windows. It provides a user-friendly graphical interface for managing virtual environments, installing packages, and compiling your scripts into standalone executables.

### Key Features:

*   **Virtual Environment Management:**
    *   **Create:** Easily create new virtual environments (`venv`) from any Python interpreter discovered on your system.
    *   **Organize:** Register and name your environments in a simple `envs.txt` file for quick access.

*   **Package Installation:**
    *   **Install & Manage:** Select an environment and install, upgrade, or view packages using `pip`. The tool supports installing multiple packages at once and specifying versions (e.g., `numpy, pandas==2.2.0`).
    *   **Inspect:** Use the "Show" feature to display details of an installed package or list all packages in the selected environment.

*   **Executable Builder (with Nuitka):**
    *   **Compile to EXE:** Turn your Python scripts into professional, distributable executables (`.exe`) using the power of Nuitka.
    *   **Customization:**
        *   Choose between `standalone` (folder) or `onefile` build modes.
        *   Disable the command-line console for GUI applications.
        *   Embed data files, assets, and icons.
        *   Enable Nuitka plugins (like `pyqt5`, `numpy`) for seamless compilation of complex projects.
        *   Pass extra arguments for advanced optimization and control.

*   **User-Friendly Interface:**
    *   **Tabbed Layout:** All features are organized into three intuitive tabs: "Install", "Build EXE", and "Create venv".
    *   **Real-time Logging:** Monitor the output of `pip` and `nuitka` commands directly within the app.
    *   **Progress Indicators:** Visual feedback for ongoing tasks.

This tool is perfect for developers who want to avoid repetitive command-line tasks and manage their projects more efficiently.

## Getting Started

1. **Clone the repository:**
   ```sh
   git clone https://github.com/<your-github-username>/<your-repo-name>.git
   cd <your-repo-name>
   ```

2. **(Optional) Create a virtual environment:**
   ```sh
   python -m venv venv
   .\venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```sh
   pip install -r requirements.txt
   ```

4. **Run the app:**
   ```sh
   python main.py
   ```



## Citation

If you use this application in your research, please cite this repository.

```bibtex
@misc{ImagePatchExtractor2025,
  author       = {Smail Ait Elasri},
  title        = {Python Packages Manager: A PyQt5 Application},
  year         = {2025},
  publisher    = {GitHub},
  journal      = {GitHub repository},
  howpublished = {\url{https://github.com/smailaitelasri/Image_Patch_Extractor}}
}
```

## License
MIT License. See [LICENSE](LICENSE) for details.

## Author
- Smail AIT EL ASRI (https://github.com/smailaitelasri)

