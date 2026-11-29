import os, pathlib, subprocess, sys, tempfile, unittest
SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "patches/apply_f0.py"
class OverlayTest(unittest.TestCase):
    def test_sdk_and_identity(self):
        for sdk in ("36", "37"):
            with self.subTest(sdk=sdk), tempfile.TemporaryDirectory() as d:
                p = pathlib.Path(d)
                (p/"android/res/values").mkdir(parents=True)
                gradle = p/"android/build.gradle.kts"
                strings = p/"android/res/values/strings.xml"
                gradle.write_text("applicationId = BuildConfig.identifier\ncompileSdk = 37\n")
                strings.write_text('<string name="app_name">Unciv</string>')
                env = dict(os.environ, AURELIA_COMPILE_SDK=sdk)
                subprocess.run([sys.executable,str(SCRIPT)],cwd=d,env=env,check=True)
                self.assertIn('applicationId = "com.aurelia.empire"',gradle.read_text())
                self.assertIn("compileSdk = "+sdk,gradle.read_text())
                self.assertIn("AURELIA F0",strings.read_text())
                self.assertNotEqual(subprocess.run([sys.executable,str(SCRIPT)],cwd=d,env=env,capture_output=True).returncode,0)
