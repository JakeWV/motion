'use strict';
const ICONS={"search": "<circle cx=\"10\" cy=\"10\" r=\"7.4\"/><path d=\"m16 16 5.5 5.5\"/>", "play": "<path d=\"M6 3 21 12 6 21Z\"/>", "pause": "<path d=\"M5 4h5v16H5zm9 0h5v16h-5z\"/>", "filters": "<path d=\"M3 7h5m4 0h9M3 17h9m4 0h5\"/><circle cx=\"10\" cy=\"7\" r=\"2.3\"/><circle cx=\"14\" cy=\"17\" r=\"2.3\"/>", "bookmark": "<path d=\"M5.5 4a1 1 0 0 1 1-1h11a1 1 0 0 1 1 1v17L12 16.5 5.5 21Z\"/>", "download": "<path d=\"M12 2v13m-5-5 5 5 5-5M4 15v5h16v-5\"/>", "arrow": "<path d=\"M5 19 19 5M6 5h13v13\"/>", "expand": "<path d=\"M15 4h5v5m0-5-6 6M4 15v5h5m-5 0 6-6\"/>", "close": "<path d=\"m6 6 12 12M6 18 18 6\"/>", "copy": "<rect x=\"8\" y=\"8\" width=\"12\" height=\"13\" rx=\"2\"/><path d=\"M15 5V3H4v13h1\"/>", "users": "<circle cx=\"9\" cy=\"8\" r=\"3\"/><path d=\"M2 20a7 7 0 0 1 14 0M16 5q6 3 0 6m1 3q5 1 5 6\"/>", "menu": "<path d=\"M3 6h18M3 12h18M3 18h18\"/>"};
(async()=>{
 const el=id=>document.getElementById(id),grid=el('grid'),icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24">'+ICONS[k]+'</svg>';
 study();
 let data;
 try{const r=await fetch('library.json');if(!r.ok)throw 0;data=await r.json()}
 catch{el('total').value='The full list could not load. Reload the page.';return}
 const words=v=>(v.toLowerCase().match(/[a-z0-9]+/g)||[]).map(w=>data.aliases[w]||w),skip=new Set([...data.ignore,'gets','getting','playing','guy','man','woman','very','then','while','into','onto','up','down','out','off'].filter(w=>!['up','down'].includes(w)));
 const stems=w=>[w,w.replace(/(ing|ed|es|s)$/,''),w.replace(/([a-z])\1(ing|ed)$/,'$1')].filter((x,i,a)=>x.length>2&&a.indexOf(x)===i);
 // The joint that the trail follows: a foot for a kick, a hand for the rest.
 const tips={};for(const g of data.groups)for(const t of g[4])tips[t[0]]=g[7];
 const moves=data.groups.map(([name,kind,credit,tags,takes,page],i)=>({i,name,kind,credit,takes,page,title:words(name),tags:[...words(tags),kind,...words(data.credits[credit][0]+' '+data.credits[credit][1])]}));
  // The chosen first screen, then a mix of all sources.
 const lanes=data.credits.map((_,c)=>{const l=moves.filter(m=>m.credit===c),step=Math.max(1,Math.floor(l.length/40));return l.map((m,k)=>[k%step,k,m]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map(x=>x[2])});
 const first=data.featured.map(p=>moves.find(m=>m.page===p)).filter(Boolean),chosen=new Set(first),order=[...first];
 for(let k=0,n=Math.max(...lanes.map(l=>l.length));k<n;k++)for(const l of lanes)if(l[k]&&!chosen.has(l[k]))order.push(l[k]);
 const fits=(list,w)=>list.includes(w)||stems(w).some(x=>list.some(t=>t.startsWith(x)));
 const groups={All:null,Walk:['walk'],Run:['run'],Jump:['jump'],Combat:['strike','defend','stance'],'Two people':'pair',Dance:['dance'],Acrobatics:['acrobatics','climb'],Idle:['idle','sit'],Throw:['throw'],Sport:['sport'],Carry:['carry'],Everyday:['everyday','gesture'],Reactions:['reaction','hurt'],Characters:['character','sneak']};
 let found=[],shown=0,group='All',onlySaved=false;
 const saved=new Set();try{for(const x of JSON.parse(localStorage.getItem('motion-saved')||'[]'))saved.add(x)}catch{}
 for(const k in groups){const b=document.createElement('button');b.textContent=k;b.onclick=()=>{group=k;search()};el('chips').append(b)}
 function marks(){
   for(const b of document.querySelectorAll('[data-save]')){const on=saved.has(b.dataset.save);b.setAttribute('aria-pressed',on);b.setAttribute('aria-label',(on?'Remove from saved: ':'Save ')+b.dataset.name)}
   for(const b of document.querySelectorAll('.saved')){b.querySelector('span').textContent='Saved'+(saved.size?` (${saved.size})`:'');b.setAttribute('aria-pressed',onlySaved)}
 }
 function keep(m){saved.has(m.page)?saved.delete(m.page):saved.add(m.page);try{localStorage.setItem('motion-saved',JSON.stringify([...saved]))}catch{}onlySaved?search():marks()}
 function search(){
   const query=words(el('find').value).filter(w=>!skip.has(w)),people=+el('people').value,source=el('sources').value,kinds=groups[group],n0=[people,source].filter(Boolean).length;
   for(const b of el('chips').children)b.setAttribute('aria-pressed',b.textContent===group);
   el('filters').querySelector('span').textContent='Filters'+(n0?` (${n0})`:'');
   let list=[];const near=[];
   for(const m of order){
     if(onlySaved&&!saved.has(m.page)||source!==''&&m.credit!==+source||people&&!m.takes.some(t=>t[5]===people)||kinds&&(kinds==='pair'?m.takes[0][5]!==2:!kinds.includes(m.kind)))continue;
     let score=0,hits=0;
     for(const w of query){if(fits(m.title,w)){score+=3;hits++}else if(fits(m.tags,w)){score+=1;hits++}}
     const row=[score-(query.length?m.title.length*.05:0),m,hits];
     if(hits===query.length)list.push(row);else if(hits&&hits>=query.length/2)near.push(row);
   }
   const loose=!list.length&&near.length>0;
   if(loose){const best=Math.max(...near.map(x=>x[2]));list=near.filter(x=>x[2]===best)}
   if(query.length)list.sort((a,b)=>b[0]-a[0]);
   found=list.map(x=>x[1]);const by=el('sort').selectedIndex,loops=query.some(w=>['loop','looping','seamless','cycle'].includes(w));
   // The card shows, sorts by and opens the take that was asked for, not always the first one.
   const at=(m,good)=>Math.max(0,m.takes.findIndex(good)),longest=m=>Math.max(...m.takes.map(t=>t[1])),shortest=m=>Math.min(...m.takes.map(t=>t[1]));
   for(const m of moves)m.lead=0;
   for(const m of found)m.lead=by===1?at(m,t=>t[1]===shortest(m)):by===2?at(m,t=>t[1]===longest(m)):loops?at(m,t=>t[9]):0;
   const long=m=>m.takes[m.lead][1];
   if(by)found.sort((a,b)=>by===3?a.name.localeCompare(b.name):(by===1?1:-1)*(long(a)-long(b)));
   shown=0;grid.replaceChildren();more();
   const n=found.reduce((a,m)=>a+m.takes.length,0);
   el('heading').textContent=onlySaved?'Saved moves':el('find').value?'Search results':'Explore moves';
   el('total').value=loose?`Nothing fits every word. ${n.toLocaleString('en-US')} close ones`:onlySaved&&found.length!==n?`${found.length.toLocaleString('en-US')} saved, ${n.toLocaleString('en-US')} takes`:`${n.toLocaleString('en-US')} ${n===1?'move':'moves'}`;
   el('none').hidden=n>0;el('why').textContent=onlySaved&&!saved.size?'Tap the bookmark on a move to keep it here.':'No move fits those words.';
   marks();
 }
 const file=t=>t[0].split('/').pop().replace(/_a$/,'');
 function clip(canvas,t,key){canvas.dataset.key=key;canvas.dataset.bin='poses/'+file(t)+'.bin?v='+data.v;canvas.dataset.meta=[t[2],t[3],t[5],tips[t[0]]].join()}
 const colour=t=>[...file(t)].reduce((a,c)=>a+c.charCodeAt(0),0)%3===0?1:0;
 function more(){
   for(const m of found.slice(shown,shown+36)){
     const a=document.createElement('article'),t=m.takes[m.lead||0],b=document.createElement('button');
     a.className='card';a.innerHTML=`<a class="main"><span class="thumb"><img loading="lazy" width="572" height="400" alt="">${t[5]===2?`<span class="pair">${icon('users')} 2</span>`:''}<span class="tag"></span></span><strong></strong><span class="cardmeta"><span></span><i></i><span></span><span></span></span></a>`;
     const link=a.firstChild,thumb=link.firstChild,meta=a.querySelector('.cardmeta').children;
     link.href=m.page+'.html';thumb.querySelector('img').src='pictures/'+file(t)+'.webp?v='+data.v;a.querySelector('.tag').textContent=m.takes.length>1?m.takes.length+' takes':t[1].toFixed(1)+' s';
     a.querySelector('strong').textContent=m.name;meta[0].textContent=m.kind[0].toUpperCase()+m.kind.slice(1);meta[2].textContent=data.credits[m.credit][0];meta[3].textContent=t[6]+' fps';
     b.className='round save';b.dataset.save=m.page;b.dataset.name=m.name;b.innerHTML=icon('bookmark');b.onclick=()=>keep(m);
     link.onclick=e=>{if(e.metaKey||e.ctrlKey||e.shiftKey||e.button)return;e.preventDefault();open(m,m.lead||0)};
     // The picture starts to move under the mouse.
     thumb.onpointerenter=e=>{if(e.pointerType!=='mouse'||matchMedia('(prefers-reduced-motion: reduce)').matches||thumb.querySelector('canvas'))return;const c=document.createElement('canvas');c.setAttribute('aria-hidden','true');c.dataset.paint=colour(t);c.dataset.managed='';clip(c,t,'hover-'+m.page+'-small');thumb.append(c);mount(c).play=true};
     thumb.onpointerleave=()=>{const c=thumb.querySelector('canvas');if(c){unmount(c);c.remove()}};
     a.append(b);grid.append(a);
   }
   shown=Math.min(found.length,shown+36);el('more').hidden=shown>=found.length;marks();
 }
 const box=el('move'),stage=box.querySelector('canvas');
 let now;
 function take(k){
   const t=now.takes[k],[source,license,credit,method]=data.credits[now.credit],s=all.get('big'),two=t[5]===2;
   stage.dataset.paint=two?0:colour(now.takes[0]);clip(stage,t,'big');s.data=null;s.meta=null;s.who=0;s.loading=true;loadBin(s);
   const who=box.querySelector('[data-tool=people]');who.hidden=!two;who.textContent='Both';who.setAttribute('aria-label','Show both people');
   el('move-type').textContent=now.kind+' / '+(two?'two people':'solo');
   const rows=[['Length',t[1].toFixed(2)+' s'],['Frame rate',t[6]+' fps'],['Repeats smoothly',t[9]?'Yes':'No'],['Travels',t[8]>=.3?t[8].toFixed(1)+' m':t[10]<.3?'Stays in place':'Returns to the start']];
   if(t[7]!==null)rows.push([two?'Closest at':'Key moment',t[7].toFixed(2)+' s']);
   rows.push(['Source',source],['License',license]);
   el('move-facts').replaceChildren(...rows.map(([k,v])=>{const d=document.createElement('div'),a=document.createElement('dt'),b=document.createElement('dd');a.textContent=k;b.textContent=v;d.append(a,b);return d}));
   el('move-note').textContent=method[0].toUpperCase()+method.slice(1)+'. '+(two?'Both bodies included.':'Body included.')+(t[1]>6.5?` The preview shows 6 seconds from ${t[4].toFixed(1)} s.`:'');
   const end=data.base.startsWith('http')?'?download=true':'',pair=t[0].replace(/_a$/,''),one=two?pair:t[0],list=[[two?'GLB with both bodies':'GLB with body','glb-body/'+one+'.glb'],[two?'FBX with both bodies':'FBX with body','fbx-body/'+one+'.fbx']];
   for(const f of ['fbx','bvh','glb','vrma'])(two?['_a','_b']:['']).forEach((x,i)=>list.push([f.toUpperCase()+(two?' '+'AB'[i]:''),f+'/'+(two?pair+x:t[0])+'.'+f]));
   el('get').href=data.base+list[0][1]+end;el('get').querySelector('span').textContent='Download '+list[0][0];
   el('gets').replaceChildren(...list.map(([text,href])=>{const a=document.createElement('a');a.href=data.base+href+end;a.download='';a.textContent=text;return a}));
   el('move-credit').textContent=credit;el('move-page').href=now.page+'.html#'+t[0].split('/').pop();
   history.replaceState(null,'','#'+t[0].split('/').pop());
 }
 function open(m,k=0){
   now=m;el('move-name').textContent=m.name;const star=el('star');star.dataset.save=m.page;star.dataset.name=m.name;star.onclick=()=>keep(m);
   const pick=el('takes');pick.replaceChildren(...m.takes.map((t,k)=>new Option(`${k+1} · ${t[1].toFixed(1)} s`,k)));
   el('takes-label').hidden=m.takes.length<2;pick.value=k;box.showModal();box.scrollTop=0;take(k);marks();
 }
 el('takes').onchange=e=>take(+e.target.value);
 box.onclose=()=>{const s=all.get('big');s.meta=null;history.replaceState(null,'',location.pathname+location.search)};
 box.onclick=e=>{if(e.target===box)box.close()};
 const copied=(b,text)=>async()=>{const s=b.querySelector('span')||b,was=s.textContent;try{await navigator.clipboard.writeText(text());s.textContent='Copied'}catch{s.textContent='Select it above'}setTimeout(()=>s.textContent=was,1800)};
 el('copy-credit').onclick=copied(el('copy-credit'),()=>el('move-credit').textContent);el('copy-link').onclick=copied(el('copy-link'),()=>location.href);
 const panel=on=>{el('panel').hidden=!on;el('filters').setAttribute('aria-expanded',on)},reset=()=>{group='All';for(const id of ['find','people','sources'])el(id).value='';el('sort').selectedIndex=0;search()};
 el('filters').onclick=()=>panel(el('panel').hidden);el('done').onclick=()=>{panel(false);el('filters').focus()};el('clear').onclick=reset;el('reset').onclick=()=>{onlySaved=false;reset()};
 document.addEventListener('click',e=>{if(!e.target.closest('.filters'))panel(false)});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!el('panel').hidden){panel(false);el('filters').focus()}if(e.key==='/'&&!box.open&&!/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)){e.preventDefault();el('find').focus()}});
 for(const id of ['find','sort','people','sources'])el(id).oninput=search;
 for(const b of document.querySelectorAll('[data-try]'))b.onclick=()=>{el('find').value=b.dataset.try;search()};
 for(const b of document.querySelectorAll('.saved')){b.setAttribute('role','button');b.onkeydown=e=>{if(e.key===' '){e.preventDefault();b.click()}}}
 for(const b of document.querySelectorAll('.saved'))b.onclick=e=>{e.preventDefault();onlySaved=!onlySaved;reset();el('library').scrollIntoView()};
 el('more').onclick=()=>{const n=grid.children.length;more();grid.children[n]?.querySelector('a').focus({preventScroll:true})};
 const asked=new URLSearchParams(location.search);if(asked.get('q'))el('find').value=asked.get('q');if(asked.has('saved'))onlySaved=true;
 search();
 const id=location.hash.slice(1),is=t=>[t[0],t[0].replace(/_a$/,'_b')].some(x=>x.split('/').pop()===id),m=id&&moves.find(m=>m.takes.some(is));
 if(m)open(m,m.takes.findIndex(is));
})();
// The opening picture: five moments of one sprint, which the visitor can run.
async function study(){
 const strip=document.getElementById('strip'),scrub=document.getElementById('scrub'),button=document.getElementById('hero-play'),shown=document.getElementById('frame');
 let data;try{const r=await fetch('hero.bin');if(!r.ok)throw 0;data=new Int16Array(await r.arrayBuffer());while(!rig)await new Promise(f=>setTimeout(f,40))}catch{return}
 const n=data.length/stride1,temp=document.createElement('canvas'),sheets=new Map(),svg=k=>'<svg aria-hidden="true" viewBox="0 0 24 24">'+ICONS[k]+'</svg>';let at=6,on=false,last=0;
 temp.style='position:fixed;pointer-events:none;visibility:hidden;top:0';temp.setAttribute('aria-hidden','true');document.body.append(temp);scrub.max=n-1;
 function paint(){
  const w=strip.clientWidth,h=strip.clientHeight,d=Math.min(devicePixelRatio,2),g=strip.getContext('2d');if(!w||!h)return;
  if(strip.width!==Math.round(d*w)||strip.height!==Math.round(d*h)){strip.width=Math.round(d*w);strip.height=Math.round(d*h);sheets.clear()}
  g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h);const line=(x,y,u,v)=>{g.beginPath();g.moveTo(x,y);g.lineTo(u,v);g.stroke()};g.lineWidth=.8;g.strokeStyle='#68604b17';
  for(let i=-12;i<=12;i++)line(w*.5+i*w*.075,h*.65,w*.5+i*w*.12,h);for(const p of [.65,.702,.76,.83,.912])line(0,h*p,w,h*p);
  const size=Math.round(Math.min(w*.41,h*1.08)),step=w*.151,y=h*.892;temp.style.width=size+'px';temp.style.height=h+'px';
  for(let k=0;k<5;k++){
   const f=(Math.round(at)+n-3*(4-k))%n,orange=k===4?1:0,key=f+'-'+orange,x=w*.181+k*step;
   if(!sheets.has(key)){draw({canvas:temp,small:true,angle:-.14,data,t:f/(n-1),meta:{n,people:1,rate:30,tip:8},paint:orange,zoom:1.11,ground:.897,bare:true,who:0});const o=document.createElement('canvas');o.width=temp.width;o.height=temp.height;o.getContext('2d').drawImage(temp,0,0);sheets.set(key,o)}
   g.globalAlpha=[.17,.34,.56,.86,1][k];g.save();g.translate(x,y);g.scale(1,.095);const r=g.createRadialGradient(0,0,0,0,0,w*.155);r.addColorStop(0,'#31241543');r.addColorStop(1,'#31241500');g.fillStyle=r;g.fillRect(-w*.16,-w*.16,w*.32,w*.32);g.restore();g.drawImage(sheets.get(key),x-size/2,0,size,h);
  }
  g.globalAlpha=1;meter(scrub,at);shown.textContent=String(Math.round(at)%n+1).padStart(2,'0')+' / '+n;
 }
 const run=t=>{if(!on)return;at=(at+Math.min(.08,(t-last)/1000)*15)%(n-1);last=t;paint();requestAnimationFrame(run)};
 button.onclick=()=>{on=!on;button.innerHTML=svg(on?'pause':'play');button.setAttribute('aria-label',on?'Pause sprint':'Play sprint');last=performance.now();if(on)requestAnimationFrame(run)};
 scrub.oninput=()=>{on=false;button.innerHTML=svg('play');button.setAttribute('aria-label','Play sprint');at=+scrub.value;paint()};
 document.querySelector('.herofoot').hidden=false;paint();strip.parentElement.classList.add('live');new ResizeObserver(paint).observe(strip);
}
