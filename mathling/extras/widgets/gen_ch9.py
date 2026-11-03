#!/usr/bin/env python3
"""
gen_ch9.py — generate the Chapter 9 interactive widgets (EN + 繁體中文).

    python3 gen_ch9.py            # writes out/<name>.<lang>.html
    python3 gen_ch9.py --insert   # also splices them into ../../book.md and ../../book.zh.md
                                  #   (idempotent: an existing widget with the same id is replaced)

Each widget is one self-contained <div class="sim" id="..."> block. Styling comes
from the shared .sim-* rules in template.html; only widget-specific JS lives here.
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent          # mathling/
OUT = HERE / "out"

# ════════════════════════════════════════════════════════════════
# 1. MANIFOLD — the ant on the crumpled sheet  (§9.1, after the intuition box)
# ════════════════════════════════════════════════════════════════
MANIFOLD = r'''<div class="sim" id="sim-manifold">
  <div class="sim-head"><h4>{{title}}</h4><span class="sim-badge">{{badge}}</span></div>
  <p class="sim-desc">{{desc}}</p>
  <div class="sim-stage wide">
    <div class="sim-fig">
      <canvas id="mfCanvas" class="grab" width="520" height="380"></canvas>
      <div class="sim-cap">{{cap}}</div>
    </div>
    <div class="sim-panel">
      <div class="sim-box"><div class="sim-label">{{lbl_pair}}</div>
        <div class="sim-value" id="mfPair">{{pick}}</div></div>
      <div class="sim-box"><div class="sim-label">{{lbl_air}}</div>
        <div class="sim-value" id="mfAir">—</div>
        <div class="sim-explain">{{exp_air}}</div></div>
      <div class="sim-box"><div class="sim-label">{{lbl_sheet}}</div>
        <div class="sim-value" id="mfSheet">—</div>
        <div class="sim-explain" id="mfVerdict"></div></div>
      <div class="sim-box"><div class="sim-label">{{lbl_dims}}</div>
        <div class="sim-value">{{ambient_dim}} = 3 <small>·</small> {{intrinsic_dim}} = 2</div></div>
      <div class="sim-controls" style="grid-column:span 2">
        <button class="sim-btn" id="mfUnroll">{{btn_unroll}}</button>
        <button class="sim-btn" id="mfOff">{{btn_off}}</button>
        <button class="sim-btn" id="mfReset">{{btn_reset}}</button>
      </div>
      <div class="sim-legend" style="grid-column:span 3"><i style="background:linear-gradient(90deg,#C97A7A,#E8CBA8,#7A9CC6);border-radius:3px;width:40px"></i> {{leg_color}}<br>
        <i style="background:#fff"></i> {{leg_air}} &nbsp; <i style="background:#E8CBA8"></i> {{leg_sheet}} &nbsp; <i style="background:#666"></i> {{leg_off}}</div>
    </div>
  </div>
</div>
<script>
(function(){
  const cv=document.getElementById('mfCanvas'),ctx=cv.getContext('2d'),W=cv.width,H=cv.height;
  const T0=1.25*Math.PI,T1=3.5*Math.PI,NT=44,NH=11,HS=6;      // spiral r=t, sheet half-height HS
  const arc=t=>0.5*(t*Math.sqrt(1+t*t)+Math.asinh(t));           // arc length of the spiral
  const S0=arc(T0),S1=arc(T1),SM=(S0+S1)/2,SC=(S1-S0);
  const pts=[];
  for(let i=0;i<NT;i++)for(let j=0;j<NH;j++){const t=T0+(T1-T0)*i/(NT-1),h=-1+2*j/(NH-1);
    pts.push({t,h,s:arc(t),u:i/(NT-1)});}
  const offPts=[{x:0,y:0.25,z:0},{x:5,y:-0.5,z:-4},{x:-6,y:0.9,z:3},{x:2,y:-1.3,z:8}];
  let a=0,target=0,yaw=-0.6,pitch=0.8,sel=[],drag=null,moved=false,showOff=false;
  // rolled and flat positions share real units, so distances are comparable at every stage of unrolling
  const pos3=p=>{const rx=p.t*Math.cos(p.t),rz=p.t*Math.sin(p.t),fx=p.s-SM,y=p.h*HS;
    return {x:rx*(1-a)+fx*a,y,z:rz*(1-a)};};
  const KR=15,KF=(W-40)/SC;                                          // view scale: rolled vs flat
  const proj=q=>{const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
    const x=q.x*cy+q.z*sy,z=-q.x*sy+q.z*cy,y=q.y*cp-z*sp,zz=q.y*sp+z*cp;
    const k=KR*(1-a)+KF*a;return {x:W/2+x*k,y:H/2-y*k,z:zz};};
  const col=u=>{const c=u<0.5?[201+(232-201)*u*2,122+(203-122)*u*2,122+(168-122)*u*2]:[232+(122-232)*(u-0.5)*2,203+(156-203)*(u-0.5)*2,168+(198-168)*(u-0.5)*2];
    return `rgb(${c.map(Math.round).join(',')})`;};
  function draw(){
    ctx.clearRect(0,0,W,H);
    const P=pts.map((p,i)=>({...proj(pos3(p)),i})).sort((p,q)=>p.z-q.z);
    // sheet mesh (faint)
    ctx.lineWidth=0.6;ctx.strokeStyle='rgba(232,203,168,0.12)';
    for(let i=0;i<NT;i++){ctx.beginPath();for(let j=0;j<NH;j++){const q=proj(pos3(pts[i*NH+j]));j?ctx.lineTo(q.x,q.y):ctx.moveTo(q.x,q.y);}ctx.stroke();}
    for(let j=0;j<NH;j++){ctx.beginPath();for(let i=0;i<NT;i++){const q=proj(pos3(pts[i*NH+j]));i?ctx.lineTo(q.x,q.y):ctx.moveTo(q.x,q.y);}ctx.stroke();}
    // geodesic + chord
    if(sel.length===2){const A=pts[sel[0]],B=pts[sel[1]];
      ctx.beginPath();for(let k=0;k<=40;k++){const f=k/40,s=A.s+(B.s-A.s)*f,h=A.h+(B.h-A.h)*f;
        // invert arc length → t by bisection
        let lo=T0,hi=T1;for(let n=0;n<30;n++){const m=(lo+hi)/2;arc(m)<s?lo=m:hi=m;}
        const q=proj(pos3({t:(lo+hi)/2,h,s}));k?ctx.lineTo(q.x,q.y):ctx.moveTo(q.x,q.y);}
      ctx.strokeStyle='#E8CBA8';ctx.lineWidth=2.2;ctx.stroke();
      const pa=proj(pos3(A)),pb=proj(pos3(B));ctx.beginPath();ctx.moveTo(pa.x,pa.y);ctx.lineTo(pb.x,pb.y);
      ctx.setLineDash([5,4]);ctx.strokeStyle='rgba(255,255,255,0.85)';ctx.lineWidth=1.6;ctx.stroke();ctx.setLineDash([]);}
    // points
    for(const p of P){const r=sel.includes(p.i)?6:2.6;ctx.beginPath();ctx.arc(p.x,p.y,r,0,7);
      ctx.fillStyle=sel.includes(p.i)?'#fff':col(pts[p.i].u);ctx.globalAlpha=0.5+0.5*Math.max(0,Math.min(1,(p.z+12)/24));ctx.fill();ctx.globalAlpha=1;
      if(sel.includes(p.i)){ctx.fillStyle='#fff';ctx.font='bold 12px sans-serif';ctx.fillText(sel[0]===p.i?'u':'v',p.x+8,p.y-6);}}
    if(showOff){for(const o of offPts){const q=proj({x:o.x*(1-a)+o.x*2.2*a,y:o.y*HS,z:o.z*(1-a)});ctx.beginPath();ctx.arc(q.x,q.y,4,0,7);ctx.fillStyle='#777';ctx.fill();
      ctx.fillStyle='#8a8279';ctx.font='11px sans-serif';ctx.fillText('{{off_label}}',q.x+7,q.y+4);}}
  }
  function info(){if(sel.length<2)return;const A=pts[sel[0]],B=pts[sel[1]],pa=pos3(A),pb=pos3(B);
    const air=Math.hypot(pa.x-pb.x,pa.y-pb.y,pa.z-pb.z)/HS,sheet=Math.hypot(A.s-B.s,(A.h-B.h)*HS)/HS;   // in sheet-height units
    document.getElementById('mfPair').textContent='u ↔ v';
    document.getElementById('mfAir').textContent=air.toFixed(2);document.getElementById('mfSheet').textContent=sheet.toFixed(2);
    const r=sheet/Math.max(air,1e-6);
    document.getElementById('mfVerdict').textContent=r>2.5?'{{v_far}}':r>1.2?'{{v_mid}}':'{{v_same}}';}
  function tick(){if(Math.abs(a-target)>0.004){a+=(target-a)*0.08;draw();info();requestAnimationFrame(tick);}else if(a!==target){a=target;draw();info();}}
  cv.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY};moved=false;cv.setPointerCapture(e.pointerId);});
  cv.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.hypot(dx,dy)>3)moved=true;
    yaw+=dx*0.01;pitch=Math.max(-1.4,Math.min(1.4,pitch+dy*0.01));drag={x:e.clientX,y:e.clientY};draw();});
  cv.addEventListener('pointerup',e=>{if(drag&&!moved){const b=cv.getBoundingClientRect(),mx=(e.clientX-b.left)*W/b.width,my=(e.clientY-b.top)*H/b.height;
      let best=-1,bd=14;pts.forEach((p,i)=>{const q=proj(pos3(p)),d=Math.hypot(q.x-mx,q.y-my);if(d<bd){bd=d;best=i;}});
      if(best>=0){if(sel.length>=2)sel=[best];else if(sel[0]!==best)sel.push(best);info();draw();}}drag=null;});
  document.getElementById('mfUnroll').onclick=function(){target=target?0:1;this.classList.toggle('active',!!target);this.textContent=target?'{{btn_roll}}':'{{btn_unroll}}';tick();};
  document.getElementById('mfOff').onclick=function(){showOff=!showOff;this.classList.toggle('active',showOff);draw();};
  document.getElementById('mfReset').onclick=()=>{yaw=-0.6;pitch=0.8;sel=[];target=0;a=0;document.getElementById('mfUnroll').classList.remove('active');document.getElementById('mfUnroll').textContent='{{btn_unroll}}';
    document.getElementById('mfPair').textContent='{{pick}}';document.getElementById('mfAir').textContent='—';document.getElementById('mfSheet').textContent='—';document.getElementById('mfVerdict').textContent='';draw();};
  draw();
})();
</script>'''

MANIFOLD_STR = {
 "en": dict(
  title="Interactive: The Ant on the Crumpled Sheet", badge="drag · click · unroll",
  desc="Every dot is a representation — say, a sentence — lying on a two-dimensional sheet rolled up inside three-dimensional space. Colour is the sheet’s own coordinate (think of a gradient such as formality). <strong>Drag</strong> to rotate. <strong>Click two dots</strong> to compare the straight-line distance <em>through the air</em> with the distance an ant must walk <em>along the sheet</em>. Then <strong>unroll</strong> the sheet and watch the two agree.",
  cap="ambient space ℝ³ · the data manifold is the rolled sheet",
  lbl_dims="Dimensions", ambient_dim="ambient", intrinsic_dim="intrinsic",
  lbl_pair="Selected pair", pick="click two dots",
  lbl_air="Through the air — ambient ‖u − v‖", exp_air="What cosine or Euclidean distance on raw vectors measures.",
  lbl_sheet="Along the sheet — intrinsic (geodesic)",
  v_far="Neighbours in the air, strangers on the sheet — the ambient metric is misleading here.",
  v_mid="Moderate gap: the sheet’s curvature is starting to matter.",
  v_same="Close in both senses — locally the sheet is flat, and the two metrics agree.",
  btn_unroll="Unroll the sheet", btn_roll="Roll it back up", btn_off="Off-manifold points", btn_reset="Reset",
  leg_color="intrinsic coordinate", leg_air="through the air", leg_sheet="along the sheet", leg_off="off-manifold (e.g. ungrammatical)",
  off_label="*off-manifold",
 ),
 "zh": dict(
  title="互動：皺紙上的螞蟻", badge="拖曳・點選・攤平",
  desc="每個點都是一個表徵——比方說一個句子——落在一張捲進三維空間的二維紙面上。顏色是紙面自己的座標（可想成「正式程度」之類的漸層）。<strong>拖曳</strong>旋轉視角；<strong>點選兩個點</strong>，比較<em>隔空</em>的直線距離與螞蟻<em>沿紙面</em>必須走的距離；再按<strong>攤平</strong>，看兩者如何趨於一致。",
  cap="外圍空間 ℝ³・資料流形即捲起的紙面",
  lbl_dims="維度", ambient_dim="外圍", intrinsic_dim="內在",
  lbl_pair="已選取的點對", pick="請點選兩個點",
  lbl_air="隔空——外圍 ‖u − v‖", exp_air="對原始向量直接算餘弦或歐氏距離時，量到的就是這個。",
  lbl_sheet="沿紙面——內在（測地）",
  v_far="隔空是鄰居，紙上是陌路——外圍度量在此處會誤導。",
  v_mid="差距中等：紙面的彎曲開始起作用。",
  v_same="兩種意義下都很近——局部看來紙面是平的，兩種度量一致。",
  btn_unroll="攤平紙面", btn_roll="重新捲起", btn_off="流形外的點", btn_reset="重設",
  leg_color="內在座標", leg_air="隔空", leg_sheet="沿紙面", leg_off="流形外（如不合語法）",
  off_label="*流形外",
 ),
}

# ════════════════════════════════════════════════════════════════
# 2. CURVATURE — order dependence  (§9.1, after the second intuition box)
# ════════════════════════════════════════════════════════════════
CURVATURE = r'''<div class="sim" id="sim-curvature">
  <div class="sim-head"><h4>{{title}}</h4><span class="sim-badge">{{badge}}</span></div>
  <p class="sim-desc">{{desc}}</p>
  <div class="sim-stage wide">
    <div class="sim-fig"><canvas id="cvFlat" width="280" height="280"></canvas><div class="sim-cap">{{cap_flat}}</div></div>
    <div class="sim-fig"><canvas id="cvSphere" class="grab" width="280" height="280"></canvas><div class="sim-cap">{{cap_sphere}}</div></div>
    <div class="sim-panel">
      <div class="sim-box"><div class="sim-label">{{lbl_gap_flat}}</div><div class="sim-value" id="cvGapFlat">0.000</div>
        <div class="sim-explain">{{exp_flat}}</div></div>
      <div class="sim-box"><div class="sim-label">{{lbl_gap_sphere}}</div><div class="sim-value" id="cvGapSphere">—</div>
        <div class="sim-explain" id="cvExplain">{{exp_sphere}}</div></div>
      <div class="sim-box"><div class="sim-legend" style="margin:0"><i style="background:#E8CBA8"></i> {{leg_a}}<br><i style="background:#7A9CC6"></i> {{leg_b}}</div></div>
      <div class="sim-range"><span>{{lbl_step}}</span><input type="range" id="cvStep" min="0.15" max="1.3" step="0.01" value="0.7"><output id="cvStepOut">0.70</output></div>
      <div class="sim-controls"><button class="sim-btn active" id="cvWalk">{{btn_walk}}</button></div>
      <div class="sim-fig"><canvas id="cvChart" width="520" height="120"></canvas><div class="sim-cap">{{cap_chart}}</div></div>
    </div>
  </div>
</div>
<script>
(function(){
  const CW=520;const F=document.getElementById('cvFlat'),S=document.getElementById('cvSphere'),C=document.getElementById('cvChart');
  const fx=F.getContext('2d'),sx=S.getContext('2d'),cx=C.getContext('2d');
  const GOLD='#E8CBA8',BLUE='#7A9CC6';let d=0.7,prog=1,yaw=0.35,pitch=-0.25,drag=null;
  // ── sphere geometry: p on unit sphere, v unit tangent
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const step=(p,v,t)=>{const c=Math.cos(t),s=Math.sin(t);return [[c*p[0]+s*v[0],c*p[1]+s*v[1],c*p[2]+s*v[2]],[-s*p[0]+c*v[0],-s*p[1]+c*v[1],-s*p[2]+c*v[2]]];};
  const turnL=(p,v)=>cross(p,v),turnR=(p,v)=>cross(v,p);
  const p0=[0,-0.35,0.937],v0=[0,0.937,0.35];                     // start, heading "north"
  function spherePath(order){ // returns sampled points for both legs
    let p=p0,v=v0,out=[];const legs=order==='NE'?['N','E']:['E','N'];
    for(const L of legs){if(L==='E')v=turnR(p,v);else if(out.length)v=turnL(p,v);
      for(let k=0;k<=24;k++){const [q]=step(p,v,d*k/24);out.push(q);}[p,v]=step(p,v,d);}
    return out;}
  const ang=(a,b)=>Math.acos(Math.max(-1,Math.min(1,a[0]*b[0]+a[1]*b[1]+a[2]*b[2])));
  const gapFor=dd=>{const save=d;d=dd;const A=spherePath('NE'),B=spherePath('EN');d=save;return ang(A[A.length-1],B[B.length-1]);};
  const proj=q=>{const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
    const x=q[0]*cy+q[2]*sy,z=-q[0]*sy+q[2]*cy,y=q[1]*cp-z*sp,zz=q[1]*sp+z*cp;return {x:140+x*118,y:140-y*118,z:zz};};
  function drawSphere(){sx.clearRect(0,0,280,280);
    const g=sx.createRadialGradient(110,100,10,140,140,130);g.addColorStop(0,'#2e2923');g.addColorStop(1,'#15120f');
    sx.beginPath();sx.arc(140,140,118,0,7);sx.fillStyle=g;sx.fill();sx.strokeStyle='rgba(176,137,104,0.35)';sx.lineWidth=1.2;sx.stroke();
    sx.lineWidth=0.7;for(let la=-60;la<=60;la+=30){sx.beginPath();let first=true;for(let lo=0;lo<=360;lo+=6){const a=la*Math.PI/180,b=lo*Math.PI/180;const q=proj([Math.cos(a)*Math.sin(b),Math.sin(a),Math.cos(a)*Math.cos(b)]);
      if(q.z<0){first=true;continue;}first?sx.moveTo(q.x,q.y):sx.lineTo(q.x,q.y);first=false;}sx.strokeStyle='rgba(232,203,168,0.13)';sx.stroke();}
    for(let lo=0;lo<180;lo+=30){sx.beginPath();let first=true;for(let la=-90;la<=90;la+=4){const a=la*Math.PI/180,b=lo*Math.PI/180;const q=proj([Math.cos(a)*Math.sin(b),Math.sin(a),Math.cos(a)*Math.cos(b)]);
      if(q.z<0){first=true;continue;}first?sx.moveTo(q.x,q.y):sx.lineTo(q.x,q.y);first=false;}sx.strokeStyle='rgba(232,203,168,0.13)';sx.stroke();}
    const paths=[['NE',GOLD],['EN',BLUE]],ends=[];
    for(const [o,c] of paths){const P=spherePath(o),n=Math.max(2,Math.round(P.length*prog));sx.beginPath();let first=true;
      for(let i=0;i<n;i++){const q=proj(P[i]);if(q.z<-0.05){first=true;continue;}first?sx.moveTo(q.x,q.y):sx.lineTo(q.x,q.y);first=false;}
      sx.strokeStyle=c;sx.lineWidth=2.4;sx.stroke();const e=proj(P[n-1]);ends.push(e);sx.beginPath();sx.arc(e.x,e.y,4.5,0,7);sx.fillStyle=c;sx.fill();}
    const s0=proj(p0);sx.beginPath();sx.arc(s0.x,s0.y,4,0,7);sx.fillStyle='#fff';sx.fill();sx.fillStyle='#c8c0b6';sx.font='11px sans-serif';sx.fillText('s',s0.x+7,s0.y+4);
    if(prog>=1){sx.beginPath();sx.moveTo(ends[0].x,ends[0].y);sx.lineTo(ends[1].x,ends[1].y);sx.setLineDash([3,3]);sx.strokeStyle='rgba(255,255,255,0.7)';sx.lineWidth=1.2;sx.stroke();sx.setLineDash([]);}}
  function drawFlat(){fx.clearRect(0,0,280,280);fx.strokeStyle='rgba(232,203,168,0.13)';fx.lineWidth=0.7;
    for(let i=20;i<280;i+=26){fx.beginPath();fx.moveTo(i,0);fx.lineTo(i,280);fx.stroke();fx.beginPath();fx.moveTo(0,i);fx.lineTo(280,i);fx.stroke();}
    const k=110,ox=70,oy=210,L=d*k;
    const draw=(legs,c,off)=>{fx.beginPath();let x=ox+off,y=oy+off;fx.moveTo(x,y);const n=prog*2;
      legs.forEach((L_,i)=>{const f=Math.max(0,Math.min(1,n-i));if(L_==='N')y-=L*f;else x+=L*f;fx.lineTo(x,y);});
      fx.strokeStyle=c;fx.lineWidth=2.4;fx.stroke();fx.beginPath();fx.arc(x,y,4.5,0,7);fx.fillStyle=c;fx.fill();};
    draw(['N','E'],GOLD,0);draw(['E','N'],BLUE,2);
    fx.beginPath();fx.arc(ox,oy,4,0,7);fx.fillStyle='#fff';fx.fill();fx.fillStyle='#c8c0b6';fx.font='11px sans-serif';fx.fillText('s',ox-14,oy+4);}
  function drawChart(){cx.clearRect(0,0,CW,120);const x0=34,y0=98,w=CW-50,h=80;
    cx.strokeStyle='rgba(232,203,168,0.25)';cx.lineWidth=1;cx.beginPath();cx.moveTo(x0,y0-h);cx.lineTo(x0,y0);cx.lineTo(x0+w,y0);cx.stroke();
    const maxG=gapFor(1.3)*1.05;cx.beginPath();for(let i=0;i<=60;i++){const dd=0.15+1.15*i/60,g=gapFor(dd);const X=x0+w*(dd-0.15)/1.15,Y=y0-h*g/maxG;i?cx.lineTo(X,Y):cx.moveTo(X,Y);}
    cx.strokeStyle='#fff';cx.lineWidth=1.6;cx.stroke();
    cx.beginPath();cx.moveTo(x0,y0);cx.lineTo(x0+w,y0);cx.strokeStyle=GOLD;cx.setLineDash([2,3]);cx.stroke();cx.setLineDash([]);
    const g=gapFor(d),X=x0+w*(d-0.15)/1.15,Y=y0-h*g/maxG;cx.beginPath();cx.arc(X,Y,4,0,7);cx.fillStyle='#fff';cx.fill();
    cx.fillStyle='#8a8279';cx.font='10px sans-serif';cx.fillText('{{ax_x}}',x0+w-70,y0+14);cx.save();cx.translate(10,y0-10);cx.rotate(-Math.PI/2);cx.fillText('{{ax_y}}',0,0);cx.restore();
    cx.fillStyle=GOLD;cx.fillText('{{flat_line}}',x0+4,y0-4);}
  function info(){const g=gapFor(d);document.getElementById('cvGapSphere').textContent=g.toFixed(3)+' rad';
    document.getElementById('cvExplain').textContent=g<0.08?'{{e_small}}':g<0.4?'{{e_mid}}':'{{e_big}}';}
  function redraw(){drawFlat();drawSphere();drawChart();info();}
  function walk(){prog=0;const t0=performance.now();(function f(){prog=Math.min(1,(performance.now()-t0)/1400);drawFlat();drawSphere();if(prog<1)requestAnimationFrame(f);})();}
  document.getElementById('cvStep').oninput=e=>{d=+e.target.value;document.getElementById('cvStepOut').textContent=d.toFixed(2);prog=1;redraw();};
  document.getElementById('cvWalk').onclick=walk;
  S.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY};S.setPointerCapture(e.pointerId);});
  S.addEventListener('pointermove',e=>{if(!drag)return;yaw+=(e.clientX-drag.x)*0.01;pitch=Math.max(-1.3,Math.min(1.3,pitch+(e.clientY-drag.y)*0.01));drag={x:e.clientX,y:e.clientY};drawSphere();});
  S.addEventListener('pointerup',()=>drag=null);
  redraw();walk();
})();
</script>'''

CURVATURE_STR = {
 "en": dict(
  title="Interactive: Does the Order of Edits Matter?", badge="slider · walk · drag the globe",
  desc="Two editors start from the same sentence <em>s</em>. One applies <strong>make it polite</strong> then <strong>negate</strong> (gold); the other applies <strong>negate</strong> then <strong>make it polite</strong> (blue). Each edit is a step of fixed length in a fixed direction. On a flat surface the two routes always meet. On a curved one they do not — and the gap grows with the step. That gap is curvature made visible: the signature of two factors that <em>interact</em>.",
  cap_flat="flat space (K = 0): routes always meet", cap_sphere="curved space (K > 0): routes diverge — drag to rotate",
  lbl_gap_flat="Gap between endpoints — flat", exp_flat="Edits commute: Δ₁∘₂ = Δ₁ + Δ₂ exactly.",
  lbl_gap_sphere="Gap between endpoints — curved", exp_sphere="",
  lbl_step="step size", btn_walk="Walk again",
  leg_a="polite → negate", leg_b="negate → polite",
  cap_chart="gap vs. step size (curved); dotted line = flat",
  ax_x="step size", ax_y="gap", flat_line="flat: gap = 0",
  e_small="Tiny steps, tiny gap: zoomed in, the surface looks flat — this is local linearity.",
  e_mid="The two orders now land visibly apart: order-dependence is appearing.",
  e_big="Large loop, large gap: the two edits interact strongly — additivity has failed.",
 ),
 "zh": dict(
  title="互動：編輯的先後順序重要嗎？", badge="滑桿・行走・拖曳球面",
  desc="兩位編輯從同一個句子 <em>s</em> 出發。一位先<strong>改得禮貌</strong>再<strong>加上否定</strong>（金色）；另一位先<strong>加上否定</strong>再<strong>改得禮貌</strong>（藍色）。每一步編輯都是固定方向、固定長度的一步。在平坦表面上，兩條路線永遠會合；在彎曲表面上則否——而且落差隨步幅變大。這道落差就是看得見的曲率：兩個因素<em>彼此互動</em>的印記。",
  cap_flat="平坦空間（K = 0）：路線必會合", cap_sphere="彎曲空間（K > 0）：路線分岔——拖曳可旋轉",
  lbl_gap_flat="終點落差——平坦", exp_flat="編輯可交換：Δ₁∘₂ = Δ₁ + Δ₂ 恰好成立。",
  lbl_gap_sphere="終點落差——彎曲", exp_sphere="",
  lbl_step="步幅", btn_walk="再走一次",
  leg_a="禮貌 → 否定", leg_b="否定 → 禮貌",
  cap_chart="落差對步幅（彎曲）；虛線＝平坦",
  ax_x="步幅", ax_y="落差", flat_line="平坦：落差 = 0",
  e_small="步幅小、落差小：放大來看表面近乎平坦——這就是局部線性。",
  e_mid="兩種順序的終點已明顯分開：順序依賴開始浮現。",
  e_big="大迴圈、大落差：兩個編輯強烈互動——可加性已失效。",
 ),
}

# ════════════════════════════════════════════════════════════════
# 3. HYPERBOLIC TREE — "always more room"  (§9.2, after the intuition box)
# ════════════════════════════════════════════════════════════════
HTREE = r'''<div class="sim" id="sim-htree">
  <div class="sim-head"><h4>{{title}}</h4><span class="sim-badge">{{badge}}</span></div>
  <p class="sim-desc">{{desc}}</p>
  <div class="sim-stage wide">
    <div class="sim-fig"><canvas id="htEuc" width="280" height="280"></canvas><div class="sim-cap">{{cap_euc}}</div></div>
    <div class="sim-fig"><canvas id="htHyp" width="280" height="280"></canvas><div class="sim-cap">{{cap_hyp}}</div></div>
    <div class="sim-panel">
      <div class="sim-box"><div class="sim-label">{{lbl_count}}</div><div class="sim-value" id="htCount">—</div></div>
      <div class="sim-box"><div class="sim-label">{{lbl_euc}}</div><div class="sim-value" id="htEucGap">—</div><div class="sim-explain">{{exp_euc}}</div></div>
      <div class="sim-box"><div class="sim-label">{{lbl_hyp}}</div><div class="sim-value" id="htHypGap">—</div><div class="sim-explain">{{exp_hyp}}</div></div>
      <div class="sim-range"><span>{{lbl_depth}}</span><input type="range" id="htDepth" min="1" max="7" step="1" value="3"><output id="htDepthOut">3</output></div>
      <div class="sim-controls"><button class="sim-btn" id="htGrow">{{btn_grow}}</button><button class="sim-btn" id="htPlay">{{btn_play}}</button></div>
      <div class="sim-fig"><canvas id="htChart" width="520" height="120"></canvas><div class="sim-cap">{{cap_chart}}</div></div>
    </div>
  </div>
</div>
<script>
(function(){
  const E=document.getElementById('htEuc'),Hc=document.getElementById('htHyp'),C=document.getElementById('htChart');
  const ex=E.getContext('2d'),hx=Hc.getContext('2d'),cx=C.getContext('2d'),CW=520;
  const R=126,c0=140,MAXD=7,LN2=Math.log(2),GOLD='#E8CBA8';let depth=3,playing=null;
  const colD=k=>['#E8CBA8','#8CB4A0','#7A9CC6','#C97A7A','#B08968','#9E9BC6','#8CB4A0','#C97A7A'][k];
  // node (k,i): depth k, index i in 0..2^k-1 ; angle evenly spaced, parent = (k-1, i>>1)
  const theta=(k,i)=>2*Math.PI*(i+0.5)/Math.pow(2,k);
  const eucPos=(k,i)=>{const r=k/MAXD*R,t=theta(k,i);return {x:c0+r*Math.cos(t),y:c0+r*Math.sin(t)};};
  const rho=k=>k*LN2*1.05;                                   // hyperbolic radius
  const hypPos=(k,i)=>{const r=Math.tanh(rho(k)/2)*R,t=theta(k,i);return {x:c0+r*Math.cos(t),y:c0+r*Math.sin(t)};};
  const sibHyp=k=>2*Math.asinh(Math.sinh(rho(k))*Math.sin(Math.PI/Math.pow(2,k)));   // true hyperbolic sibling distance
  const sibEuc=k=>2*Math.PI*(k/MAXD)/Math.pow(2,k);                                  // Euclidean, disk radius = 1
  function disk(ctx){ctx.clearRect(0,0,280,280);const g=ctx.createRadialGradient(c0,c0,0,c0,c0,R);g.addColorStop(0,'#2a2520');g.addColorStop(1,'#15120f');
    ctx.beginPath();ctx.arc(c0,c0,R,0,7);ctx.fillStyle=g;ctx.fill();ctx.strokeStyle='rgba(176,137,104,0.3)';ctx.lineWidth=1.2;ctx.stroke();}
  function drawTree(ctx,pos,geo){disk(ctx);
    for(let k=1;k<=depth;k++)for(let i=0;i<Math.pow(2,k);i++){const a=pos(k-1,i>>1),b=pos(k,i);ctx.beginPath();ctx.moveTo(a.x,a.y);
      if(geo){const mx=(a.x+b.x)/2-c0,my=(a.y+b.y)/2-c0,n=Math.hypot(mx,my)/R,pull=0.35*(1-n);ctx.quadraticCurveTo(c0+mx*(1-pull),c0+my*(1-pull),b.x,b.y);}else ctx.lineTo(b.x,b.y);
      ctx.strokeStyle='rgba(176,137,104,0.28)';ctx.lineWidth=k<=2?1.2:0.8;ctx.stroke();}
    for(let k=0;k<=depth;k++){const r=k===0?6:Math.max(1.6,5.5-k*0.65);for(let i=0;i<Math.pow(2,k);i++){const p=pos(k,i);ctx.beginPath();ctx.arc(p.x,p.y,r,0,7);ctx.fillStyle=colD(k);ctx.fill();}}}
  function drawChart(){cx.clearRect(0,0,CW,120);const x0=34,y0=100,w=CW-50,h=86,rmax=rho(MAXD);
    cx.strokeStyle='rgba(232,203,168,0.25)';cx.beginPath();cx.moveTo(x0,y0-h);cx.lineTo(x0,y0);cx.lineTo(x0+w,y0);cx.stroke();
    const ymax=2*Math.PI*Math.sinh(rmax)*1.04,Y=v=>y0-h*v/ymax,X=r=>x0+w*r/rmax;
    const curve=(f,c)=>{cx.beginPath();for(let i=0;i<=60;i++){const r=rmax*i/60,X_=X(r),Y_=Y(f(r));i?cx.lineTo(X_,Y_):cx.moveTo(X_,Y_);}cx.strokeStyle=c;cx.lineWidth=1.6;cx.stroke();};
    curve(r=>2*Math.PI*r,'#9e958a');curve(r=>2*Math.PI*Math.sinh(r),GOLD);
    const r=rho(depth);[[2*Math.PI*r,'#9e958a'],[2*Math.PI*Math.sinh(r),GOLD]].forEach(([v,c])=>{cx.beginPath();cx.arc(X(r),Y(v),4,0,7);cx.fillStyle=c;cx.fill();});
    cx.fillStyle='#8a8279';cx.font='10px sans-serif';cx.fillText('r',x0+w-6,y0+12);cx.save();cx.translate(10,y0-14);cx.rotate(-Math.PI/2);cx.fillText('{{ax_y}}',0,0);cx.restore();
    cx.fillStyle='#9e958a';cx.fillText('2πr',x0+w-28,Y(2*Math.PI*rmax)-4);cx.fillStyle=GOLD;cx.fillText('2π sinh r',x0+w-62,Y(2*Math.PI*Math.sinh(rmax))+12);}
  function info(){document.getElementById('htDepthOut').textContent=depth;
    document.getElementById('htCount').textContent=Math.pow(2,depth)+' {{leaves}} · '+(Math.pow(2,depth+1)-1)+' {{nodes}}';
    document.getElementById('htEucGap').textContent=sibEuc(depth).toFixed(3);
    document.getElementById('htHypGap').textContent=sibHyp(depth).toFixed(2)+'  ';document.getElementById('htHypGap').innerHTML+='<small>({{onscreen}} '+(2*Math.PI*Math.tanh(rho(depth)/2)*R/Math.pow(2,depth)).toFixed(1)+' px)</small>';}
  function redraw(){drawTree(ex,eucPos,false);drawTree(hx,hypPos,true);drawChart();info();}
  const setDepth=k=>{depth=k;document.getElementById('htDepth').value=k;redraw();};
  document.getElementById('htDepth').oninput=e=>setDepth(+e.target.value);
  document.getElementById('htGrow').onclick=()=>setDepth(depth<MAXD?depth+1:1);
  document.getElementById('htPlay').onclick=function(){if(playing){clearInterval(playing);playing=null;this.classList.remove('active');return;}
    this.classList.add('active');setDepth(1);playing=setInterval(()=>{if(depth>=MAXD){clearInterval(playing);playing=null;this.classList.remove('active');}else setDepth(depth+1);},700);};
  redraw();
})();
</script>'''

HTREE_STR = {
 "en": dict(
  title="Interactive: A Tree That Never Runs Out of Room", badge="grow · compare",
  desc="The same binary taxonomy is laid out in two discs of identical size. On the left, a <strong>Euclidean</strong> disc: radius grows linearly with depth, so each generation has only $2\\pi r$ of circumference to share and the leaves crowd together. On the right, the <strong>Poincaré disc</strong> of hyperbolic space: siblings stay a <em>constant hyperbolic distance</em> apart at every depth — they only <em>look</em> crowded because the disc compresses the infinite plane into a finite picture. Grow the tree and watch the numbers.",
  cap_euc="Euclidean disc — leaves crowd", cap_hyp="Poincaré disc — always more room",
  lbl_depth="depth", lbl_count="Current generation",
  leaves="leaves", nodes="nodes in total",
  lbl_euc="Sibling spacing — Euclidean (disc radius = 1)", exp_euc="Halves with every generation: 2πr / 2ᵏ. Leaves soon overlap.",
  lbl_hyp="Sibling spacing — hyperbolic distance", exp_hyp="Stays constant. The on-screen pixel gap shrinks, the true distance does not.",
  btn_grow="Grow one level", btn_play="Animate growth",
  cap_chart="circumference of a circle of radius r — linear vs. exponential growth", ax_y="circumference",
  onscreen="on screen:",
 ),
 "zh": dict(
  title="互動：一棵永遠不缺位子的樹", badge="生長・比較",
  desc="同一棵二元分類樹，佈置在兩個大小相同的圓盤裡。左邊是<strong>歐氏</strong>圓盤：半徑隨深度線性增加，每一代只能分享 $2\\pi r$ 的圓周，葉節點越擠越密。右邊是雙曲空間的<strong>龐加萊圓盤</strong>：每一層的手足節點之間保持<em>固定的雙曲距離</em>——看起來擁擠，只因圓盤把無限大的平面壓進了有限的畫面。讓樹長大，看看數字怎麼變。",
  cap_euc="歐氏圓盤——葉節點擁擠", cap_hyp="龐加萊圓盤——永遠有空間",
  lbl_depth="深度", lbl_count="目前世代",
  leaves="片葉", nodes="個節點",
  lbl_euc="手足間距——歐氏（圓盤半徑＝1）", exp_euc="每一代減半：2πr / 2ᵏ。葉節點很快重疊。",
  lbl_hyp="手足間距——雙曲距離", exp_hyp="維持不變。螢幕上的像素間距在縮小，真實距離沒有。",
  btn_grow="再長一層", btn_play="動畫生長",
  cap_chart="半徑 r 的圓之周長——線性增長 vs 指數增長", ax_y="周長",
  onscreen="螢幕上：",
 ),
}

WIDGETS = [("sim-manifold", MANIFOLD, MANIFOLD_STR),
           ("sim-curvature", CURVATURE, CURVATURE_STR),
           ("sim-htree", HTREE, HTREE_STR)]

def render(tpl, strings):
    import json
    out = tpl
    for k, v in strings.items():
        # inside JS string literals ('{{key}}') use a JSON-escaped body so quotes can never break the script
        out = out.replace("'{{" + k + "}}'", "'" + json.dumps(v, ensure_ascii=False)[1:-1].replace("'", "\\'") + "'")
        out = out.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{(\w+)\}\}", out)
    assert not left, f"unfilled placeholders: {left}"
    return out

# Where each widget goes: (file, anchor regex that the widget follows)
ANCHORS = {
 "en": {
  "sim-manifold": r"(The number of directions the ant can move in is the \*\*intrinsic dimension\*\*; the size of the room is the \*\*ambient dimension\*\*\.\n\{\.intuition\}\n)",
  "sim-curvature": r"(the representation space is telling us that the two factors interact\.\n\{\.intuition\}\n)",
  "sim-htree": r"(so there is always room for the next generation\.\n\{\.intuition\}\n)",
 },
 "zh": {
  "sim-manifold": r"(螞蟻能移動的方向數是\*\*內在維度\*\*；房間的大小是\*\*外圍維度\*\*。\n\{\.intuition\}\n)",
  "sim-curvature": r"(表徵空間正在告訴我們：這兩個因素彼此互動。\n\{\.intuition\}\n)",
  "sim-htree": r"(所以下一代永遠有空間。\n\{\.intuition\}\n)",
 },
}
FILES = {"en": ROOT / "book.md", "zh": ROOT / "book.zh.md"}

def main():
    OUT.mkdir(exist_ok=True)
    insert = "--insert" in sys.argv
    for lang in ("en", "zh"):
        md = FILES[lang].read_text(encoding="utf-8") if insert else None
        for wid, tpl, strs in WIDGETS:
            html = render(tpl, strs[lang])
            (OUT / f"{wid}.{lang}.html").write_text(html, encoding="utf-8")
            if insert:
                # drop a previous copy of this widget, if any
                md = re.sub(rf'\n<div class="sim" id="{wid}">.*?</script>\n', "\n", md, flags=re.S)
                pat = ANCHORS[lang][wid]
                assert re.search(pat, md), f"[{lang}] anchor not found for {wid}"
                md = re.sub(pat, lambda m: m.group(1) + "\n" + html + "\n", md, count=1)
        if insert:
            FILES[lang].write_text(md, encoding="utf-8")
            print(f"✓ [{lang}] inserted {len(WIDGETS)} widgets into {FILES[lang].name}")
    print(f"✓ snippets written to {OUT}")

if __name__ == "__main__":
    main()
