'use strict';
const all=new Map(), reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const colors=[['#62676a','#302f30','#16181a'],['#ff9862','#e26433','#a93516']];
const bones=[[0,1,.112],[1,2,.125],[2,3,.13],[6,14,.064],[9,17,.095],[3,4,.05],
 [4,21,.076],[6,7,.061],[7,8,.047],[8,22,.048],[9,10,.082],[10,11,.059],[11,12,.04],[26,23,.038],
 [14,15,.061],[15,16,.047],[16,24,.048],[17,18,.082],[18,19,.059],[19,20,.04],[27,25,.038]];
function loadPose(key,obj){
 const s=all.get(key),raw=atob(obj.data),v=new DataView(Uint8Array.from(raw,c=>c.charCodeAt(0)).buffer);
 const stride=84*(obj.people+Number(obj.pad));
 s.frames=Array.from({length:obj.n},(_,f)=>Array.from({length:stride/3},(_,j)=>[0,1,2].map(i=>v.getInt16(2*(f*stride+3*j+i),true)/1000)));
 s.meta=obj;s.t=s.small?obj.hit/(obj.n-1):0;
 if(s.range)s.range.max=obj.n-1;
 draw(s);
}
function draw(s){
 if(!s.frames)return;
 const c=s.canvas,g=c.getContext('2d'),dpr=Math.min(devicePixelRatio,2);
 const w=c.clientWidth,h=c.clientHeight;
 if(!w||!h)return;
 if(c.width!==Math.round(w*dpr)||c.height!==Math.round(h*dpr)){c.width=Math.round(w*dpr);c.height=Math.round(h*dpr)}
 g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,w,h);
 const m=s.meta,frame=s.t*(m.n-1),idx=Math.floor(frame),next=Math.min(idx+1,m.n-1);
 const pts=s.frames[idx].map((p,i)=>p.map((a,j)=>a+(s.frames[next][i][j]-a)*(frame-idx)));
 if(s.range){s.range.value=Math.round(frame);s.output.value=(frame/m.rate).toFixed(2)+' s'}
 const center=pts[0].map((v,i)=>m.people===2?(v+pts[28][i])*.5:v);
 const scale=Math.min(h*(s.small?.405:.397),w/(m.people===2?3.32:2.62)),sn=Math.sin(s.angle),cs=Math.cos(s.angle);
 function project(p){
   const x=p[0]-center[0],z=p[2]-center[2],depth=x*cs-z*sn;
   return [w/2+(x*sn+z*cs)*scale,h*(s.small?.848:.825)-(p[1]-.91)*scale+depth*.15*scale-.91*scale,depth];
 }
 function line(a,b,color,size){
   g.strokeStyle=color;g.lineWidth=size;g.beginPath();g.moveTo(...a);g.lineTo(...b);g.stroke();
 }
 g.lineCap='round';
 if(s.grid&&!s.small){
   g.save();g.beginPath();g.rect(0,h*.51,w,h*.49);g.clip();
   for(let i=-30;i<=30;i++){
     const p=(x,z)=>project([center[0]+x,0,center[2]+z]);
     line(p(i/2,-18),p(i/2,18),'#62594224',.85);
     line(p(-18,i/2),p(18,i/2),'#62594224',.85);
   }
   g.restore();
 }
 const list=[];
 for(let j=0;j<m.people;j++){
   if(s.who&&j!==s.who-1)continue;
   const base=28*j, pos=i=>project(pts[base+i]);
   for(let i of [11,19]){
     let [x,y]=project([pts[base+i][0],0,pts[base+i][2]]);
     g.save();g.translate(x,y);g.scale(1,.17);
     let grad=g.createRadialGradient(0,0,0,0,0,scale*.43);
     grad.addColorStop(0,'rgba(53,39,16,'+Math.max(0,.3-.26*pts[base+i][1])+')');grad.addColorStop(1,'#48341300');
     g.fillStyle=grad;g.fillRect(-scale,-scale,2*scale,2*scale);g.restore();
   }
   for(let [a,b,r] of bones){
     let A=pos(a),B=pos(b);
     // The chest ends below the collar and the head starts above the joint, so that the neck shows.
     if(a===2)B=B.map((x,i)=>A[i]+(x-A[i])*.08);
     if(a===4){const at=t=>B.map((x,i)=>A[i]+(x-A[i])*t);[A,B]=[at(.27),at(.58)]}
     list.push([A,B,r,j]);
   }
 }
 if(m.pad){
    const [x,y]=project(pts[28]);g.fillStyle='#dc5929';g.beginPath();
    g.roundRect(x-.06*scale,y-.23*scale,.12*scale,.46*scale,6);g.fill();
 }
 if(s.trail&&s.who!==2){
    const at=f=>project(s.frames[f][m.tip]);
    for(let i=Math.max(1,idx-Math.round(m.rate*.42));i<=idx;i++)
      line(at(i-1),at(i),'rgba(226,80,24,'+Math.max(.05,1-(idx-i)/(m.rate*.42))+')',3);
 }
 list.sort(([a,b],[u,v])=>a[2]+b[2]-u[2]-v[2]);
 for(const [a,b,r,j] of list){
    const rad=r*scale,dx=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dx,dy)||1;
    let nx=dy/l*rad,ny=-dx/l*rad;
    if(nx+ny<0){nx=-nx;ny=-ny}
    const shade=g.createLinearGradient(a[0]-nx,a[1]-ny,a[0]+nx,a[1]+ny);
    colors[j].forEach((color,i)=>shade.addColorStop([0,.42,1][i],color));
    line(a,b,shade,rad*2);
 }
}
// Full library previews: plain signed millimeters, 12 frames a second.
async function loadBin(s){
 const d=s.canvas.dataset,[n,hit,people]=d.meta.split(',').map(Number),asked=s.asked=(s.asked||0)+1;
 try{
   const r=await fetch(d.bin);if(!r.ok)throw 0;
   const v=new Int16Array(await r.arrayBuffer()),stride=84*people;
   if(asked!==s.asked)return;
   s.frames=Array.from({length:n},(_,f)=>Array.from({length:stride/3},(_,j)=>[0,1,2].map(i=>v[f*stride+3*j+i]/1000)));
   s.meta={n,hit,people,rate:12,tip:8,pad:false,real:true};s.t=s.small?hit/Math.max(1,n-1):0;
   if(s.range)s.range.max=n-1;
   draw(s);s.canvas.removeAttribute('title');
 }catch{if(asked===s.asked&&!s.small){s.frames=null;const g=s.canvas.getContext('2d');g.clearRect(0,0,s.canvas.width,s.canvas.height);s.canvas.title='The preview could not load. The downloads still work.'}}
}
const observer=new IntersectionObserver(entries=>{
 for(const e of entries){
    const key=e.target.dataset.key,s=all.get(key);s.visible=e.isIntersecting;
    if(s.visible&&!s.loading&&e.target.dataset.bin){s.loading=true;loadBin(s)}
    if(s.visible&&!s.loading){
      s.loading=true;const script=document.createElement('script');script.src='previews/'+key+'.js';document.head.append(script);
    }
 }
});
function mount(canvas){
 const key=canvas.dataset.key,small=key.endsWith('-small'),box=canvas.parentElement;
 const s={canvas,small,visible:false,angle:small?.24:.32,play:!reduced,turn:!small&&!reduced,grid:true,who:0,t:0,last:0};
 all.set(key,s);observer.observe(canvas);
 new ResizeObserver(()=>draw(s)).observe(canvas);
 if(small){
    s.play=false;
    let tapped=false;
    function preview(on){
       s.play=on;
       if(!on&&s.meta){s.t=s.meta.hit/(s.meta.n-1);draw(s)}
    }
    box.onpointerenter=e=>{if(e.pointerType==='mouse')preview(true)};
    box.onpointerleave=()=>{if(!box.matches(':focus-visible'))preview(false)};
    box.onfocus=()=>preview(true);
    box.onblur=()=>{tapped=false;preview(false)};
    canvas.onpointerdown=e=>{
       if(e.pointerType==='touch'&&!tapped){
          canvas.onclick=ev=>{ev.preventDefault();canvas.onclick=null;tapped=true;box.focus();preview(true)};
       }
    };
    return s;
 }
 s.range=box.querySelector('input');s.output=box.querySelector('output');
 const play=box.querySelector('[data-tool=play]');
 function playing(v){s.play=v;play.textContent=v?'Ⅱ':'▶';play.setAttribute('aria-label',v?'Pause':'Play')}
 function jump(f){if(!s.meta)return;playing(false);s.t=Math.max(0,Math.min(1,f/(s.meta.n-1)));draw(s)}
 function orbit(v){s.turn=v;box.querySelector('[data-tool=turn]').setAttribute('aria-pressed',v)}
 playing(s.play);orbit(s.turn);
 s.range.oninput=()=>jump(+s.range.value);
 for(const button of box.querySelectorAll('button'))button.onclick=()=>{
    const k=button.dataset.tool;
    if(k==='play')playing(!s.play);
    else if(k==='next'||k==='back')jump(+s.range.value+(k==='next'?1:-1));
    else if(k==='people'){
      if(s.meta?.people!==2)return;
      s.who=(s.who+1)%3;button.textContent=['Both','A only','B only'][s.who];button.setAttribute('aria-label','Show '+['both people','only person A','only person B'][s.who]);
    }else{s[k]=!s[k];button.setAttribute('aria-pressed',s[k])}
    draw(s);
 };
 for(const b of document.querySelectorAll('[data-frame]'))b.onclick=()=>jump(+b.dataset.frame);
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);s.start=e.clientX;orbit(false)};
 canvas.onpointermove=e=>{
    if(canvas.hasPointerCapture(e.pointerId)){s.angle+=(e.clientX-s.start)*.012;s.start=e.clientX;draw(s)}
 };
 canvas.onkeydown=e=>{
    if(e.key===' '){playing(!s.play)}
    else if(['ArrowLeft','ArrowRight'].includes(e.key)){orbit(false);s.angle+=e.key==='ArrowLeft'?-.18:.18;draw(s)}
    else return;
    e.preventDefault();
 };
 return s;
}
for(const canvas of document.querySelectorAll('canvas'))mount(canvas);
function unmount(canvas){observer.unobserve(canvas);all.delete(canvas.dataset.key)}
let last=0;
function tick(now){
 const dt=Math.min(.08,(now-last)/1000);last=now;
 for(const s of all.values()){
    if(!s.visible||!s.meta)continue;
    if(s.play)s.t=(s.t+dt*(s.slow?.5:1)/(s.small&&!s.meta.real?2.9:Math.max(1,s.meta.n-1)/s.meta.rate))%1;
    if(s.turn)s.angle+=dt*.15;
    if((s.play||s.turn)&&now-s.last>(s.small?55:12)){draw(s);s.last=now}
 }
 requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
const copy=document.querySelector('#copy');
if(copy)copy.onclick=async()=>{
 const text=document.querySelector('#credit').textContent;
 try{await navigator.clipboard.writeText(text);copy.textContent='Copied'}
 catch{const a=document.createElement('textarea');a.value=text;document.body.append(a);a.select();copy.textContent=document.execCommand('copy')?'Copied':'Select the credit above';a.remove()}
};
for(const b of document.querySelectorAll('[data-copy]'))b.onclick=async()=>{
 const text=document.getElementById(b.dataset.copy).textContent,was=b.textContent;
 try{await navigator.clipboard.writeText(text);b.textContent='Copied'}catch{b.textContent='Select the text'}
 setTimeout(()=>b.textContent=was,1800);
};
const q=document.querySelector('#query');
if(q){
 const [aliases,ignore]=JSON.parse(document.querySelector('#terms').textContent);
 const words=v=>(v.toLowerCase().match(/[a-z0-9]+/g)||[]).map(w=>aliases[w]||w);
 const kind=document.querySelector('#kind'),lic=document.querySelector('#license');
 const cards=Array.from(document.querySelectorAll('.cards a'));
 function filter(){
    const query=words(q.value).filter(w=>!ignore.includes(w));
    let count=0;
    for(const card of cards){
        const tags=words(card.dataset.terms);
        card.hidden=(kind.value&&kind.value!==card.dataset.kind)||(lic.value&&lic.value!==card.dataset.license)||!query.every(w=>tags.includes(w));
        if(!card.hidden)count++;
    }
    document.querySelector('#empty').hidden=count>0;
    document.querySelector('#count').value=count?count+' move'+(count===1?'':'s'):'Nothing fits.';
 }
 for(const el of [q,kind,lic])el.oninput=filter;
 filter();
}
