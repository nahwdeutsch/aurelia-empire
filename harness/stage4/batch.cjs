// RED baseline: the same positional association pattern as the exported V2 workflow.
// This intentionally incomplete adapter is isolated to the stage4 test branch.
function joinBatch(plans,responses){
 if(plans.length!==responses.length)throw Error("INCOMPLETE_BATCH");
 const values={},missing=[];
 for(let i=0;i<plans.length;i++){
  const p=plans[i],r=responses[i].json;
  if(r.statusCode!==200||typeof(r.data??r.body)!=="string"){if(p.required)throw Error("REQUIRED_UNAVAILABLE");continue;}
  values[p.key]=p.key==="spec"?r.data??r.body:JSON.parse(r.data??r.body);
 }
 return {values,missing};
}
module.exports={joinBatch};
