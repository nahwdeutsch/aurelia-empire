import tempfile,unittest,zipfile
from pathlib import Path
from studio.qa_request import verify,request,digest,REPO_ID,UPSTREAM,APK
class Candidate(unittest.TestCase):
    def fixtures(self,root):
        sha="a"*40;q={"schema":1,"run_id":42,"artifact_id":43,"project_sha":sha}
        run={"id":42,"head_sha":sha,"status":"completed","conclusion":"success","repository":{"id":REPO_ID},"head_repository":{"id":REPO_ID},"path":".github/workflows/aurelia-f0.yml"}
        z=Path(root)/"a.zip";apk=b"fixture, not an APK"
        with zipfile.ZipFile(z,"w") as f:
            for n,v in {APK:apk,"SHA256SUMS":digest(apk)+"  "+APK,"project-commit.txt":sha,"upstream-commit.txt":UPSTREAM,"f0-source.patch":"fixture","apk-badging.txt":"package: name='com.aurelia.empire'","apk-signature.txt":"fixture"}.items():f.writestr(n,v)
        artifact={"id":43,"name":"aurelia-f0-android","expired":False,"digest":"sha256:"+digest(z.read_bytes()),"workflow_run":{"id":42,"head_sha":sha,"head_repository_id":REPO_ID}}
        return q,run,artifact,z,Path(root)/"out"
    def test_exact(self):
        with tempfile.TemporaryDirectory() as d:
            q,r,a,z,o=self.fixtures(d);self.assertEqual(verify(q,r,a,z,o)["request"],q)
    def test_wrong_head(self):
        with tempfile.TemporaryDirectory() as d:
            q,r,a,z,o=self.fixtures(d);r["head_sha"]="b"*40
            with self.assertRaises(ValueError):verify(q,r,a,z,o)
    def test_fork(self):
        with tempfile.TemporaryDirectory() as d:
            q,r,a,z,o=self.fixtures(d);r["head_repository"]["id"]=1
            with self.assertRaises(ValueError):verify(q,r,a,z,o)
    def test_archive_digest(self):
        with tempfile.TemporaryDirectory() as d:
            q,r,a,z,o=self.fixtures(d);a["digest"]="sha256:"+"0"*64
            with self.assertRaises(ValueError):verify(q,r,a,z,o)
    def test_zip_extra(self):
        with tempfile.TemporaryDirectory() as d:
            q,r,a,z,o=self.fixtures(d)
            with zipfile.ZipFile(z,"a") as f:f.writestr("../bad","bad")
            a["digest"]="sha256:"+digest(z.read_bytes())
            with self.assertRaises(ValueError):verify(q,r,a,z,o)
    def test_wrong_workflow(self):
        with tempfile.TemporaryDirectory() as d:
            q,r,a,z,o=self.fixtures(d);r["path"]=".github/workflows/other.yml"
            with self.assertRaises(ValueError):verify(q,r,a,z,o)
    def test_invalid_request(self):
        with self.assertRaises(ValueError):request({"schema":1,"run_id":"42;bad","artifact_id":43,"project_sha":"a"*40})
if __name__=="__main__":unittest.main()
