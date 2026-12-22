// Exercise the standalone booking handlers with a minimal in-memory DOM.
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const data = JSON.parse(fs.readFileSync(0,"utf8"));
const script = fs.readFileSync(__dirname + "/../web/app.js","utf8");
const nodes = {};
let storage = "[]";
const el = id => nodes[id] ??= {value:"",setAttribute(){},showModal(){}};
const context = { data, document:{getElementById:el},
  localStorage:{getItem:k=>k.endsWith("profile")?null:storage,setItem:(k,s)=>{if(!k.endsWith("profile"))storage=s;}},
  setTimeout(){},clearTimeout(){} };
vm.runInNewContext(script,context);
function act(dataset){
  el("content").onclick({target:{dataset}});
  el("modal").returnValue="ok";
  el("modal").onclose();
}
assert.match(el("content").innerHTML,/Programming Fundamentals/);
act({book:"CS101-S1"});
assert.equal(JSON.parse(storage).length,1);
assert.match(el("content").innerHTML,/Switch/);
el("admin").onclick();
assert.match(el("total").textContent,/1 of 34/);
el("dept").value="ECE";
el("dept").onchange();
assert.doesNotMatch(el("results").innerHTML,/CS101/);
el("student").onclick();
act({cancel:"CS101-S1"});
assert.equal(storage,"[]");
el("profile").value="ST07";
el("profile").onchange();
assert.match(el("content").innerHTML,/Digital Circuits/);

// A suggested plan remains a preview until confirmed.
function confirm(){
  el("modal").returnValue="ok";
  el("modal").onclose();
}
function choose(id){
  el("profile").value=id;
  el("profile").onchange();
}
choose("ST01");
act({book:"CS101-S1"});
el("content").onclick({target:{dataset:{book:"CS101-S2"}}});
assert.match(el("question").textContent,/Switch/);
el("modal").returnValue="cancel";
el("modal").onclose();
assert.equal(JSON.parse(storage)[0][1],"CS101-S1");
act({book:"CS101-S2"});
assert.deepEqual(JSON.parse(storage),[["ST01","CS101-S2"]]);
el("suggest").onclick();
assert.equal(JSON.parse(storage).length,1);
confirm();
assert.equal(JSON.parse(storage).length,3);
assert.equal(JSON.parse(storage)[0][1],"CS101-S2");
assert.match(el("content").innerHTML,/All subjects booked/);
el("admin").onclick();
el("clear").onclick();
el("day").value="2026-05-02";
el("day").onchange();
assert.doesNotMatch(el("results").innerHTML,/OS202/);
el("search").value="G-101";
el("search").oninput();
assert.doesNotMatch(el("results").innerHTML,/G-102/);
el("capacity").value="full";
el("capacity").onchange();
assert.equal(el("csv").disabled,true);
el("reset").onclick();
confirm();
assert.equal(storage,"[]");

// Every demo student can get an individual conflict-free plan.
for(const user of data.students){
  const plan=context.suggest(user,[]);
  assert.equal(plan.length,user.subjects.length);
  assert.equal(new Set(plan.map(s=>s.slot)).size,plan.length);
  assert.ok(plan.every(s=>user.subjects.includes(s.code)));
}
const full=[["ST02","CS101-S1"],["ST03","CS101-S1"],["ST04","CS101-S1"],
            ["ST06","CS101-S2"]];
const blocked=JSON.parse(JSON.stringify(data.students[0]));
blocked.id="another-demo-student";
assert.equal(context.suggest(blocked,[...full,["ST01","CS101-S2"]]),null);
assert.equal(context.csvCell('=5+5'), "\"'=5+5\"");
assert.equal(context.html('<tag>'),"&lt;tag&gt;");
choose("ST01");
el("suggest").onclick();
storage='[["ST02","CS101-S1"]]';
confirm();
assert.deepEqual(JSON.parse(storage),[["ST02","CS101-S1"]]);
