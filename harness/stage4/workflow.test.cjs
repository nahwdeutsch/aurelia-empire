const test=require("node:test");
const assert=require("node:assert/strict");
const vm=require("node:vm");
const fs=require("node:fs");
const path=require("node:path");
const original=require("../v2/workflows/fast.json");
const candidate=require("./fast-v23.candidate.json");
const {transform}=require("./build-candidate.cjs");
const repo="nahwdeutsch/aurelia-empire",H="1".repeat(40),M="2".repeat(40),B="3".repeat(40);
const response=(i,data,statusCode=200)=>({pairedItem:{item:i},json:{statusCode,data:typeof data==="string"?data:JSON.stringify(data)}});
const roles={A:"planning-lab",B:"engineering-lab",C:"qa-lab",D:"product-direction",E:"art-lab"};
function fixture(role="B",green=false){
 const branch=roles[role],refs={main:M,orchestration:H,"product-direction":H,[branch]:H};
 const state={schema:1,revision:16,item:"F2-MENU-001",next_role:green?"C":"B",status:green?"BUILD_SUBMITTED":"READY_FOR_BUILD",paused:false,base_sha:M,upstream_sha:H,work_package:"orchestration/journal/F2-MENU-001.md",branch:"engineer/menu",lease:null,head_sha:green?B:null,pr:green?3:null,build_run_id:green?99:null};
 const lane={role,branch,revision:0,tasks:{"FIXTURE-001":{role,status:"READY",lease:null,depends_on:[],acceptance:["test"],summary:"fixture",evidence:[]}}};
 const priority={base_sha:M,observed_state_revision:14,valid_until:"2099-01-01T00:00:00Z"};
 const q={role,branch,operation:"brief",start_ms:Date.now()};
 const planned=["state","priority","lane"].map(key=>({json:{key,refs}}));
 const inputs=[response(0,state),response(1,priority),response(2,lane)];
 return {state,priority,lane,refs,q,planned,inputs};
}
function execute(name,items,prev,graph=candidate){
 const code=graph.nodes.find(n=>n.name===name).parameters.jsCode;
 const ctx={$input:{all:()=>items},$:name=>({all:()=>prev[name],first:()=>prev[name][0]})};
 return JSON.parse(JSON.stringify(vm.runInNewContext("(function(){"+code+"\n})()",ctx,{timeout:1000})));
}
const plan=(f,items=f.inputs,graph=candidate)=>execute("Plan exact evidence reads",items,{"Plan role-only snapshot":f.planned,"Validate role request":[{json:f.q}]},graph);
function evidence(f){
 const spec=response(0,"Pinned qualification spec");
 if(!f.state.pr)return [spec];
 return [spec,response(1,{number:3,state:"open",head:{sha:B,ref:"engineer/menu",repo:{full_name:repo}},base:{sha:M,ref:"main",repo:{full_name:repo}}}),response(2,{id:99,head_sha:B,head_branch:"engineer/menu",event:"pull_request",path:".github/workflows/aurelia-f0.yml",head_repository:{full_name:repo},repository:{full_name:repo},status:"completed",conclusion:"success",run_attempt:1}),response(3,{jobs:[{name:"build",id:91,run_id:99,head_sha:B,run_attempt:1,status:"completed",conclusion:"success",steps:["Record project revision","Record exact upstream revision","Test source overlay","Apply source overlay","Build debug APK","Verify APK identity and signature"].map(name=>({name,status:"completed",conclusion:"success"}))}]}),response(4,{artifacts:[{id:92,name:"aurelia-f0-android",expired:false,size_in_bytes:100,digest:"sha256:"+"4".repeat(64),workflow_run:{id:99,head_sha:B}}]})];
}
function result(f,p=plan(f),items=evidence(f),graph=candidate){return execute("Return role brief",items,{"Plan exact evidence reads":p,"Validate role request":[{json:f.q}]},graph)[0].json}
test("candidate export reproducible and inactive",()=>{const a=fs.readFileSync(path.join(__dirname,"batch.cjs"),"utf8");assert.deepEqual(transform(original,a),candidate);assert.equal(candidate.active,false);assert.equal(candidate.settings.availableInMCP,false);assert.equal(candidate.settings.callerPolicy,"none")});
test("no node added, no connection or HTTP setting changes",()=>{assert.equal(candidate.nodes.length,original.nodes.length);assert.deepEqual(candidate.connections,original.connections);const changed=candidate.nodes.filter((n,i)=>JSON.stringify(n)!==JSON.stringify(original.nodes[i])).map(n=>n.name).sort();assert.deepEqual(changed,["Plan exact evidence reads","Return role brief"]);assert.ok(candidate.nodes.filter(n=>n.type==="n8n-nodes-base.httpRequest").every(n=>n.parameters.method==="GET"&&n.parameters.authentication==="none"))});
test("ordered actual Code nodes B",()=>{const f=fixture();const r=result(f);assert.equal(r.assignment.mode,"CANONICAL");assert.equal(r.assignment.claim_branch,"orchestration");assert.equal(r.validation.status,"COMPLETION_REJECTED")});
test("reverse state responses works in candidate but fails in old",()=>{const f=fixture();const reversed=f.inputs.slice().reverse();assert.throws(()=>plan(f,reversed,original));const p=plan(f,reversed);assert.equal(p[0].json.base.state.revision,16);assert.equal(p[0].json.base.lane.role,"B")});
test("duplicate state pairing fails closed",()=>{const f=fixture();f.inputs[2].pairedItem.item=0;assert.throws(()=>plan(f),/INVALID_ASSOCIATION/)});
test("missing required state fails closed",()=>{const f=fixture();f.inputs[0].json.statusCode=503;assert.throws(()=>plan(f),/REQUIRED_UNAVAILABLE_state/)});
test("A independent lane result",()=>{const f=fixture("A");assert.equal(result(f).assignment.mode,"INDEPENDENT")});
test("complete evidence ordered and reversed, never product accepted",()=>{const f=fixture("C",true),p=plan(f);assert.equal(p.length,5);const a=result(f,p),b=result(f,p,evidence(f).reverse());assert.equal(a.validation.engineering_status,"READY_FOR_C_REVIEW");assert.deepEqual(a.validation,b.validation);assert.equal(b.validation.status,"COMPLETION_REJECTED");assert.equal(b.validation.product_accepted,false)});
test("optional evidence failure explicit and rejects engineering ready",()=>{const f=fixture("C",true),e=evidence(f);e[3].json.statusCode=503;const r=result(f,plan(f),e.reverse());assert.deepEqual(r.unavailable_evidence,[{key:"jobs",statusCode:503}]);assert.equal(r.validation.engineering_status,"ENGINEERING_EVIDENCE_INCOMPLETE")});
test("missing spec fails closed",()=>{const f=fixture();const e=evidence(f);e[0].json.statusCode=404;assert.throws(()=>result(f,plan(f),e),/REQUIRED_UNAVAILABLE_spec/)});
test("duplicate CI association rejected",()=>{const f=fixture("C",true),e=evidence(f);e[4].pairedItem.item=3;assert.throws(()=>result(f,plan(f),e),/INVALID_ASSOCIATION/)});
test("paused project cannot produce actionable assignment",()=>{const f=fixture();f.state.paused=true;f.inputs[0]=response(0,f.state);assert.equal(result(f).assignment.mode,"PAUSED")});
test("source base input remains unchanged",()=>{const f=fixture("C",true),p=plan(f),before=JSON.stringify(p);result(f,p,evidence(f).reverse());assert.equal(JSON.stringify(p),before)});

test("expired canonical B lease points to canonical ref and requires reconciliation",()=>{const f=fixture();f.state.lease={owner:"B",expires_utc:"2026-11-29T09:54:30Z"};f.inputs[0]=response(0,f.state);const a=result(f).assignment;assert.equal(a.mode,"RECONCILE_OWN_LEASE");assert.equal(a.task_id,"F2-MENU-001");assert.equal(a.claim_branch,"orchestration");assert.equal(a.claim_head,H);assert.equal(a.revision,16);assert.equal(a.lease_reconciliation_required,true)});
