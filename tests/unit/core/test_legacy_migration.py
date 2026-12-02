# SPDX-License-Identifier: GPL-3.0-only
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from mathix.core.repositories import JsonFolderRepository


class TestRootLegacyMigration(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp())
        (self.tmp_dir / ".mathix").mkdir()
        self.repo = JsonFolderRepository(self.tmp_dir)

        # Simular arquivo legacy com __root__
        (self.tmp_dir / ".mathix" / "folders.json").write_text(
            json.dumps(
                [
                    {
                        "id": "__root__",
                        "library_id": str(uuid4()),
                        "name": "",
                        "parent_id": None,
                        "ordering_mode": "manual",
                        "manual_order": [],
                        "created_at": "2026-11-28T00:00:00",
                        "updated_at": "2026-11-28T00:00:00",
                    }
                ]
            )
        )

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_ignores_legacy_root(self):
        children = self.repo.get_children(None)
        self.assertEqual(len(children), 0)


if __name__ == "__main__":
    unittest.main()
