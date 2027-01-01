'use strict';
const all=new Map(), reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const colors=[['#62676a','#302f30','#16181a'],['#ff9862','#e26433','#a93516']];
const bones=[[0,1,.112],[1,2,.125],[2,3,.13],[6,14,.064],[9,17,.095],[3,4,.05],
 [4,21,.076],[6,7,.061],[7,8,.047],[8,22,.048],[9,10,.082],[10,11,.059],[11,12,.04],[26,23,.038],
 [14,15,.061],[15,16,.047],[16,24,.048],[17,18,.082],[18,19,.059],[19,20,.04],[27,25,.038]];
let rig=null;const stride1=87;
const bytes=t=>Uint8Array.from(atob(t),c=>c.charCodeAt(0));
fetch('body.json').then(r=>r.json()).then(r=>{rig=r;for(const s of all.values())draw(s)}).catch(()=>{});
function loadPose(key,obj){
 const s=all.get(key);s.data=new Int16Array(bytes(obj.data).buffer);s.padded=obj.pad?new Int16Array(bytes(obj.pad).buffer):null;
 s.meta=obj;s.t=s.small?obj.hit/Math.max(1,obj.n-1):0;s.route=null;
 if(s.range)s.range.max=obj.n-1;
 draw(s);
}
// One person at a moment between two frames: the turn and place of every joint.
function pose(s,who,frame){
 const m=s.meta,i=Math.min(Math.floor(frame),m.n-1),k=Math.min(i+1,m.n-1),f=frame-i,d=s.data,a=(i*m.people+who)*stride1,b=(k*m.people+who)*stride1,R=[],P=[];
 for(let j=0;j<21;j++){
   const u=a+3+4*j,v=b+3+4*j;let x=d[u]*(1-f),y=d[u+1]*(1-f),z=d[u+2]*(1-f),w=d[u+3]*(1-f);
   const g=(d[u]*d[v]+d[u+1]*d[v+1]+d[u+2]*d[v+2]+d[u+3]*d[v+3]<0?-1:1)*f;x+=d[v]*g;y+=d[v+1]*g;z+=d[v+2]*g;w+=d[v+3]*g;
   const l=Math.hypot(x,y,z,w)||1;x/=l;y/=l;z/=l;w/=l;
   R.push([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]);
   const o=rig.offset[j],q=rig.parent[j];
   if(q<0)P.push([0,1,2].map(c=>(d[a+c]*(1-f)+d[b+c]*f)/1000));
   else{const r=R[q],e=P[q];P.push([0,1,2].map(c=>e[c]+r[3*c]*o[0]+r[3*c+1]*o[1]+r[3*c+2]*o[2]))}
 }
 const pts=P.concat(rig.ends.map(([j,o])=>[0,1,2].map(c=>P[j][c]+R[j][3*c]*o[0]+R[j][3*c+1]*o[1]+R[j][3*c+2]*o[2])));
 return {R,P,pts};
}
// The mannequin, drawn by the graphics chip on one shared sheet and copied to each player.
const skin=[[[.33,.344,.365],[.125,.132,.145]],[[1,.36,.125],[.69,.20,.065]]];
const meter=(input,at)=>{input.value=Math.round(at);input.style.setProperty('--p',100*at/Math.max(1,input.max)+'%')};
const sign=on=>'<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+(on?'M5 4h5v16H5zm9 0h5v16h-5z':'M6 3 21 12 6 21Z')+'"/></svg>';
let gl,sheet,program,glAt={};
function startGl(){
 sheet=document.createElement('canvas');gl=sheet.getContext('webgl',{alpha:true,antialias:true,premultipliedAlpha:true});
 if(!gl||gl.getParameter(gl.MAX_VERTEX_UNIFORM_VECTORS)<72){gl=null;return}
 const make=(type,src)=>{const x=gl.createShader(type);gl.shaderSource(x,src);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x};
 try{
  program=gl.createProgram();
  gl.attachShader(program,make(gl.VERTEX_SHADER,`attribute vec3 p,n;attribute vec4 j,w;uniform vec4 B[63];uniform vec3 C;uniform vec3 V;uniform vec3 S;varying vec3 N;
vec3 move(float i,vec4 v){int k=int(i)*3;return vec3(dot(B[k],v),dot(B[k+1],v),dot(B[k+2],v));}
void main(){vec4 a=vec4(p*3.2767,1.),b=vec4(n,0.);vec3 q=w.x*move(j.x,a)+w.y*move(j.y,a)+w.z*move(j.z,a)+w.w*move(j.w,a),k=w.x*move(j.x,b)+w.y*move(j.y,b)+w.z*move(j.z,b)+w.w*move(j.w,b);q/=w.x+w.y+w.z+w.w;
float x=q.x-C.x,z=q.z-C.z,d=x*V.y-z*V.x;gl_Position=vec4((x*V.x+z*V.y)*V.z/S.x*2.,1.-(S.y*S.z-q.y*V.z+d*.15*V.z)/S.y*2.,-d*.05,1.);N=vec3(k.x*V.x+k.z*V.y,k.y,k.x*V.y-k.z*V.x);}`));
  gl.attachShader(program,make(gl.FRAGMENT_SHADER,`precision mediump float;varying vec3 N;uniform vec3 K;
void main(){vec3 n=normalize(N);float q=.47+.58*max(0.,dot(n,vec3(-.38,.72,.58)))+.10*max(0.,n.y)-.12*(1.-max(0.,n.z))+.15*pow(max(0.,dot(n,vec3(-.25,.45,.86))),24.);gl_FragColor=vec4(min(K*q,vec3(1.)),1.);}`));
  gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error('link');
 }catch(e){gl=null;return}
 gl.useProgram(program);
 const give=(name,data,size,type,norm)=>{const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);const l=gl.getAttribLocation(program,name);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,size,type,norm,0,0)};
 give('p',bytes(rig.place),3,gl.SHORT,true);
 // three signed bytes do not line up in every browser, so a fourth is added
 const n3=new Int8Array(bytes(rig.normal).buffer),n4=new Int8Array(n3.length/3*4);for(let i=0;i<n3.length/3;i++)for(let c=0;c<3;c++)n4[4*i+c]=n3[3*i+c];
 {const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,n4,gl.STATIC_DRAW);const l=gl.getAttribLocation(program,'n');gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,3,gl.BYTE,true,4,0)}
 give('j',bytes(rig.joint),4,gl.UNSIGNED_BYTE,false);give('w',bytes(rig.weight),4,gl.UNSIGNED_BYTE,true);
 const f=new Uint16Array(bytes(rig.face).buffer);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,f,gl.STATIC_DRAW);glAt.count=f.length;
 for(const k of ['B','C','V','S','K'])glAt[k]=gl.getUniformLocation(program,k);
 gl.enable(gl.DEPTH_TEST);sheet.addEventListener('webglcontextlost',()=>{gl=null});
}
function bodies(g,people,center,sn,cs,scale,w,h,low,dpr){
 if(gl===undefined)startGl();
 if(!gl||gl.isContextLost())return false;
 const W=Math.round(w*dpr),H=Math.round(h*dpr);
 if(sheet.width<W||sheet.height<H){sheet.width=Math.max(sheet.width,W);sheet.height=Math.max(sheet.height,H)}
 gl.viewport(0,0,W,H);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 gl.uniform3f(glAt.C,center[0],center[1],center[2]);gl.uniform3f(glAt.V,sn,cs,scale);gl.uniform3f(glAt.S,w,h,low);
 for(const [who,p] of people){
   const B=new Float32Array(252);
   for(let j=0;j<21;j++)for(let c=0;c<3;c++){const r=p.R[j],e=rig.rest[j],o=12*j+4*c;B[o]=r[3*c];B[o+1]=r[3*c+1];B[o+2]=r[3*c+2];B[o+3]=p.P[j][c]-(r[3*c]*e[0]+r[3*c+1]*e[1]+r[3*c+2]*e[2])}
   gl.uniform4fv(glAt.B,B);
   gl.uniform3fv(glAt.K,skin[who][0]);gl.drawElements(gl.TRIANGLES,rig.first,gl.UNSIGNED_SHORT,0);
   gl.uniform3fv(glAt.K,skin[who][1]);gl.drawElements(gl.TRIANGLES,glAt.count-rig.first,gl.UNSIGNED_SHORT,rig.first*2);
 }
 g.drawImage(sheet,0,sheet.height-H,W,H,0,0,w,h);
 return true;
}
function draw(s){
 if(!s.data||!s.meta||!rig)return;   // closed, or still loading
 const c=s.canvas,g=c.getContext('2d'),dpr=Math.min(devicePixelRatio,2);
 const w=c.clientWidth,h=c.clientHeight;
 if(!w||!h)return;
 if(c.width!==Math.round(w*dpr)||c.height!==Math.round(h*dpr)){c.width=Math.round(w*dpr);c.height=Math.round(h*dpr)}
 g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,w,h);
 const m=s.meta,frame=s.t*(m.n-1),idx=Math.floor(frame),two=m.people===2;
 const moved=[pose(s,0,frame)];if(two)moved.push(pose(s,1,frame));
 const pts=moved[0].pts.concat(two?moved[1].pts:[]);
 if(s.range){meter(s.range,frame);s.output.value=(frame/m.rate).toFixed(2)+' s'}
 const center=pts[0].map((v,i)=>m.people===2?(v+pts[28][i])*.5:v);
 // The highest point of the whole move decides the size, so that nobody jumps out of the picture.
 if(s.peakOf!==s.data){s.peakOf=s.data;s.peak=1.9;s.wide=0;const step=Math.max(1,Math.ceil(m.n/40));for(let f=0;f<m.n;f+=step)for(let j=0;j<m.people;j++){const q=pose(s,j,f).pts,o=m.people===2?pose(s,1-j,f).pts[0]:q[0],x=(q[0][0]+o[0])/2,z=(q[0][2]+o[2])/2;for(const p of q){s.peak=Math.max(s.peak,p[1]+.06);s.wide=Math.max(s.wide,Math.hypot(p[0]-x,p[2]-z))}}}
 let low=s.ground??(s.small?.848:.86);const scale=Math.min(h*(s.small?.405:.41),h*(low-.035)/s.peak,w/Math.max(m.people===2?3.32:2.62,2*s.wide+.1))*(s.zoom||1);
 // In a tall picture the figure moves up to the middle.
 if(!s.small&&s.ground===undefined)low=Math.min(low,.53+.95*scale/h);
 const sn=Math.sin(s.angle),cs=Math.cos(s.angle);
 function project(p){
   const x=p[0]-center[0],z=p[2]-center[2],depth=x*cs-z*sn;
   return [w/2+(x*sn+z*cs)*scale,h*low-(p[1]-.91)*scale+depth*.15*scale-.91*scale,depth];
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
   if(!s.bare)for(let i of [11,19]){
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
    const [x,y]=project([0,1,2].map(c=>s.padded[3*idx+c]/1000));g.fillStyle='#dc5929';g.beginPath();
    g.roundRect(x-.06*scale,y-.23*scale,.12*scale,.46*scale,6);g.fill();
 }
 if(s.trail&&s.who!==2){
    s.route??=Array.from({length:m.n},(_,f)=>pose(s,0,f).pts[m.tip]);const at=f=>project(s.route[f]);
    for(let i=Math.max(1,idx-Math.round(m.rate*.42));i<=idx;i++)
      line(at(i-1),at(i),'rgba(226,80,24,'+Math.max(.05,1-(idx-i)/(m.rate*.42))+')',3);
 }
 if(bodies(g,moved.map((p,i)=>[two?i:+(s.paint??s.canvas.dataset.paint??0),p,i]).filter(x=>!s.who||x[2]===s.who-1),center,sn,cs,scale,w,h,low,dpr))return;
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
 const d=s.canvas.dataset,[n,hit,people,tip]=d.meta.split(',').map(Number),asked=s.asked=(s.asked||0)+1;
 try{
   const r=await fetch(d.bin);if(!r.ok)throw 0;
   const v=new Int16Array(await r.arrayBuffer());
   if(asked!==s.asked)return;
   s.data=v;s.padded=null;s.route=null;
   s.meta={n,hit,people,rate:12,tip,pad:false,real:true};s.t=s.small?hit/Math.max(1,n-1):0;
   if(s.range)s.range.max=n-1;
   draw(s);s.canvas.removeAttribute('title');
 }catch{if(asked===s.asked&&!s.small){s.data=null;const g=s.canvas.getContext('2d');g.clearRect(0,0,s.canvas.width,s.canvas.height);s.canvas.title='The preview could not load. The downloads still work.'}}
}
const observer=new IntersectionObserver(entries=>{
 for(const e of entries){
    const key=e.target.dataset.key,s=all.get(key);if(!s||s.canvas!==e.target)continue;s.visible=e.isIntersecting;
    if(s.visible&&!s.loading&&e.target.dataset.bin){s.loading=true;loadBin(s)}
    if(s.visible&&!s.loading){
      s.loading=true;const script=document.createElement('script');script.src='studied/'+key+'.js';document.head.append(script);
    }
 }
});
function mount(canvas){
 const key=canvas.dataset.key,small=key.endsWith('-small'),box=canvas.parentElement;
 const s={canvas,small,visible:false,angle:small?.24:.32,play:!reduced,turn:!small&&!reduced,grid:true,who:0,t:0,last:0};
 all.set(key,s);observer.observe(canvas);
 s.sizes=new ResizeObserver(()=>draw(s));s.sizes.observe(canvas);
 if(small){
    s.play=false;
    // The library puts this canvas in and takes it out itself.
    if('managed' in canvas.dataset)return s;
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
 function playing(v){s.play=v;play.innerHTML=sign(v);play.setAttribute('aria-label',v?'Pause':'Play')}
 function jump(f){if(!s.meta)return;playing(false);s.t=Math.max(0,Math.min(1,f/(s.meta.n-1)));draw(s)}
 function orbit(v){s.turn=v;box.querySelector('[data-tool=turn]')?.setAttribute('aria-pressed',v)}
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
for(const canvas of document.querySelectorAll('canvas[data-key]'))mount(canvas);
function unmount(canvas){observer.unobserve(canvas);const s=all.get(canvas.dataset.key);if(s?.canvas===canvas){s.sizes.disconnect();all.delete(canvas.dataset.key)}}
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
