"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),cp=require("node:child_process");
const {createCounter,project,wrapOutcome,mount}=require("./counter.js");
(async()=>{
 const bins=fs.readFileSync("example.jsonl","utf8").trim().split("\n").map(JSON.parse);
 const py=JSON.parse(cp.execFileSync("python3",["-B","phallus_counter.py","example.jsonl","--format","json"]));
 const c=createCounter();bins.forEach(e=>c.record(e));
 for (const [m,row] of Object.entries(py.by_model)) {
  const x=c.counts(m);assert.equal(x.failure,row.failures);assert.equal(x.success,row.successes);assert.equal(x.unscored,row.unscored);
 }
 assert.deepEqual(project(c.counts(),10,4),{failures:5,successes:5,trend:"Tie"});
 assert.equal(project(c.counts(),10,5),null);
 assert.equal(project(c.counts("alpha"),10,1).trend,"More successes");
 assert.equal(project(c.counts("beta"),10,1).trend,"More failures");
 assert.throws(()=>project(c.counts(),0),/whole numbers/);
 assert.throws(()=>c.record({...bins[0],outcome:"success"}),/Conflicting/);
 const control=()=>({value:"",textContent:"",hooks:{},addEventListener(t,h){this.hooks[t]=h;}});
 const nodes=new Map(), at=id=>{if(!nodes.has(id))nodes.set(id,control());return nodes.get(id);};
 at("horizon").value="20";at("minimum").value="1";
 let animated=0, reduced=false;
 at("johnson").animate=()=>{animated++;return {cancel(){}};};
 const ui=mount({getElementById:at},{reducedMotion:()=>reduced});
 ui.record(bins[0]);ui.record(bins[0]);ui.record(bins[1]);
 assert.equal(animated,1);assert.equal(at("count").textContent,"1");
 assert.equal(at("motion").hidden,false);
 reduced=true;ui.record(bins[4]);assert.equal(animated,1);assert.equal(at("count").textContent,"2");
 assert.match(at("projection").textContent,/More failures/);
 at("filter").value="alpha";at("filter").hooks.input();assert.equal(at("count").textContent,"1");
 at("event-id").value="normal";at("model").value="alpha";at("outcome").value="success";
 at("entry").hooks.submit({preventDefault(){},submitter:{value:""}});assert.equal(at("count").textContent,"1");
 const error=Error("synthetic");
 const wrapped=wrapOutcome(c,{id:"wrapped",model:"alpha"},()=>{throw error;},r=>r.threw?"failure":"unscored");
 await assert.rejects(wrapped,e=>e===error);
 assert.equal(c.counts("alpha").failure,2);
 const html=fs.readFileSync("index.html","utf8");
 assert.ok(html.includes(fs.readFileSync("counter.js","utf8")));assert.match(html,/id="count"/);assert.match(html,/<svg class="motion"/);assert.match(html,/id="johnson"/);
 console.log("Actual Python CLI parity, synthetic wrapper, projection and DOM-contract checks passed");
})().catch(e=>{console.error(e);process.exitCode=1;});
