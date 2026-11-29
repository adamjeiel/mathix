import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "src"))
from tests.unit.platform import (test_paths, test_atomic_write, test_logging, test_config, test_filesystem)
from tests.unit.core import test_models, test_repositories, test_services
from tests.unit.editor import test_markdown, test_widget, test_autosave
from tests.unit.math import test_latex_parser, test_symbol_catalog, test_insertion

loader = unittest.TestLoader()
suite = unittest.TestSuite()
for mod in (test_paths, test_atomic_write, test_logging, test_config, test_filesystem,
            test_models, test_repositories, test_services,
            test_markdown, test_widget, test_autosave,
            test_latex_parser, test_symbol_catalog, test_insertion):
    suite.addTests(loader.loadTestsFromModule(mod))
runner = unittest.TextTestRunner(verbosity=1)
result = runner.run(suite)
sys.exit(not result.wasSuccessful())
