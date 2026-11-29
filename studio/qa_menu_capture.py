"""Generic candidate menu capture, no hardcoded game-navigation coordinates."""
import json,re,subprocess,time
from pathlib import Path
from PIL import Image,ImageStat
PKG="com.aurelia.empire";ACT=PKG+"/com.unciv.app.AndroidLauncher"
OUT=Path("studio-out/menu");OUT.mkdir(parents=True,exist_ok=True)
def run(*a,timeout=40,input=None):return subprocess.run(a,check=True,timeout=timeout,input=input,stdout=subprocess.PIPE,stderr=subprocess.STDOUT).stdout
devices=[l.split()[0] for l in run("adb","devices").decode().splitlines()[1:] if len(l.split())>=2 and l.split()[1]=="device"]
if len(devices)!=1 or not devices[0].startswith("emulator-"):raise RuntimeError("emulator only")
serial=devices[0]
def adb(*a,**kw):return run("adb","-s",serial,*a,**kw)
def shell(*a,**kw):return adb("shell",*a,**kw).decode(errors="replace").strip()
if shell("getprop","ro.kernel.qemu")!="1" or shell("getprop","sys.boot_completed")!="1":raise RuntimeError("not booted emulator")
fixture={"language":"English","isFreshlyCreated":False,"androidHideSystemUi":False,"showTutorials":False,"enableEasterEggs":False,"musicVolume":0,"soundEffectsVolume":0}
shell("am","force-stop",PKG);shell("run-as",PKG,"mkdir","-p","files")
shell("run-as "+PKG+" sh -c 'cat > files/GameSettings.json'",input=json.dumps(fixture).encode())
if json.loads(shell("run-as",PKG,"cat","files/GameSettings.json"))!=fixture:raise RuntimeError("fixture mismatch")
adb("logcat","-c")
if "Status: ok" not in shell("am","start","-W","-n",ACT,timeout=60):raise RuntimeError("launch failed")
time.sleep(15)
activity=shell("dumpsys","activity","activities")
if not any(PKG in l for l in activity.splitlines() if "mResumedActivity" in l or "topResumedActivity" in l):raise RuntimeError("game not resumed")
if re.search(r"Process:\s*"+re.escape(PKG)+r"(?:,|\s)",adb("logcat","-d","-b","crash").decode(errors="replace")):raise RuntimeError("app crash")
p=OUT/"main-menu-candidate.png";p.write_bytes(adb("exec-out","screencap","-p"))
with Image.open(p) as im:
    im.load()
    if min(im.size)<320 or max(ImageStat.Stat(im.convert("RGB")).stddev)<8:raise RuntimeError("blank capture")
    report={"scope":"candidate screenshot; C semantic review required","fixture":fixture,"width":im.width,"height":im.height}
(OUT/"menu-report.json").write_text(json.dumps(report,indent=2)+"\n")
