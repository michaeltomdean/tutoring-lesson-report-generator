
import sys
from pathlib import Path


# ============================================================
# CROSS-PLATFORM PATH INITIALISATION
# ============================================================

def get_application_directory():

    if not getattr(sys, "frozen", False):

        return Path(__file__).resolve().parent

    executable = Path(sys.executable).resolve()

    if sys.platform == "darwin":

        for parent in executable.parents:

            if parent.suffix == ".app":

                return parent.parent

    return executable.parent


APPLICATION_DIR = get_application_directory()

sys.path.insert(
    0,
    str(APPLICATION_DIR),
)


# ============================================================
# APPLICATION IMPORTS
# ============================================================

import config

from PySide6.QtGui import QIcon, QFont
from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main():

    config.initialise_directories()

    app = QApplication(sys.argv)

    app.setApplicationName(
        config.APPLICATION_NAME
    )

    app.setApplicationDisplayName(
        config.APPLICATION_DISPLAY_NAME
    )

    app.setApplicationVersion(
        config.APPLICATION_VERSION
    )

    app.setOrganizationName(
        config.BUSINESS_NAME
    )

    app.setStyle("Fusion")

    app.setFont(
        QFont(
            config.FONT_FAMILY,
            config.FONT_SIZE,
        )
    )

    if config.APPLICATION_ICON_PATH.is_file():

        app.setWindowIcon(
            QIcon(
                str(config.APPLICATION_ICON_PATH)
            )
        )

    window = MainWindow()

    window.setWindowTitle(
        config.WINDOW_TITLE
    )

    window.resize(
        config.WINDOW_WIDTH,
        config.WINDOW_HEIGHT,
    )

    window.setMinimumSize(
        config.WINDOW_MIN_WIDTH,
        config.WINDOW_MIN_HEIGHT,
    )

    window.show()

    return app.exec()


if __name__ == "__main__":

    sys.exit(main())
