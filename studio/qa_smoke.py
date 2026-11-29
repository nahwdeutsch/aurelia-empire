"""Emulator-only launch/relaunch smoke. NOT full gameplay or physical-device QA."""
import json, os, re, subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageStat
PKG="com.aurelia.empire"
ACT=PKG+"/com.unciv.app.AndroidLauncher"
OUT=Path(os.environ.get("AURELIA_QA_OUT","studio-out/qa"))
OUT.mkdir(parents=True,exist_ok=True)
report={"scope":"EMULATOR_LAUNCH_RELAUNCH_ONLY","status":"FAIL","checks":{}}
def run(*a,timeout=40,check=True):
    return subprocess.run(a,check=check,timeout=timeout,stdout=subprocess.PIPE,stderr=subprocess.STDOUT).stdout
def adb(*a,timeout=40): return run("adb","-s",serial,*a,timeout=timeout)
def shell(*a,timeout=40): return adb("shell",*a,timeout=timeout).decode(errors="replace").strip()
def screenshot(name):
    p=OUT/name;p.write_bytes(adb("exec-out","screencap","-p"))
    with Image.open(p) as im:
        im.load();rgb=im.convert("RGB")
        if min(im.size)<320 or max(ImageStat.Stat(rgb).stddev)<8: raise RuntimeError("blank/undersized capture")
        return {"width":im.width,"height":im.height}
def launch(name):
    text=shell("am","start","-W","-n",ACT,timeout=60)
    if "Error" in text or "Status: ok" not in text: raise RuntimeError("launch failed: "+text)
    time.sleep(15)
    p=shell("pidof",PKG);activity=shell("dumpsys","activity","activities")
    foreground=[l.strip() for l in activity.splitlines() if "mResumedActivity" in l or "topResumedActivity" in l]
    if not p or not any(PKG in l for l in foreground): raise RuntimeError("app not resumed")
    crash=adb("logcat","-d","-b","crash").decode(errors="replace")
    if re.search(r"Process:\s*"+re.escape(PKG)+r"(?:,|\s)",crash): raise RuntimeError("app crash recorded")
    return {"pid_present":True,"foreground":True,"capture":screenshot(name)}
try:
    devices=run("adb","devices").decode().splitlines()[1:]
    ready=[l.split()[0] for l in devices if len(l.split())>=2 and l.split()[1]=="device"]
    if len(ready)!=1 or not ready[0].startswith("emulator-"): raise RuntimeError("expected exactly one emulator")
    serial=ready[0]
    if shell("getprop","ro.kernel.qemu")!="1" or shell("getprop","sys.boot_completed")!="1": raise RuntimeError("not a booted emulator")
    report["api"]=shell("getprop","ro.build.version.sdk")
    apk=Path(sys.argv[1])
    if not apk.is_file(): raise RuntimeError("APK missing")
    install=adb("install","-r",str(apk),timeout=120).decode()
    if "Success" not in install: raise RuntimeError("install unsuccessful")
    report["checks"]["install"]="PASS"
    adb("logcat","-c")
    report["checks"]["first_launch"]=launch("first-launch.png")
    shell("am","force-stop",PKG)
    report["checks"]["relaunch"]=launch("relaunch.png")
    (OUT/"meminfo.txt").write_text(shell("dumpsys","meminfo",PKG))
    report["status"]="PASS"
except Exception as e:
    report["error"]=str(e)
    raise
finally:
    (OUT/"smoke-report.json").write_text(json.dumps(report,indent=2)+"\n")
