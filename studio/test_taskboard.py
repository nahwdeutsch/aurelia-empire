import unittest
from datetime import datetime, timezone, timedelta
from studio.taskboard import validate,claim,finish,reconcile,metrics,resume
NOW=datetime(2026,11,29,tzinfo=timezone.utc)
def board():
    return {"schema":1,"revision":0,"tasks":{
        "ART-1":{"role":"E","status":"READY","exclusive":["art"]},
        "PLAN-1":{"role":"A","status":"READY","exclusive":["plan"]},
        "PLAN-2":{"role":"A","status":"READY","exclusive":["plan"]},
        "BUILD-1":{"role":"B","status":"READY","depends_on":["ART-1"]}}}
class TaskBoard(unittest.TestCase):
    def test_independent_claims(self):
        b=claim(board(),"ART-1","E","t1",NOW)
        b=claim(b,"PLAN-1","A","t2",NOW)
        self.assertEqual(b["revision"],2)
        self.assertEqual(b["tasks"]["ART-1"]["status"],"RUNNING")
    def test_wrong_role(self):
        with self.assertRaises(ValueError): claim(board(),"ART-1","A","t",NOW)
    def test_dependency(self):
        with self.assertRaises(ValueError): claim(board(),"BUILD-1","B","t",NOW)
    def test_conflict(self):
        b=claim(board(),"PLAN-1","A","t",NOW)
        with self.assertRaises(ValueError): claim(b,"PLAN-2","A","u",NOW)
    def test_no_steal(self):
        b=claim(board(),"ART-1","E","t",NOW,10)
        with self.assertRaises(ValueError): claim(b,"ART-1","E","u",NOW+timedelta(seconds=11))
        with self.assertRaises(ValueError): reconcile(b,"ART-1",NOW+timedelta(seconds=11),["check"],False)
        b=reconcile(b,"ART-1",NOW+timedelta(seconds=11),["checked remote"],True)
        self.assertEqual(b["tasks"]["ART-1"]["status"],"READY")
    def test_finish(self):
        b=claim(board(),"ART-1","E","t",NOW)
        with self.assertRaises(ValueError): finish(b,"ART-1","E","bad",NOW,"DONE",["sha"])
        with self.assertRaises(ValueError): finish(b,"ART-1","E","t",NOW,"DONE",[])
        b=finish(b,"ART-1","E","t",NOW,"DONE",["sha"])
        self.assertEqual(claim(b,"BUILD-1","B","b",NOW)["tasks"]["BUILD-1"]["status"],"RUNNING")
    def test_expired_finish(self):
        b=claim(board(),"ART-1","E","t",NOW,10)
        with self.assertRaises(ValueError): finish(b,"ART-1","E","t",NOW+timedelta(seconds=11),"DONE",["sha"])
    def test_cycle(self):
        b=board();b["tasks"]["ART-1"]["depends_on"]=["BUILD-1"]
        with self.assertRaises(ValueError): validate(b)
    def test_blocker(self):
        b=claim(board(),"ART-1","E","t",NOW)
        with self.assertRaises(ValueError): finish(b,"ART-1","E","t",NOW,"BLOCKED",["log"])
    def test_resume_requires_resolution(self):
        b=claim(board(),"ART-1","E","t",NOW)
        b=finish(b,"ART-1","E","t",NOW,"BLOCKED",["log"],"dependency")
        with self.assertRaises(ValueError): resume(b,"ART-1","E",["log"],False)
        with self.assertRaises(ValueError): resume(b,"ART-1","A",["resolved"],True)
        b=resume(b,"ART-1","E",["resolved dependency"],True)
        self.assertEqual(claim(b,"ART-1","E","new",NOW)["tasks"]["ART-1"]["status"],"RUNNING")
    def test_metrics(self):
        a={"run_id":"1","eligible":True,"outcome":"DELIVERED","evidence":["sha"],"product_visible":True}
        b={"run_id":"2","eligible":False,"outcome":"SKIPPED"}
        self.assertEqual(metrics([a,a,b])["productive_rate"],1)
        self.assertIsNone(metrics([b])["productive_rate"])
        with self.assertRaises(ValueError): metrics([a,{**a,"outcome":"FAILED"}])
if __name__=="__main__": unittest.main()
