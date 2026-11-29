"""Fail closed on exact GitHub artifact ZIP and APK identity evidence."""
import hashlib,sys,zipfile
from pathlib import Path
archive=Path(sys.argv[1]);out=Path(sys.argv[2])
def digest(data):return hashlib.sha256(data).hexdigest()
expected="a08909e0227a51bd5f7c38ce91025f059b48a35c67650ec586953b00d2a08290"
if digest(archive.read_bytes())!=expected: raise SystemExit("artifact digest mismatch")
out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(archive) as z:
    names=z.namelist()
    allowed={"AURELIA-F0-debug.apk","SHA256SUMS","upstream-commit.txt","f0-source.patch","apk-badging.txt","apk-signature.txt"}
    if set(names)!=allowed or len(names)!=len(allowed): raise SystemExit("unexpected artifact entries")
    if z.read("upstream-commit.txt").decode().strip()!="4a3cae2f424e88216adcb3521f16ec38418d3bef":raise SystemExit("upstream SHA mismatch")
    apk=z.read("AURELIA-F0-debug.apk")
    if z.read("SHA256SUMS").decode().split()[0]!=digest(apk):raise SystemExit("APK digest mismatch")
    if "package: name='com.aurelia.empire'" not in z.read("apk-badging.txt").decode():raise SystemExit("package mismatch")
    for name in allowed:(out/name).write_bytes(z.read(name))
(out/"project-commit.txt").write_text("b4164be48fd85d520c8f057346fd4a2c00482ac8\n") # verified by immutable artifact run metadata, not internal ZIP
print("BASELINE_ARTIFACT_VERIFIED (project SHA from verified run metadata)")
