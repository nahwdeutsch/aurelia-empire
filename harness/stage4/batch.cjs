"use strict";
const KEYS=new Set(["state","priority","lane","spec","pr","run","jobs","artifacts"]);
const record=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
function joinBatch(plans,responses){
 if(!Array.isArray(plans)||!Array.isArray(responses)||!plans.length||plans.length!==responses.length)throw Error("INCOMPLETE_BATCH");
 const keys=new Set();
 for(const p of plans){
  if(!record(p)||!KEYS.has(p.key)||keys.has(p.key)||typeof p.required!=="boolean")throw Error("INVALID_PLAN");
  keys.add(p.key);
 }
 const byIndex=new Map();
 for(const response of responses){
  const pair=response?.pairedItem, i=pair?.item;
  if(!record(response)||!record(pair)||!Object.hasOwn(pair,"item")||!Number.isSafeInteger(i)||i<0||i>=plans.length||byIndex.has(i)||!record(response.json))throw Error("INVALID_ASSOCIATION");
  if(Object.hasOwn(pair,"input")&&pair.input!==0)throw Error("AMBIGUOUS_INPUT");
  byIndex.set(i,response.json);
 }
 const values=Object.create(null),missing=[];
 for(let i=0;i<plans.length;i++){
  const p=plans[i],r=byIndex.get(i);
  if(!r||!Number.isInteger(r.statusCode)||r.statusCode<100||r.statusCode>599)throw Error("INVALID_HTTP_STATUS_"+p.key);
  if(r.statusCode!==200){
   if(p.required)throw Error("REQUIRED_UNAVAILABLE_"+p.key);
   missing.push({key:p.key,statusCode:r.statusCode});continue;
  }
  if(Object.hasOwn(r,"data")&&Object.hasOwn(r,"body")&&r.data!==r.body)throw Error("CONFLICTING_PAYLOAD_"+p.key);
  const raw=r.data??r.body;
  if(typeof raw!=="string"||!raw.trim())throw Error("INVALID_PAYLOAD_"+p.key);
  if(p.key==="spec")values[p.key]=raw;
  else {
   const value=JSON.parse(raw);
   if(!record(value))throw Error("INVALID_JSON_OBJECT_"+p.key);
   values[p.key]=value;
  }
 }
 return {values,missing};
}
module.exports={joinBatch};
