PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HabitGrid</title><style>
body{font-family:system-ui,sans-serif;max-width:640px;margin:2rem auto;padding:0 1rem;color:#1a1a1a}
h1{margin-bottom:.2rem}form{display:flex;gap:.5rem;margin:1rem 0}input{min-width:0;flex:1;padding:.5rem;border:1px solid #bbb;border-radius:6px}
button{padding:.5rem .8rem;border:0;border-radius:6px;background:#2b6cb0;color:#fff;cursor:pointer}
li{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem;padding:.6rem 0;border-bottom:1px solid #eee;list-style:none}
.streak{margin-left:auto;font-variant-numeric:tabular-nums;color:#555}.done{background:#2f855a}.del{background:#c53030}
.grid{display:flex;gap:2px}.cell{width:12px;height:12px;border-radius:2px;background:#e2e8f0}.cell.on{background:#2f855a}
small{color:#666}
.habit{overflow-wrap:anywhere;flex:1 1 140px}
input,button{font:inherit;min-height:44px}
button:disabled{cursor:default}
@media(max-width:580px){.habit{flex-basis:100%}.grid{flex-basis:100%}.streak{margin:0 auto 0 0}}
</style></head><body>
<h1>HabitGrid</h1><small>Track daily habits, keep your streak. Demo data only.</small>
<form id="f"><input id="name" aria-label="New habit" maxlength="40" placeholder="New habit, e.g. Read 10 pages" required><button>Add</button></form>
<ul id="list" style="padding:0"></ul><p id="msg" role="status"></p>
<script>
const $=s=>document.querySelector(s);
async function api(p,o){const r=await fetch(p,Object.assign({headers:{'Content-Type':'application/json'}},o));const j=await r.json();if(!r.ok)throw new Error(j.error||'error');return j}
let revision=0;
async function load(){const current=++revision;const hs=await api('/api/habits');if(current!==revision)return;
 $('#msg').textContent='';const ul=$('#list');ul.innerHTML='';
 for(const h of hs){const li=document.createElement('li');
  const cells=h.last14.map(d=>'<span class="cell '+(d?'on':'')+'"></span>').join('');
  li.innerHTML='<span class="habit"></span><span class="grid" role="img">'+cells+'</span><span class="streak">'+h.streak+'d</span>';
  li.querySelector('.habit').textContent=h.name;
  li.querySelector('.grid').setAttribute('aria-label',h.last14.filter(Boolean).length+' check-ins in the last 14 days');
  const b=document.createElement('button');b.textContent=h.done_today?'Done':'Check in';if(h.done_today){b.className='done';b.disabled=true}
  b.setAttribute('aria-label',b.textContent+' '+h.name);
  b.onclick=async()=>{try{await api('/api/habits/'+h.id+'/checkin',{method:'POST'});await load()}catch(e){$('#msg').textContent=e.message}};
  const d=document.createElement('button');d.textContent='x';d.className='del';d.setAttribute('aria-label','Delete '+h.name);
  d.onclick=async()=>{try{await api('/api/habits/'+h.id,{method:'DELETE'});await load()}catch(e){$('#msg').textContent=e.message}};
  li.append(b,d);ul.append(li)}
 if(!hs.length)ul.innerHTML='<li><small>No habits yet.</small></li>'}
$('#f').onsubmit=async e=>{
 e.preventDefault();
 const button=e.currentTarget.querySelector('button');
 if(button.disabled)return;
 const input=$('#name'),name=input.value;
 button.disabled=true;
 try{
  await api('/api/habits',{method:'POST',body:JSON.stringify({name})});
  if(input.value===name)input.value='';
  await load();
 }catch(x){$('#msg').textContent=x.message}
 finally{button.disabled=false}
};
load().catch(e=>{$('#msg').textContent=e.message});
</script></body></html>"""
