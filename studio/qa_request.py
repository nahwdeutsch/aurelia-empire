"""Read-only, fail-closed verification for a project-owned CI artifact."""
import hashlib,json,re,sys,zipfile
from pathlib import Path
REPO_ID=1476163162
UPSTREAM="4a3cae2f424e88216adcb3521f16ec38418d3bef"
HEX=re.compile(r"^[0-9a-f]{40}$")
APK="AURELIA-F0-debug.apk"
REQUIRED={APK,"SHA256SUMS","project-commit.txt","upstream-commit.txt","f0-source.patch","apk-badging.txt","apk-signature.txt"}
def request(value):
    if set(value)!={"schema","run_id","artifact_id","project_sha"} or value["schema"]!=1:
        raise ValueError("unexpected request schema")
    for k in ("run_id","artifact_id"):
        if type(value[k]) is not int or not 1<=value[k]<=10**18:raise ValueError("invalid numeric id")
    if not isinstance(value["project_sha"],str) or not HEX.fullmatch(value["project_sha"]):raise ValueError("invalid SHA")
    return value
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(q,run,artifact,archive,out):
    q=request(q)
    if run.get("id")!=q["run_id"] or run.get("head_sha")!=q["project_sha"] or run.get("status")!="completed" or run.get("conclusion")!="success":
        raise ValueError("run not successful exact head")
    if run.get("repository",{}).get("id")!=REPO_ID or run.get("head_repository",{}).get("id")!=REPO_ID:
        raise ValueError("not own-repository run")
    if not str(run.get("path","")).split("@")[0]==".github/workflows/aurelia-f0.yml":
        raise ValueError("unexpected product build workflow")
    wr=artifact.get("workflow_run") or {}
    if artifact.get("id")!=q["artifact_id"] or artifact.get("name")!="aurelia-f0-android" or artifact.get("expired") is not False or wr.get("id")!=q["run_id"] or wr.get("head_sha")!=q["project_sha"] or wr.get("head_repository_id")!=REPO_ID:
        raise ValueError("artifact provenance mismatch")
    archive=Path(archive)
    if archive.stat().st_size>128*1024*1024:raise ValueError("archive too large")
    if artifact.get("digest")!="sha256:"+digest(archive.read_bytes()):raise ValueError("archive digest mismatch")
    out=Path(out)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        # Historical F0 artifact had no internal project SHA, which is independently pinned by metadata.
        historical=q["artifact_id"]==15290492980 and q["run_id"]==46213007315 and q["project_sha"]=="b4164be48fd85d520c8f057346fd4a2c00482ac8"
        required=REQUIRED-{"project-commit.txt"} if historical else REQUIRED
        if set(names)!=required or len(names)!=len(required):raise ValueError("unexpected ZIP members")
        if sum(x.file_size for x in z.infolist())>256*1024*1024:raise ValueError("uncompressed artifact too large")
        if not historical and z.read("project-commit.txt").decode().strip()!=q["project_sha"]:raise ValueError("internal project SHA mismatch")
        if z.read("upstream-commit.txt").decode().strip()!=UPSTREAM:raise ValueError("upstream SHA mismatch")
        if z.read("SHA256SUMS").decode().split()[0]!=digest(z.read(APK)):raise ValueError("APK SHA mismatch")
        if "package: name='com.aurelia.empire'" not in z.read("apk-badging.txt").decode():raise ValueError("wrong application ID")
        out.mkdir(parents=True,exist_ok=True)
        for n in required:(out/n).write_bytes(z.read(n))
        (out/"project-commit.txt").write_text(q["project_sha"]+"\n")
    return {"request":q,"archive_sha256":artifact["digest"],"apk_sha256":digest((out/APK).read_bytes()),"upstream_sha":UPSTREAM,"historical_metadata_only_project_sha":historical}
if __name__=="__main__":
    op=sys.argv[1]
    if op=="prepare":
        q=request(json.loads(Path(sys.argv[2]).read_text()))
        print("run_id="+str(q["run_id"]));print("artifact_id="+str(q["artifact_id"]))
    elif op=="verify":
        q,run,artifact=[json.loads(Path(p).read_text()) for p in sys.argv[2:5]]
        result=verify(q,run,artifact,sys.argv[5],sys.argv[6]);print(json.dumps(result,indent=2))
    else:raise SystemExit("unknown command")
