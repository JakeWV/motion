'use strict';
// The file stays in this tab. A worker runs the same Python converter as the source folder.
const at=id=>document.getElementById(id),view=all.get('result');
view.loading=true;
let worker,ready,zip,shown,busy=false;
function say(text,kind=''){at('status').textContent=text;at('status').dataset.kind=kind}
function start(){
 if(worker)return ready;
 worker=new Worker('convert-worker.js',{type:'module'});
 ready=new Promise((good,bad)=>{
   worker.onmessage=({data})=>{
     if(data.step)say(data.step);
     else if(data.ready)good();
     else if(data.fatal){bad(new Error(data.fatal));finish()}
     else show(data);
   };
   worker.onerror=()=>{bad(new Error('worker'));finish()};
 });
 ready.catch(()=>{worker?.terminate();worker=null;say('The converter could not load. Check your connection and try again.','bad')});
 return ready;
}
function finish(){busy=false;at('drop').removeAttribute('aria-busy')}
let previous;
async function convert(name,buffer){
 if(busy)return;
 if(buffer.byteLength>256*2**20){say('This file is over 256 MB. Cut it into shorter takes first.','bad');return}
 busy=true;previous=[name,buffer];at('drop').setAttribute('aria-busy','true');at('result').hidden=true;at('fix').hidden=true;
 try{await start()}catch{finish();return}
 say('Converting '+name+'…');
 worker.postMessage({name,buffer:buffer.slice(0),names:at('names').value});
}
function plain(reason){
 return reason.split('. ').map(x=>x.startsWith('marker fit')||x.startsWith('joint fit')?'the skeleton sits a few centimeters off the dots in places'
   :x.includes('short gaps')?'short gaps in the dots were filled':x.includes('unresolved')?'some dots are missing'
   :x.includes('jumps')?'some dots jump or trade places':x.includes('60 ms')?'some dots are missing for a while'
   :x.includes('Contact gap')?'the distance between the two people changed':x).filter((x,i,a)=>x&&a.indexOf(x)===i).join(', ');
}
function show({json,bytes}){
 finish();
 const r=JSON.parse(json);
 if(!r.ok){
   say(r.error,'bad');
   if(r.labels.length){
     at('found').textContent=r.labels.join('  ');at('wanted').textContent=r.expected.join('  ');at('fix').hidden=false;
   }
   return;
 }
 zip=new Blob([bytes],{type:'application/zip'});shown=r;
 const skipped=r.groups-r.rows.length/2,cut=r.preview.cut;
 const rough=r.rows.filter(x=>x.quality==='rough').length,people=r.rows.length/2;
 say(`Done. ${people} ${people===1?'person':'people'}, ${r.rows[0].frames} frames at ${+r.rows[0].fps.toFixed(2)} fps.`+(skipped>0?` ${skipped} more marker ${skipped===1?'group was':'groups were'} left out, because the names did not match a whole body.`:''),rough||skipped>0?'warn':'good');
 at('shown').textContent=(people>2?'The preview shows the first two people. ':'')+(cut?`The preview shows the first ${cut.toFixed(0)} seconds. `:'')+(people>2||cut?'The files hold everything.':'');
 const list=at('files');list.replaceChildren();
 for(const row of r.rows){
   const li=document.createElement('li'),b=document.createElement('button'),p=document.createElement('p');
   b.textContent=`${r.name}-${row.output}.bvh ↓`;
   b.onclick=()=>save(new Blob([r.files[row.output]],{type:'text/plain'}),`${r.name}-${row.output}.bvh`);
   p.textContent=(row.output.startsWith('standard')?'Moved onto the shared skeleton, so reach and steps differ a little. ':'The performer’s own proportions. ')+'Fit to the dots: '+({checked:'good.',usable:'usable, ',rough:'rough, look it over, '}[row.quality])+(row.quality==='checked'?'':plain(row.reason)+'.')+(row.head_turned?` The head band sat tipped back, so the head was levelled by ${row.head_turned}°.`:'');
   li.append(b,p);list.append(li);
 }
 at('result').hidden=false;
 const who=document.querySelector('[data-tool=people]');who.hidden=r.preview.people<2;view.who=0;who.textContent='Both';
 loadPose('result',r.preview);
 at('result').scrollIntoView({behavior:reduced?'auto':'smooth',block:'start'});
}
function save(blob,name){
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),60000);
}
async function take(file){
 if(!file)return;
 if(!/\.c3d$/i.test(file.name)){say('Choose a .c3d file. Other formats are not read here.','bad');return}
 if(file.size>256*2**20){say('This file is over 256 MB. Cut it into shorter takes first.','bad');return}
 if(busy){say('Still converting the last file. One moment.','warn');return}
 try{convert(file.name,await file.arrayBuffer())}catch{say('This browser could not open the file. It may be too large for this device.','bad')}
}
const drop=at('drop'),pick=at('pick');
pick.onchange=()=>{take(pick.files[0]);pick.value=''};
for(const n of ['dragenter','dragover'])drop.addEventListener(n,e=>{e.preventDefault();drop.dataset.over=1});
for(const n of ['dragleave','drop'])drop.addEventListener(n,e=>{e.preventDefault();delete drop.dataset.over});
drop.addEventListener('drop',e=>take(e.dataTransfer.files[0]));
for(const n of ['dragover','drop'])addEventListener(n,e=>e.preventDefault());
at('sample').onclick=async()=>{
 try{const r=await fetch('engine/sample.c3d');if(!r.ok)throw 0;convert('sample.c3d',await r.arrayBuffer())}
 catch{say('The sample could not load. Check your connection.','bad')}
};
at('zip').onclick=()=>save(zip,shown.name+'-bvh.zip');
at('retry').onclick=()=>previous&&convert(...previous);
