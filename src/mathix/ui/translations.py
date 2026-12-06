# SPDX-License-Identifier: GPL-3.0-only
"""Qt's own texts (OK, Cancel, Yes, No, the file dialog...) in the chosen language.

Mathix's texts come from ``mathix.i18n``; this adds the ones Qt draws by itself. PySide6
ships Qt's translation files, so nothing extra is installed. A language Qt does not have
simply stays in English.
"""

from __future__ import annotations

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QTranslator


def install_qt_translations(app: QCoreApplication, code: str) -> None:
    """Load Qt's ``qtbase`` translation for ``code`` (for example ``"pt_BR"``)."""
    locale = QLocale(code)
    QLocale.setDefault(locale)
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    translator = QTranslator(app)  # owned by the application, so it stays alive
    if translator.load(locale, "qtbase", "_", folder):
        app.installTranslator(translator)
