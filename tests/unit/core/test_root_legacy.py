import unittest
import json
from pathlib import Path
import tempfile
from uuid import uuid4
from mathix.core.repositories import JsonFolderRepository
from mathix.core.models import Folder

class TestRootOrderingLegacy(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp())
        self.lib_root = self.tmp_dir / "lib"
        self.lib_root.mkdir()
        (self.lib_root / ".mathix").mkdir()
        self.repo = JsonFolderRepository(self.lib_root)
        
        # Simular arquivo legacy com __root__
        folders_json = self.lib_root / ".mathix" / "folders.json"
        folders_json.write_text(json.dumps([{
            "id": "__root__",
            "library_id": str(uuid4()),
            "name": "",
            "parent_id": None,
            "ordering_mode": "manual",
            "manual_order": []
        }]))

    def test_get_children_ignores_legacy_root(self):
        # A falha aqui é retornar o __root__ como se fosse uma pasta real
        children = self.repo.get_children(None)
        # Deve retornar zero pastas, ignorando o __root__
        self.assertEqual(len(children), 0)

if __name__ == "__main__":
    unittest.main()
