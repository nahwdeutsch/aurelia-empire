"""Disposable emulator UI evidence only; real game screenshots, semantic review required."""
import hashlib,json,os,re,subprocess,time
from pathlib import Path
from PIL import Image,ImageStat
from studio.screenshot_diff import compare
PKG="com.aurelia.empire"
ACT=PKG+"/com.unciv.app.AndroidLauncher"
OUT=Path("studio-out/ui")
OUT.mkdir(parents=True,exist_ok=True)
report={"status":"FAIL","scope":"EMULATOR_UI_CANDIDATES_ONLY","fixture":{"language":"English","isFreshlyCreated":False,"androidHideSystemUi":False,"showTutorials":False,"enableEasterEggs":False,"musicVolume":0,"soundEffectsVolume":0},"captures":{},"notes":["Settings fixture is seeded on disposable debug emulator only. World map is random; not a fixed-seed golden.","Navigation uses touch targets measured from the exact 2400x1080 baseline menu/setup screenshots and the source-confirmed F6 research shortcut. Screen semantics require independent visual review."]}
def run(*a,timeout=40,input=None):
    return subprocess.run(a,input=input,check=True,timeout=timeout,stdout=subprocess.PIPE,stderr=subprocess.STDOUT).stdout
def adb(*a,timeout=40,input=None):return run("adb","-s",serial,*a,timeout=timeout,input=input)
def shell(*a,timeout=40,input=None):return adb("shell",*a,timeout=timeout,input=input).decode(errors="replace").strip()
def capture(name):
    act=shell("dumpsys","activity","activities")
    resumed=[l for l in act.splitlines() if "mResumedActivity" in l or "topResumedActivity" in l]
    if not any(PKG in l for l in resumed) or not shell("pidof",PKG):raise RuntimeError("game not foreground")
    crash=adb("logcat","-d","-b","crash").decode(errors="replace")
    if re.search(r"Process:\s*"+re.escape(PKG)+r"(?:,|\s)",crash):raise RuntimeError("game crash")
    p=OUT/(name+".png");p.write_bytes(adb("exec-out","screencap","-p"))
    with Image.open(p) as im:
        im.load()
        if min(im.size)<320 or max(ImageStat.Stat(im.convert("RGB")).stddev)<8:raise RuntimeError("blank capture")
        report["captures"][name]={"width":im.width,"height":im.height,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
    return p
def key(name):shell("input","keyevent",name)
def tap(x,y):shell("input","tap",str(x),str(y))
def exact_fixture_size(path):
    with Image.open(path) as im:
        if im.size!=(2400,1080):raise RuntimeError("touch fixture resolution changed")
try:
    ready=[l.split()[0] for l in run("adb","devices").decode().splitlines()[1:] if len(l.split())>=2 and l.split()[1]=="device"]
    if len(ready)!=1 or not ready[0].startswith("emulator-"):raise RuntimeError("emulator-only")
    serial=ready[0]
    if shell("getprop","ro.kernel.qemu")!="1" or shell("getprop","sys.boot_completed")!="1":raise RuntimeError("not booted emulator")
    shell("am","force-stop",PKG)
    # Exact app-private file, confirmed upstream GameSettings and launcher; no real phone.
    shell("run-as",PKG,"mkdir","-p","files")
    fixture=json.dumps(report["fixture"]).encode()
    shell("run-as "+PKG+" sh -c 'cat > files/GameSettings.json'",input=fixture)
    if json.loads(shell("run-as",PKG,"cat","files/GameSettings.json"))!=report["fixture"]:raise RuntimeError("fixture mismatch")
    adb("logcat","-c")
    if "Status: ok" not in shell("am","start","-W","-n",ACT,timeout=60):raise RuntimeError("launch failed")
    time.sleep(15)
    menu=capture("main-menu-candidate");exact_fixture_size(menu)
    # Exact baseline touch targets: run 46230368238, independently visually reviewed.
    tap(935,540);time.sleep(8)
    ime=shell("dumpsys","input_method")
    if re.search(r"(?:mInputShown|mIsInputViewShown|mShowRequested)=true",ime):
        key("KEYCODE_BACK");time.sleep(3)
    new=capture("new-game-candidate");exact_fixture_size(new)
    report["menu_to_new_game"]=compare(menu,new,OUT/"menu-to-new-game-diff",.01)
    if report["menu_to_new_game"]["changed_fraction"]<.03:raise RuntimeError("new-game navigation did not visibly change screen")
    # Green Start game button on actual setup screen, not a shortcut into a text field.
    tap(2275,995);time.sleep(40)
    world=capture("world-candidate");exact_fixture_size(world)
    report["new_game_to_world"]=compare(new,world,OUT/"new-game-to-world-diff",.01)
    if report["new_game_to_world"]["changed_fraction"]<.03:raise RuntimeError("start-game screen did not visibly change")
    key("KEYCODE_F6");time.sleep(5)
    tech=capture("research-candidate")
    report["world_to_research"]=compare(world,tech,OUT/"world-to-research-diff",.01)
    # Semantic review, not full G5, no automated claim about research or game save.
    report["status"]="CAPTURES_COMPLETE_NEEDS_VISUAL_REVIEW"
except Exception as e:
    report["error"]=str(e)
    raise
finally:
    (OUT/"ui-report.json").write_text(json.dumps(report,indent=2)+"\n")
