# SPDX-License-Identifier: AGPL-3.0-only
import json
import tempfile
import unittest
from pathlib import Path

from fetch import verify


class LauncherTests(unittest.TestCase):
    def test_bad_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "file"
            path.write_text("bad")
            with self.assertRaises(ValueError):
                verify(path, "0" * 64, 3)

    def test_pin_has_expected_shape(self):
        pin = json.loads((Path(__file__).parents[1] / "install" / "atlas-source.json").read_text())
        self.assertEqual(pin["model_type"], "muse_glimmer")
        self.assertEqual(pin["kernel_target"], "muse-glimmer-1.5")
        self.assertEqual(len(pin["commit"]), 40)
        self.assertEqual(len(pin["tree"]), 40)

    def test_checkpoint_manifest(self):
        manifest = json.loads(
            (Path(__file__).parents[1] / "install" / "checkpoints.json").read_text()
        )
        self.assertEqual(manifest["repo"], "meta-models/Muse-Glimmer-1.5-30B-NVFP4")
        self.assertIn("model-00001-of-00005.safetensors", manifest["files"])
        self.assertEqual(len(manifest["files"]), 18)


if __name__ == "__main__":
    unittest.main()
