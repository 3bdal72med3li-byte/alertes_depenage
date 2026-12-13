import tempfile
import unittest
from pathlib import Path

from alertes.state import State


class TestState(unittest.TestCase):
    def test_dedup_and_prune(self):
        state = State()
        self.assertFalse(state.is_known("vl", "A"))
        state.mark("vl", "A", {"zone": "Louvain"})
        state.mark("vl", "B", {"zone": "Wavre"})
        state.mark("wal", "C", {"zone": "Wavre"})
        self.assertTrue(state.is_known("vl", "A"))

        removed = state.prune("vl", {"A"})  # B n'est plus dans le flux
        self.assertEqual(removed, 1)
        self.assertTrue(state.is_known("vl", "A"))
        self.assertFalse(state.is_known("vl", "B"))
        self.assertTrue(state.is_known("wal", "C"))  # autre source intacte

    def test_save_only_when_changed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            state = State.load(path)
            self.assertFalse(state.save(path))
            state.mark("vl", "A", {})
            self.assertTrue(state.save(path))
            reloaded = State.load(path)
            self.assertTrue(reloaded.is_known("vl", "A"))
            self.assertFalse(reloaded.save(path))

    def test_corrupted_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            path.write_text("{pas du json")
            self.assertEqual(State.load(path).data, {})


if __name__ == "__main__":
    unittest.main()
