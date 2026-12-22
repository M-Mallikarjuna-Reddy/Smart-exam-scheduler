"use strict";
const $ = id => document.getElementById(id);
const {students, sessions} = data;
function html(value) {
  return String(value).replaceAll("&","&amp;").replaceAll("<","&lt;")
    .replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
}
function csvCell(value) {
  const raw=String(value);
  const safe=/^\s*[=+@-]/.test(raw) ? "'"+raw : raw;
  return '"'+safe.replaceAll('"','""')+'"';
}
const find = id => sessions.find(s => s.id === id);
const student = id => students.find(s => s.id === id);
const key = "smart-exams-may-2026-v1";
let rows = [], active = students[0], coordinator = false, pending, timer, saved = true;
const left = s => s.seats - rows.filter(r => r[1] === s.id).length;
const mine = () => sessions.filter(s => rows.some(([u,id]) => u === active.id && id === s.id));
const date = s => new Date(s.date+"T12:00:00").toLocaleDateString("en-GB",{weekday:"short",day:"numeric",month:"short"});
const time = s => [s.start,s.end].map(v=>v.replace(/^0/,"")).join(" – ");
function reason(user, s, list) {
  if (!user || !s || !user.subjects.includes(s.code) || user.department !== s.dept || user.course !== s.course) return "Ineligible";
  const booked = list.filter(r=>r[0]===user.id).map(r=>find(r[1]));
  if (booked.some(b=>b.code===s.code)) return "Already booked";
  if (booked.some(b=>b.slot===s.slot)) return "Time clash";
  if (list.filter(r=>r[1]===s.id).length>=s.seats) return "Full";
  return "";
}
const profileKey = key + "-profile";
let version = null, busy = false;
function restore() {
  try {
    const raw = localStorage.getItem(key);
    const history = JSON.parse(raw || "[]");
    if (!Array.isArray(history)) throw new Error();
    const valid = [];
    for (const entry of history) {
      if (!Array.isArray(entry) || entry.length !== 2) continue;
      const [u,id] = entry;
      if (!reason(student(u),find(id),valid)) valid.push(entry);
    }
    rows = valid;
    version = raw;
    saved = true;
    if (valid.length !== history.length) tell("Skipped invalid or outdated bookings.");
  } catch { saved = false; }
}
restore();
try { active = student(localStorage.getItem(profileKey)) || active; } catch {}

function replacement(s) {
  return rows.filter(([u,id])=>u!==active.id || find(id).code!==s.code);
}

// Search all combinations for the small demo, keeping confirmed seats fixed.
// Prefer fewer exams on the same day, then earlier sessions.
function suggest(user, existing) {
  const fixed=existing.filter(r=>r[0]===user.id).map(r=>find(r[1]));
  const missing=user.subjects.filter(c=>!fixed.some(s=>s.code===c));
  let best=null, score=Infinity;
  function visit(chosen, list){
    if (chosen.length===missing.length) {
      const all=fixed.concat(chosen);
      const penalty=all.length-new Set(all.map(s=>s.date)).size;
      if (penalty<score) { best=chosen; score=penalty; }
      return;
    }
    for(const s of sessions){
      if(s.code!==missing[chosen.length] || reason(user,s,list)) continue;
      visit([...chosen,s],[...list,[user.id,s.id]]);
      if(score===0) break;
    }
  }
  visit([],existing);
  return best;
}
function previewPlan(){
  const plan=suggest(active,rows);
  if (!plan) return tell("No complete plan fits. Try switching an existing booking.");
  if (!plan.length) return tell("All subjects are booked.");
  const extra=plan.map(s=>[active.id,s.id]);
  const summary=sessions.filter(s=>plan.includes(s)).map(s=>
    s.code+" · "+s.name+"\n"+date(s)+" · "+time(s)+"\n"+s.location).join("\n\n");
  ask("Book "+plan.length+" remaining "+(plan.length===1?"exam":"exams")+"?",summary,
      "Confirm plan",()=>update([...rows,...extra],"All subjects booked"));
}

function tell(message) {
  $("toast").textContent=message;
  clearTimeout(timer);
  timer=setTimeout(()=>$("toast").textContent="",3500);
}
function sessionRow(s) {
  const multi=s.location.includes(" | ");
  const [block,floor,room] = multi ? ["", "", "Multiple rooms"] : s.location.split(", ");
  const booked=mine().includes(s);
  const swap=mine().some(b=>b.code===s.code);
  const why=reason(active,s,replacement(s));
  return `<div class="slot ${booked&&!coordinator?"selected":""}">
    <div><b>${date(s)}</b><small>${html(time(s))}</small></div>
    <div><b title="${html(s.location)}">${html(room)}</b><small>${multi?html(s.location):html(block)+" · "+html(floor)}</small></div>
    <span class="avail">${booked&&!coordinator?"✓ Booked":left(s)+" / "+s.seats+" free"}</span>
    ${coordinator?`<b>${html(s.id)}</b>`:booked?`<button data-cancel="${html(s.id)}" aria-label="Cancel ${html(s.code)} on ${date(s)}">Cancel</button>`:why?`<small>${why}</small>`:`<button class="primary" data-book="${html(s.id)}" aria-label="${swap?"Switch":"Book"} ${html(s.code)} on ${date(s)} at ${html(s.start)}">${swap?"Switch":"Book"}</button>`}
  </div>`;
}
function cards(list) {
  return [...new Set(list.map(s=>s.code))].map(code=>{
    const group=list.filter(s=>s.code===code), s=group[0];
    const symbol={CS:"&lt;/&gt;",MA:"∑",OS:"▣",EC:"∿",AI:"✧",DB:"▤",PY:"{ }"}[code.slice(0,2)];
    return `<article><div class="subject"><span class="icon" aria-hidden="true">${symbol}</span>
      <div><h3>${html(s.name)}</h3><small>${html(code)} · ${html(s.dept)}</small></div></div>
      ${group.map(sessionRow).join("")}</article>`;
  }).join("") || "<p>No matching sessions. Try another department or subject.</p>";
}
function exportsBar(empty=false) {
  return `<div class="actions"><button id="csv" ${empty?"disabled":""}>Export CSV</button>
    <button id="print" ${empty?"disabled":""}>Print / PDF</button></div>`;
}
function draw() {
  $("avatar").textContent=active.name[0];
  $("student").setAttribute("aria-pressed",!coordinator);
  $("admin").setAttribute("aria-pressed",coordinator);
  $("title").textContent=coordinator?"Session overview":"Exam booking";
  $("subtitle").textContent=coordinator?"Review seat usage for this browser’s demo.":"Choose one session for each subject.";
  $("storage").textContent=saved?"Demo only. Bookings stay in this browser.":"Demo only. Bookings may be lost on refresh.";
  const selected=mine(), codes=active.subjects;
  $("mobilebar").hidden=coordinator;
  $("mobilebar").innerHTML=`<a href="#plan">My timetable · ${selected.length}/${codes.length}</a>
    ${selected.length<codes.length?'<button class="primary" id="quick">Suggest plan</button>':"✓ Complete"}`;
  if(coordinator){
    $("content").innerHTML=`<section class="panel"><div class="tools">
      <input id="search" type="search" placeholder="Find a subject, session or room" aria-label="Find a subject, session or room">
      <select id="dept" aria-label="Department"><option value="">All departments</option>
      ${[...new Set(sessions.map(s=>s.dept))].map(d=>"<option>"+html(d)+"</option>").join("")}</select>
      <select id="day" aria-label="Exam date"><option value="">All dates</option>
      ${[...new Set(sessions.map(s=>s.date))].map(d=>`<option value="${html(d)}">${date(sessions.find(s=>s.date===d))}</option>`).join("")}</select>
      <select id="capacity" aria-label="Availability"><option value="">All seats</option><option value="available">Seats free</option><option value="full">Full</option></select>
      <button id="clear">Clear filters</button></div><h2 id="total" aria-live="polite"></h2><div id="results"></div>${exportsBar()}</section>`;
    $("search").oninput=$("dept").onchange=$("day").onchange=$("capacity").onchange=filter;
    $("clear").onclick=()=>{
      for (const id of ["search","dept","day","capacity"]) $(id).value="";
      filter();
    };
    filter();
  } else {
    const ordered=[...selected.map(s=>s.code),...codes.filter(c=>!selected.some(s=>s.code===c))];
    const plan=ordered.map(code=>{
      const item=selected.find(s=>s.code===code);
      return `<div class="plan"><span class="mark ${item?"done":""}">${item?"✓":""}</span>
      <div><b>${html(sessions.find(s=>s.code===code).name)}</b>
      ${item?`<small>${date(item)} · ${html(time(item))}</small><small>${html(item.location)}</small>`:"<small>Choose a session</small>"}</div></div>`;
    }).join("");
    $("content").innerHTML=`<div class="layout"><section>
      <div class="row"><h2>Available sessions</h2><small>${html(active.department)} · ${html(active.course)} · ${codes.length} subjects</small></div>
      ${cards(sessions.filter(s=>codes.includes(s.code)))}</section>
      <aside id="plan" tabindex="-1"><div class="row"><h2>My timetable</h2><b class="avail">${selected.length} of ${codes.length}</b></div>
      <progress value="${selected.length}" max="${codes.length}" aria-label="Subjects booked"></progress>
      <p class="quiet">${html(active.name)} · ${html(active.id)} · ${html(active.department)}</p>${plan}
      ${selected.length<codes.length?'<button class="primary suggest" id="suggest">Suggest remaining sessions</button>':'<p class="complete">✓ All subjects booked</p>'}
      ${exportsBar(!selected.length)}<a class="back" href="#main">Back to sessions</a></aside></div>`;
  }
  if(!coordinator && selected.length<codes.length){
    $("suggest").onclick=previewPlan;
    $("quick").onclick=previewPlan;
  }
  $("csv").onclick=download;
  $("print").onclick=()=>window.print();
}
function filtered(){
  return sessions.filter(s=>(!$("dept").value||s.dept===$("dept").value) &&
    (!$("day").value||s.date===$("day").value) &&
    (!$("capacity").value||($("capacity").value==="full"?left(s)===0:left(s)>0)) &&
    (s.id+" "+s.name+" "+s.location).toLowerCase().includes($("search").value.trim().toLowerCase()));
}
function filter(){
  const list=filtered();
  $("results").innerHTML=cards(list);
  $("total").textContent=list.length+" sessions · "+list.reduce((n,s)=>n+s.seats-left(s),0)+" of "+list.reduce((n,s)=>n+s.seats,0)+" seats booked";
  $("csv").disabled=$("print").disabled=!list.length;
}
function download(){
  const list=coordinator?filtered():mine();
  const table=[["Session","Subject","Date","Start","End","Location","Seats free","Capacity"],
    ...list.map(s=>[s.id,s.name,s.date,s.start,s.end,s.location,left(s),s.seats])];
  const csv=table.map(row=>row.map(csvCell).join(",")).join("\r\n");
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  link.download=(coordinator?"sessions":active.id)+"-may-2026.csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),5000);
}
function ask(title,detail,action,callback){
  if(busy) return tell("Please wait for validation.");
  $("question").textContent=title;
  $("detail").textContent=detail;
  $("confirm").textContent=action;
  pending=callback;
  $("modal").returnValue="";
  $("modal").showModal();
}
async function update(next,message){
  if (busy) return;
  if(data.server){
    busy=true;
    try{
      const res=await fetch("/api/validate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(next)});
      if(!res.ok) return tell((await res.json()).error);
    }catch{return tell("Could not validate. Check the local server.");} finally { busy=false; }
  }
  try{
    if(saved && localStorage.getItem(key)!==version){
      restore();
      draw();
      return tell("Bookings changed in another tab. Please try again.");
    }
    version=JSON.stringify(next);
    localStorage.setItem(key,version);
    saved=true;
  }catch{saved=false;}
  rows=next;
  draw();
  const target = document.querySelector?.("[data-cancel], [data-book]");
  if (target && !coordinator) target.focus({preventScroll:true});
  tell(message);
}
$("modal").onclose=()=>{if($("modal").returnValue==="ok") pending();};
$("content").onclick=e=>{
  const {book,cancel}=e.target.dataset;
  const s=find(book||cancel);
  if(!s) return;
  const details=active.name+" · "+s.name+"\n"+date(s)+" · "+time(s)+"\n"+s.location;
  if(book){
    const previous=mine().find(b=>b.code===s.code);
    const kept=replacement(s);
    const error=reason(active,s,kept);
    if(error) return tell(error);
    const note=previous?"Replace "+date(previous)+" · "+time(previous)+" with\n":"";
    ask((previous?"Switch ":"Book ")+s.code+"?",note+details,previous?"Switch session":"Confirm booking",
      ()=>update([...kept,[active.id,s.id]],s.code+(previous?" rescheduled":" booked")));
  }else{
    ask("Cancel "+s.code+"?",details,"Cancel booking",()=>update(rows.filter(([u,id])=>u!==active.id||id!==s.id),"Booking cancelled"));
  }
};
$("profile").innerHTML=students.map(s=>`<option value="${html(s.id)}">${html(s.name)} · ${html(s.id)}</option>`).join("");
$("profile").value=active.id;
$("profile").onchange=()=>{
  active=student($("profile").value);
  try{localStorage.setItem(profileKey,active.id);}catch{}
  coordinator=false;
  draw();
};
if (typeof window !== "undefined") window.addEventListener("storage",event=>{
  if(event.key!==key && event.key!==null) return;
  $("modal").close("cancel");
  restore();
  draw();
  tell("Bookings updated from another tab.");
});
$("reset").onclick=()=>ask("Reset demo?","Clear all demo students’ bookings in this browser.","Reset demo",()=>update([],"Demo reset"));
$("student").onclick=()=>{coordinator=false;draw();};
$("admin").onclick=()=>{coordinator=true;draw();};
draw();
