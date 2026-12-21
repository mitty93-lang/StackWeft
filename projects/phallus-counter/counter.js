"use strict";
(() => {
  const label = /^[A-Za-z0-9][A-Za-z0-9_.:/@+\-]{0,127}$/;
  const validLabel = v => typeof v === "string" && v === v.trim() && label.test(v);
  function createCounter() {
    const entries = new Map();
    return Object.freeze({
      record(event) {
        if (!event || !validLabel(event.id) || !validLabel(event.model) ||
            !["failure","success","unscored"].includes(event.outcome)) throw Error("Invalid outcome metadata");
        const {id, model, outcome} = event;
        const previous = entries.get(id);
        if (previous) {
          if (previous.model !== model || previous.outcome !== outcome) throw Error("Conflicting duplicate ID");
          return Object.freeze({added:false, failure:false});
        }
        entries.set(id,{model,outcome});
        return Object.freeze({added:true, failure:outcome==="failure"});
      },
      counts(model) {
        const result={failure:0,success:0,unscored:0};
        for (const row of entries.values()) if (model===undefined || model===row.model) result[row.outcome]++;
        return result;
      }
    });
  }
  function project(counts,horizon,minimum=1) {
    if (!Number.isSafeInteger(horizon) || horizon<1 || horizon>1000000 ||
        !Number.isSafeInteger(minimum) || minimum<1 || minimum>1000000) throw Error("Use whole numbers from 1 to 1,000,000");
    const {failure,success}=counts;
    const scored=failure+success;
    if (scored<minimum) return null;
    return {failures:horizon*(failure/scored), successes:horizon*(success/scored),
            trend:failure>success?"More failures":success>failure?"More successes":"Tie"};
  }
  // Caller supplies a preclassified outcome. Neither payload nor return value is retained.
  function wrapOutcome(counter, metadata, invoke, classify, onRecord=()=>{}) {
    if (typeof invoke!=="function" || typeof classify!=="function") throw Error("Wrapper needs invoke and classify functions");
    return async (...args) => {
      let value, cause, threw=false;
      try { value=await invoke(...args); } catch (err) { cause=err; threw=true; }
      const outcome=await classify(threw ? {threw:true,error:cause} : {threw:false,value});
      const event=typeof metadata==="function" ? metadata(...args) : metadata;
      const appended=counter.record({id:event.id,model:event.model,outcome});
      onRecord(appended);
      if (threw) throw cause;
      return value;
    };
  }
  function mount(doc, options={}) {
    const at=id=>doc.getElementById(id);
    const counter=createCounter();
    const reduced=options.reducedMotion ?? (()=>globalThis.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false);
    let animation;
    function update() {
      const model=at("filter").value.trim()||undefined;
      const x=counter.counts(model);
      at("count").textContent=String(x.failure);
      at("stats").textContent=`Failure-to-success ${x.failure}:${x.success} | Failure rate ${x.failure+x.success ? x.failure+"/"+(x.failure+x.success) : "undefined"} | Unscored ${x.unscored}`;
      try {
        const guess=project(x,Number(at("horizon").value),Number(at("minimum").value));
        at("projection").textContent=guess ? `Expected: ${guess.trend}. ${guess.failures.toFixed(2)} failures / ${guess.successes.toFixed(2)} successes, if the observed mix holds.` : "Not enough scored events for this projection.";
      } catch (error) { at("projection").textContent=error.message; }
    }
    function record(event) {
      const result=counter.record(event);
      update();
      if (result.failure) {
        at("motion").hidden=false;
        if (animation) animation.cancel();
        if (!reduced() && at("johnson").animate) {
          animation=at("johnson").animate([
            {transform:"translateX(0px)",opacity:1},
            {transform:"translateX(57px)",opacity:1,offset:0.78},
            {transform:"translateX(70px) scale(.72)",opacity:0}
          ],{duration:520,easing:"ease-in",fill:"forwards"});
        }
      }
      return result;
    }
    at("entry").addEventListener("submit",event=>{
      event.preventDefault();
      try {
        const outcome=event.submitter?.value || at("outcome").value;
        const seen=record({id:at("event-id").value,model:at("model").value,outcome});
        at("status").textContent=seen.added ? "Recorded." : "Duplicate: no change.";
      } catch(error){at("status").textContent=error.message;}
    });
    for(const id of ["filter","horizon","minimum"]) at(id).addEventListener("input",update);
    update();
    return Object.freeze({record,counts:counter.counts});
  }
  const api=Object.freeze({createCounter,project,wrapOutcome,mount});
  if (typeof module!=="undefined") module.exports=api;
  else globalThis.PhallusCounter=api;
})();
