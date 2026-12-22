"use strict";
const $ = id => document.getElementById(id);
const {students, sessions} = data;
const find = id => sessions.find(s => s.id === id);
const student = id => students.find(s => s.id === id);
const key = "smart-exams-may-2026-v1";
let rows = [], active = students[0], coordinator = false, pending, timer, saved = true;
const left = s => s.seats - rows.filter(r => r[1] === s.id).length;
const mine = () => sessions.filter(s => rows.some(([u,id]) => u === active.id && id === s.id));
const date = s => new Date(s.date+"T12:00:00").toLocaleDateString("en-GB",{weekday:"short",day:"numeric",month:"short"});
const time = s => [s.start,s.end].map(v=>v.replace(/^0/,"")).join(" – ");
function reason(user, s, list) {
  if (!user || !s || !user.subjects.includes(s.code) || user.department !== s.dept) return "Ineligible";
  const booked = list.filter(r=>r[0]===user.id).map(r=>find(r[1]));
  if (booked.some(b=>b.code===s.code)) return "Already booked";
  if (booked.some(b=>b.slot===s.slot)) return "Time clash";
  if (list.filter(r=>r[1]===s.id).length>=s.seats) return "Full";
  return "";
}
try {
  const history = JSON.parse(localStorage.getItem(key)||"[]");
  for (const [u,id] of history) if (!reason(student(u),find(id),rows)) rows.push([u,id]);
} catch { saved = false; }

function tell(message) {
  $("toast").textContent=message;
  clearTimeout(timer);
  timer=setTimeout(()=>$("toast").textContent="",3500);
}
function sessionRow(s) {
  const [block,floor,room] = s.location.split(", ");
  const booked=mine().includes(s), why=reason(active,s,rows);
  return `<div class="slot ${booked&&!coordinator?"selected":""}">
    <div><b>${date(s)}</b><small>${time(s)}</small></div>
    <div><b title="${s.location}">${room}</b><small>${block} · ${floor}</small></div>
    <span class="avail">${booked&&!coordinator?"✓ Booked":left(s)+" / "+s.seats+" free"}</span>
    ${coordinator?`<b>${s.id}</b>`:booked?`<button data-cancel="${s.id}">Cancel</button>`:why?`<small>${why}</small>`:`<button class="primary" data-book="${s.id}" aria-label="Book ${s.code} on ${date(s)} at ${s.start}">Book</button>`}
  </div>`;
}
function cards(list) {
  return [...new Set(list.map(s=>s.code))].map(code=>{
    const group=list.filter(s=>s.code===code), s=group[0];
    const symbol={CS:"&lt;/&gt;",MA:"∑",OS:"▣",EC:"∿",AI:"✧",DB:"▤",PY:"{ }"}[code.slice(0,2)];
    return `<article><div class="subject"><span class="icon" aria-hidden="true">${symbol}</span>
      <div><h3>${s.name}</h3><small>${code} · ${s.dept}</small></div></div>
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
  if(coordinator){
    $("content").innerHTML=`<section class="panel"><div class="tools">
      <input id="search" type="search" placeholder="Find a subject or code" aria-label="Find a subject or code">
      <select id="dept" aria-label="Department"><option value="">All departments</option>
      ${[...new Set(sessions.map(s=>s.dept))].map(d=>"<option>"+d+"</option>").join("")}</select>
      </div><h2 id="total"></h2><div id="results"></div>${exportsBar()}</section>`;
    $("search").oninput=$("dept").onchange=filter;
    filter();
  } else {
    const plan=codes.map(code=>{
      const item=selected.find(s=>s.code===code);
      return `<div class="plan"><span class="mark ${item?"done":""}">${item?"✓":""}</span>
      <div><b>${sessions.find(s=>s.code===code).name}</b>
      ${item?`<small>${date(item)} · ${time(item)}</small><small>${item.location}</small>`:"<small>Choose a session</small>"}</div></div>`;
    }).join("");
    $("content").innerHTML=`<div class="layout"><section>
      <div class="row"><h2>Available sessions</h2><small>${active.department} · ${active.course} · ${codes.length} subjects</small></div>
      ${cards(sessions.filter(s=>codes.includes(s.code)))}</section>
      <aside><div class="row"><h2>My timetable</h2><b class="avail">${selected.length} of ${codes.length}</b></div>
      <progress value="${selected.length}" max="${codes.length}" aria-label="Subjects booked"></progress>
      <p class="quiet">${active.name} · ${active.id} · ${active.department}</p>${plan}${exportsBar(!selected.length)}</aside></div>`;
  }
  $("csv").onclick=download;
  $("print").onclick=()=>window.print();
}
function filtered(){
  return sessions.filter(s=>(!$("dept").value||s.dept===$("dept").value) &&
    (s.code+" "+s.name).toLowerCase().includes($("search").value.trim().toLowerCase()));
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
  const csv=table.map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(",")).join("\r\n");
  const link=document.createElement("a");
  link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  link.download=(coordinator?"sessions":active.id)+"-may-2026.csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),5000);
}
function ask(title,detail,action,callback){
  $("question").textContent=title;
  $("detail").textContent=detail;
  $("confirm").textContent=action;
  pending=callback;
  $("modal").returnValue="";
  $("modal").showModal();
}
async function update(next,message){
  if(data.server){
    try{
      const res=await fetch("/api/validate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(next)});
      if(!res.ok) return tell((await res.json()).error);
    }catch{return tell("Could not validate. Check the local server.");}
  }
  rows=next;
  try{localStorage.setItem(key,JSON.stringify(rows));saved=true;}catch{saved=false;}
  draw();
  tell(message);
}
$("modal").onclose=()=>{if($("modal").returnValue==="ok") pending();};
$("content").onclick=e=>{
  const {book,cancel}=e.target.dataset;
  const s=find(book||cancel);
  if(!s) return;
  const details=active.name+" · "+s.name+"\n"+date(s)+" · "+time(s)+"\n"+s.location;
  if(book){
    const error=reason(active,s,rows);
    if(error) return tell(error);
    ask("Book "+s.code+"?",details,"Confirm booking",()=>update([...rows,[active.id,s.id]],s.code+" booked"));
  }else{
    ask("Cancel "+s.code+"?",details,"Cancel booking",()=>update(rows.filter(([u,id])=>u!==active.id||id!==s.id),"Booking cancelled"));
  }
};
$("profile").innerHTML=students.map(s=>`<option value="${s.id}">${s.name} · ${s.id}</option>`).join("");
$("profile").onchange=()=>{active=student($("profile").value);coordinator=false;draw();};
$("reset").onclick=()=>ask("Reset demo?","Clear all demo students’ bookings in this browser.","Reset demo",()=>update([],"Demo reset"));
$("student").onclick=()=>{coordinator=false;draw();};
$("admin").onclick=()=>{coordinator=true;draw();};
draw();
