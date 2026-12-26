/* A map of ideas. No libraries, no requests. Drag to turn it, point at an idea to read it. */
(()=>{
const box=document.querySelector(".latent"),cv=box&&box.querySelector("canvas"),D=window.IDEAS;if(!cv||!D)return;
const g=cv.getContext("2d"),say=box.querySelector(".say"),btn=box.querySelector(".pause"),W0={t:{stray:"Stray",of:"of",right:"of 1,000 right",home:"came home, 1,000 of 1,000 right",pause:"Pause",play:"Play",...JSON.parse(box.dataset.words||"{}")}},w=W0.t;
const C={ink:"243,238,226",gold:"232,190,20",teal:"127,200,190",red:"255,68,56"},KIND=[C.ink,C.red,C.gold],calm=matchMedia("(prefers-reduced-motion:reduce)").matches;
let W=0,H=0,cx=0,cy=0,S=0,yaw=.55,pitch=-.32,vy=calm?0:.00011,drag=null,mouse=null,run=!calm,seen=true,last=0,clock=0,tall=false;
const P=D.points,Q=P.map(()=>[0,0,0,1]),sprite={};
for(const k in C){const s=sprite[k]=document.createElement("canvas");s.width=s.height=64;const c=s.getContext("2d"),r=c.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,`rgba(${C[k]},1)`);r.addColorStop(.25,`rgba(${C[k]},.35)`);r.addColorStop(1,`rgba(${C[k]},0)`);c.fillStyle=r;c.fillRect(0,0,64,64)}
function size(){const d=Math.min(2,devicePixelRatio||1),b=cv.getBoundingClientRect();W=b.width;H=b.height;cv.width=W*d;cv.height=H*d;g.setTransform(d,0,0,d,0,0);tall=W<700;cx=tall?W*.5:W*.69;cy=tall?H*.645:H*.475;S=tall?Math.min(W*.42,H*.25):Math.min(H*.455,W*.25)}
function turn(x,y,z,o){const a=Math.cos(yaw),b=Math.sin(yaw),c=Math.cos(pitch),d=Math.sin(pitch),X=x*a+z*b,Z=z*a-x*b,Y=y*c-Z*d,E=y*d+Z*c,f=3.4/(3.4+E);o[0]=cx+X*S*f;o[1]=cy-Y*S*f;o[2]=E;o[3]=f;return o}
/* height lines around the ideas, as on a hiking map */
const GX=104,GY=74,grid=new Float32Array(GX*GY);
function lines(){const x0=cx-S*1.75,x1=cx+S*1.75,y0=cy-S*1.45,y1=cy+S*1.45,dx=(x1-x0)/(GX-1),dy=(y1-y0)/(GY-1),r=S*.105,k=1/(2*r*r),R=r*2.6;grid.fill(0);
 for(const q of Q){const a=Math.max(0,Math.ceil((q[0]-R-x0)/dx)),b=Math.min(GX-1,Math.floor((q[0]+R-x0)/dx)),c=Math.max(0,Math.ceil((q[1]-R-y0)/dy)),d=Math.min(GY-1,Math.floor((q[1]+R-y0)/dy));for(let j=c;j<=d;j++){const v=y0+j*dy-q[1],e=Math.exp(-v*v*k);for(let i=a;i<=b;i++){const u=x0+i*dx-q[0];grid[j*GX+i]+=e*Math.exp(-u*u*k)}}}
 [.42,1.05,1.9,2.9,4,5.3].forEach((L,n)=>{g.beginPath();for(let j=0;j<GY-1;j++)for(let i=0;i<GX-1;i++){const a=grid[j*GX+i],b=grid[j*GX+i+1],c=grid[(j+1)*GX+i+1],d=grid[(j+1)*GX+i],m=(a>L)|(b>L)<<1|(c>L)<<2|(d>L)<<3;if(!m||m===15)continue;const X=x0+i*dx,Y=y0+j*dy,t=[X+dx*(L-a)/(b-a),Y],r=[X+dx,Y+dy*(L-b)/(c-b)],u=[X+dx*(L-d)/(c-d),Y+dy],l=[X,Y+dy*(L-a)/(d-a)],s=(p,q)=>{g.moveTo(p[0],p[1]);g.lineTo(q[0],q[1])};
   if(m===1||m===14)s(l,t);else if(m===2||m===13)s(t,r);else if(m===4||m===11)s(r,u);else if(m===8||m===7)s(u,l);else if(m===3||m===12)s(l,r);else if(m===6||m===9)s(t,u);else{s(l,t);s(r,u)}}
  g.strokeStyle=`rgba(${C.teal},${.16+n*.075})`;g.lineWidth=1;g.stroke()})}
/* one real journey after another: from the first idea to the one that came home */
const GO=1500,STAY=2100;let trip=0;
function leg(){const v=D.paths[trip],n=v.length,all=STAY+(n-1)*(GO+STAY)+1700;if(clock>all){clock=0;trip=(trip+1)%D.paths.length;return leg()}let t=clock-STAY,i=0;while(i<n-1&&t>=GO+STAY){t-=GO+STAY;i++}if(i>=n-1)return{v,i:n-1,u:0};const u=Math.max(0,Math.min(1,t/GO));return u>=1?{v,i:i+1,u:0}:{v,i,u:u*u*(3-2*u)}}
const A=[0,0,0,0],B=[0,0,0,0];
function between(a,b,u,o){const p=P[a],q=P[b],l=.22*Math.sin(Math.PI*u);const x=p[0]+(q[0]-p[0])*u,y=p[1]+(q[1]-p[1])*u,z=p[2]+(q[2]-p[2])*u,n=1+l;return turn(x*n,y*n,z*n,o)}
let told="";function tell(t){if(t!==told){told=t;say.textContent=t}}
function draw(){g.clearRect(0,0,W,H);P.forEach((p,i)=>turn(p[0],p[1],p[2],Q[i]));
 g.globalCompositeOperation="lighter";Q.forEach((q,i)=>{const k=P[i][3],r=S*(k===2?.17:.13)*q[3];g.globalAlpha=(k===2?.17:.075)*Math.min(1.3,q[3]);g.drawImage(sprite[k===2?"gold":k===1?"red":"teal"],q[0]-r,q[1]-r,2*r,2*r)});g.globalAlpha=1;g.globalCompositeOperation="source-over";lines();
 g.lineWidth=.7;for(let n=0;n<D.near.length;n+=2){const a=Q[D.near[n]],b=Q[D.near[n+1]],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(d>S*.75)continue;g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.strokeStyle=`rgba(${C.ink},${Math.max(.03,.17-(a[2]+b[2])*.05)*(1-d/(S*.8))})`;g.stroke()}
 const order=Q.map((q,i)=>i).sort((a,b)=>Q[b][2]-Q[a][2]);
 for(const i of order){const q=Q[i],k=P[i][3],r=(k===2?3.1:2)*q[3]*(tall?.86:1);g.beginPath();g.arc(q[0],q[1],r,0,7);g.fillStyle=`rgba(${KIND[k]},${Math.max(.22,Math.min(1,(k===2?1.05:.62)-q[2]*.34))})`;g.fill()}
 g.font=`${tall?10:11.5}px "JetBrains Mono",Consolas,monospace`;g.textAlign="center";g.lineJoin="round";const names=w.regions||{};for(const[n,x,y,z]of D.labels){turn(x,y,z,A);const s=(names[n]||n).toUpperCase(),Y=A[1]-S*.15*A[3],a=Math.max(.3,Math.min(1,.78-A[2]*.45));g.strokeStyle=`rgba(0,0,0,${a*.85})`;g.lineWidth=5;g.strokeText(s,A[0],Y);g.fillStyle=`rgba(${C.ink},${a})`;g.fillText(s,A[0],Y)}
 const{v,i,u}=leg(),end=calm?v.length-1:i;g.lineCap="round";
 for(let s=0;s<(calm?v.length-1:Math.min(v.length-1,i+(u>0?1:0)));s++){const to=!calm&&s===i?u:1,N=26;g.beginPath();for(let j=0;j<=N;j++){between(v[s],v[s+1],to*j/N,A);j?g.lineTo(A[0],A[1]):g.moveTo(A[0],A[1])}g.strokeStyle=`rgba(${C.gold},.95)`;g.lineWidth=2;g.stroke()}
 v.slice(0,end+1).forEach((id,n)=>{const q=Q[id],ok=P[id][3]===2;g.beginPath();g.arc(q[0],q[1],ok?7:5,0,7);g.fillStyle="#000";g.fill();g.strokeStyle=`rgba(${ok?C.gold:C.ink},1)`;g.lineWidth=ok?2.4:1.6;g.stroke();g.beginPath();g.arc(q[0],q[1],ok?3:2,0,7);g.fillStyle=`rgba(${ok?C.gold:C.ink},1)`;g.fill()});
 const at=P[v[end]];if(!calm&&u>0){between(v[i],v[i+1],u,A);const r=S*.12;g.globalCompositeOperation="lighter";g.drawImage(sprite.gold,A[0]-r,A[1]-r,2*r,2*r);g.globalCompositeOperation="source-over"}else if(!calm&&at[3]===2){const q=Q[v[end]],k=(clock%1300)/1300;g.beginPath();g.arc(q[0],q[1],7+k*30,0,7);g.strokeStyle=`rgba(${C.gold},${.7*(1-k)})`;g.lineWidth=1.5;g.stroke()}
 let pick=-1;if(mouse&&!drag){let d=196;Q.forEach((q,n)=>{const e=(q[0]-mouse[0])**2+(q[1]-mouse[1])**2;if(e<d){d=e;pick=n}})}
 if(pick>=0){const q=Q[pick];g.beginPath();g.arc(q[0],q[1],9,0,7);g.strokeStyle=`rgba(${C.ink},1)`;g.lineWidth=1.5;g.stroke();tell(`“${P[pick][5]}” ${P[pick][3]===2?w.home:P[pick][4]+" "+w.right}`)}
 else if(calm||u===0||u>.5){const n=u>.5&&!calm?i+1:end,p=P[v[n]];tell(`${w.stray} ${n+1} ${w.of} ${v.length}: “${p[5]}” ${p[3]===2?w.home:p[4]+" "+w.right}`)}}
function tick(t){requestAnimationFrame(tick);if(!seen||document.hidden){last=t;return}const d=Math.min(60,t-last);if(d<30)return;last=t;if(run){clock+=d;if(!drag)yaw+=vy*d}else if(!drag&&!mouse&&!dirty)return;dirty=false;draw()}let dirty=true;
const at=e=>{const b=cv.getBoundingClientRect();return[e.clientX-b.left,e.clientY-b.top]};
cv.addEventListener("pointerdown",e=>{drag=[e.clientX,e.clientY];cv.setPointerCapture(e.pointerId)});cv.addEventListener("pointermove",e=>{mouse=at(e);dirty=true;if(drag){yaw+=(e.clientX-drag[0])*.006;if(e.pointerType==="mouse")pitch=Math.max(-1.2,Math.min(1.2,pitch+(e.clientY-drag[1])*.004));drag=[e.clientX,e.clientY]}});
for(const n of["pointerup","pointercancel"])cv.addEventListener(n,e=>{drag=null;if(e.pointerType!=="mouse")setTimeout(()=>{mouse=null;dirty=true},2600)});cv.addEventListener("pointerleave",()=>{if(!drag)mouse=null;dirty=true});
cv.addEventListener("keydown",e=>{const k={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]}[e.key];if(k){yaw+=k[0];pitch=Math.max(-1.2,Math.min(1.2,pitch+k[1]));dirty=true;e.preventDefault()}});
const show=()=>{btn.textContent=run?w.pause:w.play;btn.setAttribute("aria-pressed",String(!run))};btn.hidden=calm;btn.onclick=()=>{run=!run;show();dirty=true};show();
new ResizeObserver(()=>{size();dirty=true}).observe(cv);new IntersectionObserver(e=>{seen=e[0].isIntersecting;dirty=true}).observe(cv);box.classList.add("on");size();draw();if(document.fonts)document.fonts.ready.then(()=>{dirty=true});requestAnimationFrame(tick);
})();
