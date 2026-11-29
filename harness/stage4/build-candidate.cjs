function transform(workflow,adapterSource){
 const out=JSON.parse(JSON.stringify(workflow));
 const suffix="\nmodule.exports={joinBatch};";
 if(!adapterSource.trimEnd().endsWith(suffix))throw Error("unexpected adapter export");
 const adapter=adapterSource.trimEnd().slice(0,-suffix.length);
 const node=name=>{const a=out.nodes.filter(n=>n.name===name);if(a.length!==1||typeof a[0].parameters?.jsCode!=="string")throw Error("invalid node "+name);return a[0]};
 function once(code,old,replacement){if(code.split(old).length!==2)throw Error("anchor mismatch");return code.replace(old,replacement)}
 const plan=node("Plan exact evidence reads");
 const oldPlan='const items=$input.all();const planned=$("Plan role-only snapshot").all();if(items.length!==3||planned.length!==3)throw Error("INCOMPLETE_BATCH");const snapshot={};for(let i=0;i<items.length;i++){const p=planned[i].json,r=items[i].json;if(r.statusCode!==200||typeof (r.data??r.body)!=="string")throw Error("GITHUB_UNAVAILABLE_"+p.key);snapshot[p.key]=JSON.parse(r.data??r.body);}';
 const newPlan='const items=$input.all();const planned=$("Plan role-only snapshot").all();if(planned.length!==3)throw Error("INCOMPLETE_BATCH");const snapshot=joinBatch(planned.map(p=>({key:p.json.key,required:true})),items).values;';
 plan.parameters.jsCode=adapter+"\n"+once(plan.parameters.jsCode,oldPlan,newPlan);
 const result=node("Return role brief");
 const oldResult='const items=$input.all(),p=$("Plan exact evidence reads").all();if(items.length!==p.length||!p.length)throw Error("INCOMPLETE_EVIDENCE_BATCH");const x=p[0].json.base;x.evidence={};for(let i=0;i<p.length;i++){const key=p[i].json.key,r=items[i].json;if(r.statusCode!==200||typeof (r.data??r.body)!=="string"){if(key==="spec")throw Error("SPEC_UNAVAILABLE");continue;}if(key==="spec")x.spec=r.data??r.body;else x.evidence[key]=JSON.parse(r.data??r.body);}';
 const newResult='const items=$input.all(),p=$("Plan exact evidence reads").all();if(!p.length)throw Error("INCOMPLETE_EVIDENCE_BATCH");const joined=joinBatch(p.map(v=>({key:v.json.key,required:v.json.key==="spec"})),items);const x={...p[0].json.base,spec:joined.values.spec,evidence:Object.fromEntries(Object.entries(joined.values).filter(([k])=>k!=="spec"))};';
 result.parameters.jsCode=adapter+"\n"+once(once(result.parameters.jsCode,oldResult,newResult),'requests:4+p.length,observed_utc:now','requests:4+p.length,unavailable_evidence:joined.missing,observed_utc:now');
 result.parameters.jsCode=once(result.parameters.jsCode,"function leaseInfo(l){if(l==null)return null;if(!isRole(l.owner)||!date(l.expires??l.expires_at))fail(\"INVALID_LEASE\");return {owner:l.owner,expires:l.expires??l.expires_at,reconcile:true}}","function leaseInfo(l){if(l==null)return null;if(!isRole(l.owner))fail(\"INVALID_LEASE\");const expiry=[\"expires\",\"expires_at\",\"expires_utc\"].filter(k=>Object.hasOwn(l,k)).map(k=>l[k]);if(!expiry.length||expiry.some(v=>!date(v))||new Set(expiry.map(v=>Date.parse(v))).size!==1)fail(\"INVALID_LEASE\");return {owner:l.owner,expires:expiry[0],reconcile:true}}");
 out.name="Studio Harness V2.3 — Fast Role Brief CANDIDATE";
 out.active=false;out.settings={...out.settings,availableInMCP:false,callerPolicy:"none"};
 return out;
}
module.exports={transform};
if(require.main===module){const fs=require("node:fs"),path=require("node:path");const root=__dirname;const original=JSON.parse(fs.readFileSync(path.join(root,"../v2/workflows/fast.json"),"utf8"));const adapter=fs.readFileSync(path.join(root,"batch.cjs"),"utf8");const text=JSON.stringify(transform(original,adapter),null,2)+"\n";const dest=path.join(root,"fast-v23.candidate.json");if(process.argv.includes("--check")){if(fs.readFileSync(dest,"utf8")!==text)throw Error("candidate export drift");console.log("CANDIDATE_REPRODUCIBLE");}else fs.writeFileSync(dest,text);}
