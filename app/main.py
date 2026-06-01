"""Application entrypoint."""

import sys

from PyQt6.QtWidgets import QApplication

from app.controllers.main_controller import MainController
from app.database.initializer import initialize_database


def main() -> int:
    initialize_database()
    app = QApplication(sys.argv)
    controller = MainController()
    controller.show_main_window()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
