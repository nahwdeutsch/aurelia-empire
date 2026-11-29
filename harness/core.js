function candidateFor(s,pulls,runs){
  const validSha=v=>typeof v==="string"&&/^[a-f0-9]{40}$/.test(v);
  const number=Number(s.pr), runId=Number(s.build_run_id);
  if(!Number.isSafeInteger(number)||number<=0||!Number.isSafeInteger(runId)||runId<=0||!validSha(s.head_sha)||typeof s.branch!=="string")return null;
  const pr=pulls.find(p=>p.number===number&&p.state==="open"&&p.head?.sha===s.head_sha&&p.head?.ref===s.branch&&p.head?.repo?.full_name==="nahwdeutsch/aurelia-empire"&&p.base?.ref==="main"&&p.base?.repo?.full_name==="nahwdeutsch/aurelia-empire");
  const run=runs.find(r=>r.id===runId&&r.head_sha===s.head_sha&&r.head_branch===s.branch&&r.event==="pull_request"&&r.path===".github/workflows/aurelia-f0.yml"&&r.head_repository?.full_name==="nahwdeutsch/aurelia-empire");
  return pr&&run?{pr:{number:pr.number,head_sha:pr.head.sha,base_sha:pr.base.sha,url:pr.html_url},run:{id:run.id,status:run.status,conclusion:run.conclusion,head_sha:run.head_sha,url:run.html_url}}:null;
}

function buildBrief(input,nowIso){
  const {refs,state:s,priority:p,lanes,spec,pulls,runs,jobs=[],artifacts=[]}=input;
  const roles={A:"planning-lab",B:"engineering-lab",C:"qa-lab",D:"product-direction",E:"art-lab"};
  const sha=x=>typeof x==="string"&&/^[a-f0-9]{40}$/.test(x);
  const check=(id,pass,reason)=>({id,status:pass?"VERIFIED":"UNSATISFIED",reason});
  if(!refs||!s||s.schema!==1||!Number.isInteger(s.revision)||typeof s.paused!=="boolean"||!["A","B","C","D","E"].includes(s.next_role)||!sha(refs.orchestration)||!sha(refs["product-direction"])||!sha(refs.main)||!sha(s.base_sha)||!sha(s.upstream_sha)||typeof spec!=="string"||!spec.trim()||!/^orchestration\/journal\/[A-Za-z0-9_-]+\.md$/.test(s.work_package||""))throw Error("INVALID_OR_INCOMPLETE_CANONICAL_SNAPSHOT");
  if(!Array.isArray(pulls)||!Array.isArray(runs)||!Array.isArray(jobs)||!Array.isArray(artifacts))throw Error("INVALID_EVIDENCE_LIST");
  const candidate=candidateFor(s,pulls,runs);
  const runGreen=!!candidate&&candidate.run.status==="completed"&&candidate.run.conclusion==="success";
  const requiredSteps=["Test source overlay","Build debug APK","Verify APK identity and signature"];
  const job=runGreen?jobs.find(j=>j.run_id===candidate.run.id&&j.head_sha===s.head_sha&&j.status==="completed"&&j.conclusion==="success"&&requiredSteps.every(n=>j.steps?.some(t=>t.name===n&&t.status==="completed"&&t.conclusion==="success"))):null;
  const exactArtifacts=runGreen?artifacts.filter(a=>a.name==="aurelia-f0-android"&&a.expired===false&&a.size_in_bytes>0&&/^sha256:[a-f0-9]{64}$/.test(a.digest||"")&&a.workflow_run?.id===candidate.run.id&&a.workflow_run?.head_sha===s.head_sha&&(!s.artifact_id||Number(s.artifact_id)===a.id)):[];
  const artifact=exactArtifacts.length===1?exactArtifacts[0]:null;
  const checks=[
    check("SPEC_PRESENT",true,"Immutable work package at orchestration commit"),
    check("BASE_CURRENT",s.base_sha===refs.main,"Reconcile current main before any merge"),
    check("EXACT_PR_AND_CI",!!candidate,"Match canonical PR, branch, head SHA, run ID and same repository"),
    check("CI_GREEN",runGreen,"Actual exact-head workflow completed successfully"),
    check("MANDATORY_CI_STEPS",!!job,"Inspect successful test, APK build and signature verification steps"),
    check("ARTIFACT_METADATA",!!artifact,"Exactly one nonexpired artifact with matching run/head and SHA256"),
    check("INDEPENDENT_RUNTIME",false,"C must inspect actual APK, game-only runtime evidence and the full immutable spec"),
    check("INDEPENDENT_ACCEPTANCE",false,"Harness does not authorize or certify merge, visual quality or physical G5")
  ];
  const bReady=!s.paused&&checks.slice(0,6).every(c=>c.status==="VERIFIED");
  const activeLease=s.lease?{owner:s.lease.owner||s.lease.role||null,expires:s.lease.expires||s.lease.expires_at||null,requires_reconciliation:true}:null;
  const canonicalStatuses={A:["PLAN_READY"],B:["READY_FOR_BUILD","FIX_REQUIRED"],C:["BUILD_SUBMITTED","WAITING_CI","QA_READY","BUILD_VERIFIED","F0_READY","BLOCKED"]};
  const assignments={};
  for(const [role,branch] of Object.entries(roles)){
    const lane=lanes?.[role];
    if(!sha(refs[branch])||!lane||lane.role!==role||lane.branch!==branch||!Number.isInteger(lane.revision)||!lane.tasks||typeof lane.tasks!=="object")throw Error("INVALID_ROLE_LANE_"+role);
    const entries=Object.entries(lane.tasks);
    const current=entries.find(([,t])=>t.status==="RUNNING"||t.lease);
    const ready=entries.find(([,t])=>t.role===role&&t.status==="READY"&&!t.lease&&(t.depends_on||[]).every(k=>lane.tasks[k]?.status==="DONE"));
    const independent=ready?{id:ready[0],summary:ready[1].summary,acceptance:ready[1].acceptance||[],branch,head:refs[branch],revision:lane.revision}:null;
    let mode,next;
    if(s.paused){mode="PAUSED";next="Do not mutate; owner pause.";}
    else if(activeLease&&activeLease.owner===role){mode="RECONCILE_OWN_LEASE";next="Verify existing lease ownership and external effects; never assume this invocation owns it.";}
    else if(role===s.next_role&&!activeLease&&canonicalStatuses[role]?.includes(s.status)){mode="CANONICAL";next="Claim canonical state through verified expected-head CAS, then implement the immutable spec.";}
    else if(current){mode="RECONCILE_LANE";next="Verify the existing lane lease and external effects before recovery.";}
    else if(independent){mode="INDEPENDENT";next="Claim isolated lane through expected-head CAS. Do not write main or shared resources.";}
    else{mode="NO_ELIGIBLE_TASK";next="Check dependencies and report the concrete blocker; no invented work.";}
    assignments[role]={mode,next,canonical_item:s.item,independent,lease:activeLease};
  }
  const priorityFresh=!!p&&p.base_sha===refs.main&&Number.isInteger(p.observed_state_revision)&&p.observed_state_revision<=s.revision&&Number.isFinite(Date.parse(p.valid_until))&&Date.parse(p.valid_until)>Date.parse(nowIso);
  return {schema:1,project:"AURELIA",read_only:true,snapshot:{refs,revision:s.revision,item:s.item,next_role:s.next_role,status:s.status,paused:s.paused,base_sha:s.base_sha,upstream_sha:s.upstream_sha,work_package:s.work_package,lease:activeLease,observed_utc:nowIso},specification:{ref:refs.orchestration,path:s.work_package,content:spec},priority:{fresh:priorityFresh,observed_revision:p?.observed_state_revision??null,summary:p?.priority??null,warning:priorityFresh?null:"Priority stale or invalid; reconcile with D and current spec before future work."},assignments,validation:{status:"COMPLETION_REJECTED",engineering_status:bReady?"READY_FOR_C_REVIEW":"ENGINEERING_EVIDENCE_INCOMPLETE",checks,remaining:checks.filter(c=>c.status!=="VERIFIED").map(c=>c.id),candidate,artifact:artifact?{id:artifact.id,digest:artifact.digest,size:artifact.size_in_bytes}:null,job:job?{id:job.id,run_id:job.run_id}:null,next_action:bReady?"C independently downloads and validates the exact artifact and all runtime/spec gates.":"Continue the eligible assignment; resolve missing exact-head evidence, never submit duplicate CI."},checkpoint:{persistent_store:"GitHub canonical/own lane with existing CAS",required:["spec SHA","task ID","current branch/head","completed and remaining checks","actual CI/PR/artifact IDs","next executable action"],note:"This read-only harness does not write or claim a lease."}};
}

if (typeof module !== 'undefined') module.exports = {candidateFor,buildBrief};
