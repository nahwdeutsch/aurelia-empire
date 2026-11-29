import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "patches/apply_f0.py"
APP = "applicationId = BuildConfig.identifier"
SDK = "compileSdk = 37"
LABEL = '<string name="app_name">Unciv</string>'
GRADLE = APP + "\n" + SDK + "\n"


class OverlayTest(unittest.TestCase):
    def fixture(self, root, gradle=GRADLE, strings=LABEL):
        g = root / "android/build.gradle.kts"
        x = root / "android/res/values/strings.xml"
        x.parent.mkdir(parents=True)
        if gradle is not None:
            g.write_bytes(gradle.encode("utf-8"))
        if strings is not None:
            x.write_bytes(strings.encode("utf-8"))
        return g, x

    def run_overlay(self, root, sdk, optimized=False):
        env = dict(os.environ)
        env.pop("AURELIA_COMPILE_SDK", None)
        if sdk is not None:
            env["AURELIA_COMPILE_SDK"] = sdk
        cmd = [sys.executable] + (["-O"] if optimized else []) + [str(SCRIPT)]
        return subprocess.run(cmd, cwd=root, env=env, capture_output=True)

    def snapshot(self, paths):
        return [p.read_bytes() if p.exists() else None for p in paths]

    def test_sdk_and_identity(self):
        for sdk in ("36", "37"):
            with self.subTest(sdk=sdk), tempfile.TemporaryDirectory() as d:
                root = pathlib.Path(d)
                g, x = self.fixture(root)
                result = self.run_overlay(root, sdk)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(g.read_text(), 'applicationId = "com.aurelia.empire"\ncompileSdk = ' + sdk + "\n")
                self.assertEqual(x.read_text(), '<string name="app_name">AURELIA F0</string>')
                before = self.snapshot((g, x))
                self.assertNotEqual(self.run_overlay(root, sdk).returncode, 0)
                self.assertEqual(self.snapshot((g, x)), before)

    def test_invalid_inputs_unchanged(self):
        cases = [
            ("missing SDK", None, GRADLE, LABEL, False),
            *[(f"invalid SDK {v}", v, GRADLE, LABEL, False)
              for v in ("35", "38", "abc", "036", " 36", "")],
            ("missing app", "36", SDK, LABEL, False),
            ("duplicate app", "36", GRADLE + APP, LABEL, False),
            ("missing compile SDK", "36", APP, LABEL, False),
            ("duplicate compile SDK", "36", GRADLE + SDK, LABEL, False),
            ("missing label", "36", GRADLE, "<resources/>", False),
            ("duplicate label", "36", GRADLE, LABEL + LABEL, False),
            ("missing strings file", "36", GRADLE, None, False),
            ("missing gradle file", "36", None, LABEL, False),
            ("optimized missing label", "36", GRADLE, "<resources/>", True),
        ]
        for name, sdk, gradle, strings, optimized in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                root = pathlib.Path(d)
                paths = self.fixture(root, gradle, strings)
                before = self.snapshot(paths)
                result = self.run_overlay(root, sdk, optimized)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"Overlay preflight:", result.stderr)
                self.assertEqual(self.snapshot(paths), before)


if __name__ == "__main__":
    unittest.main()
