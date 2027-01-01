'use strict';
(async()=>{
 const el=id=>document.getElementById(id),grid=el('grid');
 let data;
 try{const r=await fetch('library.json');if(!r.ok)throw 0;data=await r.json()}
 catch{el('total').value='The list could not load. Reload the page.';return}
 const words=v=>(v.toLowerCase().match(/[a-z0-9]+/g)||[]).map(w=>data.aliases[w]||w),skip=new Set([...data.ignore,'gets','getting','playing','guy','man','woman','very','then','while','into','onto','up','down','out','off'].filter(w=>!['up','down'].includes(w)));
 const stems=w=>[w,w.replace(/(ing|ed|es|s)$/,''),w.replace(/([a-z])\1(ing|ed)$/,'$1')].filter((x,i,a)=>x.length>2&&a.indexOf(x)===i);
 const moves=data.groups.map(([name,kind,credit,tags,takes,page],i)=>({i,name,kind,credit,takes,page,title:words(name),tags:[...words(tags),kind,...words(data.credits[credit][0]+' '+data.credits[credit][1])]}));
 // Mix the sources so that the first screen shows the range.
 const lanes=data.credits.map((_,c)=>{const l=moves.filter(m=>m.credit===c),step=Math.max(1,Math.floor(l.length/40));return l.map((m,k)=>[k%step,k,m]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map(x=>x[2])});
 const order=[];
 for(let k=0,n=Math.max(...lanes.map(l=>l.length));k<n;k++)for(const l of lanes)if(l[k])order.push(l[k]);
 const fits=(list,w)=>list.includes(w)||stems(w).some(x=>list.some(t=>t.startsWith(x)));
 let found=[],shown=0;
 function search(){
   const query=words(el('find').value).filter(w=>!skip.has(w)),kind=el('kinds').value,people=+el('people').value,source=el('sources').value;
   let list=[];const near=[];
   for(const m of order){
     if(kind&&m.kind!==kind||source!==''&&m.credit!==+source||people&&!m.takes.some(t=>t[5]===people))continue;
     let score=0,hits=0;
     for(const w of query){if(fits(m.title,w)){score+=3;hits++}else if(fits(m.tags,w)){score+=1;hits++}}
     const row=[score-(query.length?m.title.length*.05:0),m,hits];
     if(hits===query.length)list.push(row);else if(hits&&hits>=query.length/2)near.push(row);
   }
   const loose=!list.length&&near.length>0;
   if(loose){const best=Math.max(...near.map(x=>x[2]));list=near.filter(x=>x[2]===best)}
   if(query.length)list.sort((a,b)=>b[0]-a[0]);
   found=list.map(x=>x[1]);shown=0;
   for(const c of grid.querySelectorAll('canvas'))unmount(c);
   grid.replaceChildren();more();
   const n=found.reduce((a,m)=>a+m.takes.length,0);
   el('total').value=loose?`Nothing fits every word. ${n.toLocaleString('en-US')} close ones`:n?`${n.toLocaleString('en-US')} ${n===1?'move':'moves'}`:'Nothing fits.';
   el('none').hidden=n>0;
 }
 function clip(canvas,t,key){
   canvas.dataset.key=key;canvas.dataset.bin='previews-all/'+t[0].split('/').pop().replace(/_a$/,'')+'.bin';canvas.dataset.meta=[t[2],t[3],t[5]].join();
 }
 function more(){
   for(const m of found.slice(shown,shown+36)){
     const b=document.createElement('button'),c=document.createElement('canvas'),s=document.createElement('small'),h=document.createElement('h3'),t=m.takes[0];
     b.className='card';c.setAttribute('aria-hidden','true');clip(c,t,m.i+'-small');
     s.textContent=[t[5]===2?'Two people':m.kind,m.takes.length>1?m.takes.length+' takes':t[1].toFixed(1)+' s',data.credits[m.credit][0]].join('  /  ');
     h.textContent=m.name;b.append(c,s,h);b.onclick=()=>open(m);grid.append(b);mount(c);
   }
   shown=Math.min(found.length,shown+36);el('more').hidden=shown>=found.length;
 }
 const box=el('move'),stage=box.querySelector('canvas');
 let now;
 function take(k){
   const t=now.takes[k],[source,license,credit,method]=data.credits[now.credit],s=all.get('big');
   clip(stage,t,'big');s.frames=null;s.meta=null;s.who=0;s.loading=true;loadBin(s);
   box.querySelector('[data-tool=people]').hidden=t[5]<2;
   const rows=[['Body','Included'],['People',t[5]],['Length',t[1].toFixed(1)+' s'],['Frames a second',t[6]],['Repeats smoothly',t[9]?'Yes':'No'],['Travels',t[8]>=.3?t[8].toFixed(1)+' m':t[10]<.3?'Stays in place':'Returns to the start']];
   if(t[7]!==null)rows.push([t[5]===2?'Closest at':'Key moment',t[7].toFixed(2)+' s']);
   el('move-facts').replaceChildren(...rows.map(([k,v])=>{const d=document.createElement('div'),a=document.createElement('dt'),b=document.createElement('dd');a.textContent=k;b.textContent=v;d.append(a,b);return d}));
   el('move-note').textContent=method[0].toUpperCase()+method.slice(1)+'.'+(t[1]>6.5?` The preview shows 6 seconds from ${t[4].toFixed(1)} s.`:'');
   const gets=el('gets'),end=data.base.startsWith('http')?'?download=true':'',pair=t[0].replace(/_a$/,'');gets.replaceChildren();
   const add=(text,href)=>{const a=document.createElement('a');a.href=data.base+href+end;a.download='';a.textContent=text+' ↓';if(!gets.children.length)a.className='primary';gets.append(a)};
   add(t[5]===2?'GLB with both bodies':'GLB with body','glb-body/'+(t[5]===2?pair:t[0])+'.glb');
   add(t[5]===2?'FBX with both bodies':'FBX with body','fbx-body/'+(t[5]===2?pair:t[0])+'.fbx');
   for(const f of ['fbx','bvh','glb','vrma'])(t[5]===2?[pair+'_a',pair+'_b']:[t[0]]).forEach((n,i)=>add(f.toUpperCase()+(t[5]===2?' '+'AB'[i]:''),f+'/'+n+'.'+f));
   el('move-credit').textContent=credit;
   el('move-page').href=now.page+'.html#'+t[0].split('/').pop();
   history.replaceState(null,'','#'+t[0].split('/').pop());
 }
 function open(m,k=0){
   now=m;el('move-name').textContent=m.name;
   const pick=el('takes');pick.replaceChildren(...m.takes.map((t,k)=>new Option(`${k+1} · ${t[1].toFixed(1)} s`,k)));
   el('takes-label').hidden=m.takes.length<2;pick.value=k;box.showModal();take(k);
 }
 el('takes').onchange=e=>take(+e.target.value);
 box.onclose=()=>{const s=all.get('big');s.meta=null;history.replaceState(null,'',location.pathname+location.search)};
 box.onclick=e=>{if(e.target===box)box.close()};
 el('copy-link').onclick=async e=>{try{await navigator.clipboard.writeText(location.href);e.target.textContent='Copied'}catch{e.target.textContent='Copy it from the address bar'}setTimeout(()=>e.target.textContent='Copy link to this take',1800)};
 el('copy-credit').onclick=async e=>{try{await navigator.clipboard.writeText(el('move-credit').textContent);e.target.textContent='Copied'}catch{e.target.textContent='Select the credit above'}setTimeout(()=>e.target.textContent='Copy credit',1800)};
 for(const id of ['find','kinds','people','sources'])el(id).oninput=search;
 for(const b of document.querySelectorAll('[data-try]'))b.onclick=()=>{el('find').value=b.dataset.try;search()};
 el('more').onclick=more;
 new IntersectionObserver(e=>{if(e[0].isIntersecting&&shown&&shown<found.length&&shown<144)more()},{rootMargin:'600px'}).observe(el('more'));
 search();
 const id=location.hash.slice(1),is=t=>[t[0],t[0].replace(/_a$/,'_b')].some(x=>x.split('/').pop()===id),m=id&&moves.find(m=>m.takes.some(is));
 if(m)open(m,m.takes.findIndex(is));
})();
