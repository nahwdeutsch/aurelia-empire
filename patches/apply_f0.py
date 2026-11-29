from pathlib import Path
import os


def replace_once(text, marker, replacement, label):
    if text.count(marker) != 1:
        raise SystemExit(f"Overlay preflight: expected exactly one {label} marker")
    return text.replace(marker, replacement)


def main():
    sdk = os.environ.get("AURELIA_COMPILE_SDK")
    if sdk not in ("36", "37"):
        raise SystemExit("Overlay preflight: AURELIA_COMPILE_SDK must be 36 or 37")
    gradle = Path("android/build.gradle.kts")
    strings = Path("android/res/values/strings.xml")
    try:
        g = gradle.read_text(encoding="utf-8")
        x = strings.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise SystemExit("Overlay preflight: cannot read required UTF-8 input files")
    g = replace_once(g, "applicationId = BuildConfig.identifier",
                     'applicationId = "com.aurelia.empire"', "applicationId")
    g = replace_once(g, "compileSdk = 37", f"compileSdk = {sdk}", "compileSdk")
    x = replace_once(x, '<string name="app_name">Unciv</string>',
                     '<string name="app_name">AURELIA F0</string>', "app_name")
    # Validation is complete before either write; not a crash-safe transaction.
    gradle.write_text(g, encoding="utf-8")
    strings.write_text(x, encoding="utf-8")


if __name__ == "__main__":
    main()
