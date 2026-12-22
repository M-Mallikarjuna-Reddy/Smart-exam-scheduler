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
  localStorage:{getItem:()=>storage,setItem:(_,s)=>storage=s},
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
assert.match(el("content").innerHTML,/Already booked/);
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
