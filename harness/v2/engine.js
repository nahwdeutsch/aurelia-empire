function makeEngine(){
const REPO="nahwdeutsch/aurelia-empire",ROLES={A:"planning-lab",B:"engineering-lab",C:"qa-lab",D:"product-direction",E:"art-lab"};
const isRole=x=>typeof x==="string"&&Object.hasOwn(ROLES,x);
const sha=x=>typeof x==="string"&&/^[a-f0-9]{40}$/.test(x);
const pos=x=>Number.isSafeInteger(x)&&x>0;
const clone=x=>JSON.parse(JSON.stringify(x));
const fail=x=>{throw Error(x)};
const validId=x=>typeof x==="string"&&/^[A-Z0-9][A-Z0-9_-]{1,79}$/.test(x);
const date=x=>typeof x==="string"&&Number.isFinite(Date.parse(x));
const specPath=x=>typeof x==="string"&&/^orchestration\/journal\/[A-Za-z0-9_-]+\.md$/.test(x);
const requiredSteps=["Record project revision","Record exact upstream revision","Test source overlay","Apply source overlay","Build debug APK","Verify APK identity and signature"];
function leaseInfo(l){if(l==null)return null;if(!isRole(l.owner))fail("INVALID_LEASE");const expiry=["expires","expires_at","expires_utc"].filter(k=>Object.hasOwn(l,k)).map(k=>l[k]);if(!expiry.length||expiry.some(v=>!date(v))||new Set(expiry.map(v=>Date.parse(v))).size!==1)fail("INVALID_LEASE");return {owner:l.owner,expires:expiry[0],reconcile:true}}
function checkSnapshot(x,now){
 if(!x||!isRole(x.role)||!date(now)||!x.refs||!["main","orchestration","product-direction",ROLES[x.role]].every(k=>sha(x.refs[k])))fail("INVALID_SNAPSHOT_REFS");
 const s=x.state,l=x.lane;
 if(!s||s.schema!==1||!Number.isSafeInteger(s.revision)||s.revision<0||typeof s.paused!=="boolean"||!isRole(s.next_role)||!validId(s.item)||!sha(s.base_sha)||!sha(s.upstream_sha)||!specPath(s.work_package)||typeof s.status!=="string")fail("INVALID_STATE");
 if(!l||l.role!==x.role||l.branch!==ROLES[x.role]||!Number.isSafeInteger(l.revision)||l.revision<0||!l.tasks||Array.isArray(l.tasks)||typeof l.tasks!=="object")fail("INVALID_LANE");
 leaseInfo(s.lease);
 for(const [id,t] of Object.entries(l.tasks)){
  if(!validId(id)||!t||t.role!==x.role||!["READY","RUNNING","WAITING","BLOCKED","DONE","FAILED"].includes(t.status)||!Array.isArray(t.depends_on)||!Array.isArray(t.acceptance)||!t.acceptance.length||t.acceptance.some(a=>typeof a!=="string"||!a.trim())||(t.status==="RUNNING")!==Boolean(t.lease)||new Set(t.depends_on).size!==t.depends_on.length||t.depends_on.some(d=>d===id||!Object.hasOwn(l.tasks,d)))fail("INVALID_LANE_TASK");
  if(t.lease&&leaseInfo(t.lease).owner!==x.role)fail("WRONG_LEASE_OWNER");
  if(t.status==="DONE"&&(!Array.isArray(t.evidence)||!t.evidence.length))fail("MISSING_LANE_EVIDENCE");
 }
 const seen=new Set(),stack=new Set();
 function visit(k){if(stack.has(k))fail("DEPENDENCY_CYCLE");if(seen.has(k))return;stack.add(k);for(const d of l.tasks[k].depends_on)visit(d);stack.delete(k);seen.add(k)}
 Object.keys(l.tasks).forEach(visit);
 if(typeof x.spec!=="string"||!x.spec.trim()||x.spec.length>100000)fail("INVALID_SPEC");
 return true;
}
function get_assignment(x,now){
 checkSnapshot(x,now);const s=x.state,l=x.lane,lease=leaseInfo(s.lease),role=x.role,branch=ROLES[role],entries=Object.entries(l.tasks);
 const current=entries.find(([,t])=>t.lease),ready=entries.find(([,t])=>t.status==="READY"&&t.depends_on.every(k=>l.tasks[k].status==="DONE"));
 const allowed={A:["PLAN_READY"],B:["READY_FOR_BUILD","FIX_REQUIRED"],C:["BUILD_SUBMITTED","WAITING_CI","QA_READY","BUILD_VERIFIED","F0_READY","BLOCKED"]};
 let mode="NO_ELIGIBLE_TASK",task=null;
 if(s.paused)mode="PAUSED";
 else if(lease?.owner===role){mode="RECONCILE_OWN_LEASE";task=s.item}
 else if(current) {mode="RECONCILE_LANE";task=current[0]}
 else if(role===s.next_role&&!lease&&allowed[role]?.includes(s.status)){mode="CANONICAL";task=s.item}
 else if(ready){mode="INDEPENDENT";task=ready[0]}
 const p=x.priority;
 const fresh=!!p&&p.base_sha===x.refs.main&&Number.isSafeInteger(p.observed_state_revision)&&p.observed_state_revision<=s.revision&&date(p.valid_until)&&Date.parse(p.valid_until)>Date.parse(now);
 const canonical=mode==="CANONICAL"||mode==="RECONCILE_OWN_LEASE";const a={mode,task_id:task,role,claim_branch:canonical?"orchestration":branch,claim_head:canonical?x.refs.orchestration:x.refs[branch],implementation_branch:canonical?s.branch:null,revision:canonical?s.revision:l.revision,canonical_revision:s.revision,base_sha:s.base_sha,spec_ref:x.refs.orchestration,priority_fresh:fresh,requires_fresh_CAS:true,lease_reconciliation_required:mode==="RECONCILE_OWN_LEASE"||mode==="RECONCILE_LANE"};
 if(mode==="INDEPENDENT"){a.summary=ready[1].summary;a.acceptance=ready[1].acceptance}
 if(mode==="CANONICAL"){a.specification=x.spec;a.spec_path=s.work_package}
 return a;
}
function get_remaining_checks(x,now){
 checkSnapshot(x,now);const s=x.state,e=x.evidence??{},p=e.pr,r=e.run,j=e.jobs?.jobs,a=e.artifacts?.artifacts;
 const exactPr=pos(s.pr)&&sha(s.head_sha)&&p?.number===s.pr&&p.state==="open"&&p.head?.sha===s.head_sha&&p.head?.ref===s.branch&&p.head?.repo?.full_name===REPO&&p.base?.repo?.full_name===REPO&&p.base?.ref==="main"&&p.base?.sha===s.base_sha;
 const exactRun=exactPr&&pos(s.build_run_id)&&r?.id===s.build_run_id&&r.head_sha===s.head_sha&&r.head_branch===s.branch&&r.event==="pull_request"&&r.path===".github/workflows/aurelia-f0.yml"&&r.head_repository?.full_name===REPO&&r.repository?.full_name===REPO;
 const green=exactRun&&r.status==="completed"&&r.conclusion==="success";
 const goodJobs=green&&Array.isArray(j)?j.filter(v=>v.name==="build"&&v.run_id===r.id&&v.head_sha===s.head_sha&&v.run_attempt===r.run_attempt&&v.status==="completed"&&v.conclusion==="success"&&requiredSteps.every(n=>v.steps?.some(t=>t.name===n&&t.status==="completed"&&t.conclusion==="success"))):[];
 const goodArts=green&&Array.isArray(a)?a.filter(v=>v.name==="aurelia-f0-android"&&v.expired===false&&pos(v.id)&&pos(v.size_in_bytes)&&/^sha256:[a-f0-9]{64}$/.test(v.digest??"")&&v.workflow_run?.id===r.id&&v.workflow_run?.head_sha===s.head_sha&&(!s.artifact_id||s.artifact_id===v.id)):[];
 const ck=(id,pass,reason)=>({id,status:pass?"VERIFIED":"UNSATISFIED",reason});
 const checks=[ck("SPEC_PRESENT",true,"pinned specification"),ck("BASE_CURRENT",s.base_sha===x.refs.main,"exact current main"),ck("NOT_PAUSED",!s.paused,"owner pause gate"),ck("EXACT_PR",exactPr,"exact own-repo PR head and base"),ck("EXACT_CI",exactRun,"exact workflow run and repository"),ck("CI_GREEN",green,"completed success"),ck("MANDATORY_STEPS",goodJobs.length===1,"exact run attempt and mandatory job steps"),ck("ARTIFACT_METADATA",goodArts.length===1,"one matching unexpired artifact metadata"),ck("INDEPENDENT_RUNTIME",false,"C verifies actual APK and physical runtime"),ck("INDEPENDENT_ACCEPTANCE",false,"C independently verifies spec and merge gate")];
 return {checks,remaining:checks.filter(c=>c.status!=="VERIFIED").map(c=>c.id),engineering_status:checks.slice(0,8).every(c=>c.status==="VERIFIED")?"READY_FOR_C_REVIEW":"ENGINEERING_EVIDENCE_INCOMPLETE",artifact:goodArts.length===1?{id:goodArts[0].id,digest:goodArts[0].digest}:null};
}
function diagnose_failure(code,checks=[]){
 const map={GITHUB_UNAVAILABLE:["EXTERNAL","Use original V5 connector once; do not infer state."],N8N_UNAVAILABLE:["EXTERNAL","Use original V5; do not retry repeatedly."],STALE_HEAD:["CONFLICT","Re-read actual ref and reconcile; never force."],LEASE_EXPIRED:["CONFLICT","Inspect actual side effects before recovery."],STALE_SPEC:["DEPENDENCY","Refresh exact specification and D direction."],TEST_FAILED:["TEST","Inspect failed IDs, correct defect, rerun affected fixed suite."],CI_PENDING:["EXTERNAL","Checkpoint, perform eligible independent work; no duplicate CI."],APPROVAL_REQUIRED:["APPROVAL","Stop affected side effect; preserve C gate."]};
 const a=Object.hasOwn(map,code)?map[code]:["UNKNOWN","Fail closed; record evidence and use V5."];
 return {code,category:a[0],next:a[1],failed:checks.filter(c=>c.status==="FAIL"||c.status==="UNSATISFIED").map(c=>c.id),retry_identical:false};
}
function fixtureChecks(candidate){
 if(!candidate||typeof candidate!=="object")fail("INVALID_FIXTURE");
 // Fixed synthetic software task: normalize the requested HUD palette and preserve source actions.
 // Actual deterministic checks over the supplied data, not caller-supplied PASS flags.
 const palette=candidate.palette??{},actions=candidate.actions??[],anchors=candidate.anchors??[];
 const lum=h=>{if(typeof h!=="string"||!/^#[0-9A-Fa-f]{6}$/.test(h))return NaN;return h.slice(1).match(/../g).map(v=>parseInt(v,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0)};
 const ratio=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
 const checks=[["PALETTE",palette.navy==="#142334"&&palette.gold==="#D8B675"&&palette.ivory==="#F3EBDD"],["CONTRAST",ratio(palette.gold,palette.navy)>=4.5&&ratio(palette.ivory,palette.navy)>=4.5],["ACTIONS",Array.isArray(actions)&&actions.join("|")==="nextTurn|selectUnit|selectCity|save"],["ANCHORS",Array.isArray(anchors)&&anchors.join("|")==="topbar|nextTurn|unitPanel"&&new Set(anchors).size===3],["ROLLBACK",candidate.rollback==="REMOVE_ISOLATED_OVERLAY"],["SCOPE",candidate.gameplayChanged===false&&candidate.globalSkinChanged===false]];
 return checks.map(([id,pass])=>({id,status:pass?"PASS":"FAIL"}));
}
function run_acceptance_tests(suite,candidate){
 if(suite!=="HUD_CONTRACT_FIXTURE_V1")fail("SUITE_NOT_ALLOWLISTED");
 const checks=fixtureChecks(candidate);return {scope:"SYNTHETIC_QUALIFICATION_ONLY",suite,checks,passed:checks.filter(c=>c.status==="PASS").length,total:checks.length,all_pass:checks.every(c=>c.status==="PASS")};
}
function validate_completion(request){
 if(request?.scope==="SYNTHETIC_QUALIFICATION_ONLY"){
  const t=run_acceptance_tests(request.suite,request.candidate);
  return {status:t.all_pass?"FIXTURE_ACCEPTED":"COMPLETION_REJECTED",scope:t.scope,remaining:t.checks.filter(c=>c.status!=="PASS").map(c=>c.id),evidence:t,product_accepted:false};
 }
 if(request?.scope!=="LIVE_READ_ONLY")fail("INVALID_COMPLETION_SCOPE");
 const r=get_remaining_checks(request.snapshot,request.now);
 return {status:"COMPLETION_REJECTED",product_accepted:false,...r};
}
function save_checkpoint(req,now){
 // Pure intent preparation. Only qualification branch writes are authorized by this prototype.
 // Transport must perform expected-head CAS, verify resulting ref, and independently re-read bytes.
 if(!req||req.branch!=="harness-qualification"||req.role!=="B"||req.task_id!=="HARNESS-FIXTURE-001"||!sha(req.expected_head)||!sha(req.observed_head)||!sha(req.spec_sha)||!date(now))fail("CHECKPOINT_SCOPE_REJECTED");
 if(req.expected_head!==req.observed_head)fail("STALE_HEAD");
 const l=req.lease;
 if(!l||l.owner!==req.role||typeof l.token!=="string"||!l.token||l.token!==req.expected_token||!date(l.expires)||Date.parse(l.expires)<=Date.parse(now)||Date.parse(l.expires)-Date.parse(now)>600000)fail("LEASE_INVALID");
 if(!Number.isSafeInteger(req.revision)||req.revision<0||typeof req.next_action!=="string"||!req.next_action.trim()||req.next_action.length>500||!req.candidate)fail("INVALID_CHECKPOINT");
 const q=req.candidate;if(!q||typeof q!=="object"||Array.isArray(q)||Object.keys(q).some(k=>!["palette","actions","anchors","rollback","gameplayChanged","globalSkinChanged"].includes(k))||!q.palette||typeof q.palette!=="object"||Object.keys(q.palette).some(k=>!["navy","gold","ivory"].includes(k))||!Array.isArray(q.actions)||!Array.isArray(q.anchors)||q.actions.length>20||q.anchors.length>20||[...q.actions,...q.anchors,...Object.values(q.palette),q.rollback].some(v=>typeof v!=="string"||v.length>100)||typeof q.gameplayChanged!=="boolean"||typeof q.globalSkinChanged!=="boolean")fail("UNSAFE_CHECKPOINT_DATA");
 const test=run_acceptance_tests("HUD_CONTRACT_FIXTURE_V1",q);
 return {branch:req.branch,expected_head:req.expected_head,force:false,path:"qualification/checkpoint.json",record:{schema:1,scope:"SYNTHETIC_QUALIFICATION_ONLY",task_id:req.task_id,role:req.role,revision:req.revision+1,spec_sha:req.spec_sha,candidate:clone(req.candidate),test,next_action:req.next_action,status:test.all_pass?"FIXTURE_TESTS_PASSED":"CHECKPOINTED",saved_utc:now},persisted:false,requires_transport_CAS:true};
}
return {get_assignment,get_remaining_checks,run_acceptance_tests,diagnose_failure,save_checkpoint,validate_completion,checkSnapshot};
}

if(typeof module!=='undefined')module.exports={makeEngine};
