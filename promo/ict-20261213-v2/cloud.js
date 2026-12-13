// Draw the cloud architecture with the same particle trails, light and typography as the provenance graph.
function orbit(x,y,r,col,t,alpha=1) {
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.lineWidth=1.5;
  ctx.strokeStyle=rgba(col,.42);
  ctx.beginPath(); ctx.arc(x,y,r,0,TAU); ctx.stroke();
  ctx.strokeStyle=rgba(col,.75);
  ctx.lineWidth=3;
  ctx.beginPath(); ctx.arc(x,y,r,t-.68,t); ctx.stroke();
  glow(x+r*Math.cos(t),y+r*Math.sin(t),18,col,.9);
  ctx.restore();
}
function serviceIcon(index,x,y,col,t) {
  ctx.save(); ctx.translate(x,y);
  glow(0,0,128,col,.25);
  orbit(0,0,64,col,t*.55+index*2);
  ctx.lineWidth=3; ctx.strokeStyle=lighten(col,.57); ctx.lineJoin='round';ctx.lineCap='round';
  ctx.fillStyle=rgba(col,.14);
  if(index===0){
    const points=Array.from({length:6},(_,i)=>[34*Math.cos(i*TAU/6+t*.18),34*Math.sin(i*TAU/6+t*.18)]);
    points.forEach(([u,v],i)=>{
      ctx.strokeStyle=rgba(col,.55);ctx.lineWidth=1.7;
      ctx.beginPath();ctx.moveTo(u,v);ctx.lineTo(...points[(i+2)%6]);ctx.lineTo(0,0);ctx.stroke();
      glow(u,v,18,col,.6);
      ctx.fillStyle='#edf6ff';ctx.beginPath();ctx.arc(u,v,4.5,0,TAU);ctx.fill();
    });
    glow(0,0,23,col,.8);ctx.beginPath();ctx.arc(0,0,6,0,TAU);ctx.fill();
  } else if(index===1) {
    for(let j=1;j>=-1;j--){
      const h=j*(16+2*Math.cos(t*2));
      polyPath([[0,h-16],[33,h],[0,h+16],[-33,h]]);
      ctx.fillStyle=darken(col,.72);ctx.fill();ctx.stroke();
    }
  } else if(index===2) {
    ctx.beginPath();ctx.ellipse(0,-23,29,11,0,0,TAU);ctx.fill();ctx.stroke();
    for(let j=0;j<3;j++){
      const h=-23+16*j;
      ctx.beginPath();ctx.moveTo(-29,h);ctx.lineTo(-29,h+16);
      ctx.ellipse(0,h+16,29,11,0,Math.PI,0,true);ctx.lineTo(29,h);ctx.stroke();
    }
  } else {
    polyPath([[0,-36],[31,-18],[31,18],[0,36],[-31,18],[-31,-18]]);
    ctx.fill();ctx.stroke();ctx.beginPath();ctx.moveTo(-31,-18);ctx.lineTo(0,0);
    ctx.lineTo(31,-18);ctx.moveTo(0,0);ctx.lineTo(0,36);ctx.stroke();
    ctx.fillStyle=rgba(col,.26);polyPath([[0,-36],[31,-18],[0,0],[-31,-18]]);ctx.fill();
  }
  ctx.restore();
}
SCENES.cloud=(t,D,L)=>{
  const enter=E.out(prog(t,0,1.3)), expand=E.inOut(prog(t,2.6,4.4));
  const hub=lerp(960,826,expand), mid=520;
  const ask=L[1].s, answer=L[2].s, save=L[3].s, fetch=L[4].s;
  const confirm=prog(t,save-1.9,save-1.2), back=prog(t,fetch,fetch+.6);
  charText('华为云协同架构',960,131,{size:60,weight:600,spacing:7,p:enter,grad:['#d4dcff','#ffffff','#99e1ff']});
  const services=[
    [answer-.7,250,C.violet,'MaaS','模型服务  ·  解释复用选项'],
    [save-.6,444,C.blue,'DCS Redis','缓存任务进度'],
    [save+1.1,638,C.cyan,'RDS for PostgreSQL','记录实验与文件索引'],
    [save+2.7,832,C.amber,'OBS','归档结果文件']
  ];
  const incoming=E.out(prog(t,ask-.8,ask+.1));
  const returned=E.inOut(prog(t,fetch+1.9,fetch+3.55));
  const intent=1-prog(t,answer-.1,answer+.4);
  const reply=prog(t,answer,answer+.45)*(1-prog(t,save-1.8,save-1.4));
  charText('提出需求',510,479,{size:27,spacing:4,color:C.dim,alpha:incoming*intent});
  drawLink([346,mid],[hub-147,mid],{grow:incoming,width:2.5,color:mixHex(C.blue,C.amber,back),flow:{t,speed:back?-.65:reply?-.45:.45,count:3}});
  charText('比较选项',510,479,{size:27,spacing:4,color:C.dim,alpha:reply});
  charText('提交任务',510,479,{size:27,spacing:4,color:C.dim,alpha:prog(t,save-1.4,save-1)*(1-prog(t,fetch-.6,fetch))});
  charText('取回文件',510,479,{size:27,spacing:4,color:lighten(C.amber),alpha:back});
  drawPerson(267,mid,1.53,C.blue,incoming);
  charText('研究者',267,652,{size:36,spacing:4,p:incoming});
  const focus=prog(t,ask-.2,ask+.6);
  const dismiss=1-prog(t,fetch-.5,fetch+.1);
  pill(267,317,'复现已有结果',C.amber,{alpha:focus*dismiss,size:28,scale:.9+.1*focus});
  pill(267,389,'生成新样本',C.cyan,{alpha:prog(t,ask+1.2,ask+1.9)*dismiss,size:28});
  pill(267,733,'研究者确认',C.cyan,{icon:'check',alpha:confirm*dismiss,size:25});
  services.forEach(([at,y,col,name,role],i)=>{
    const grow=E.inOut(prog(t,at,at+1));
    const show=E.out(prog(t,at+.35,at+1.15));
    if(!grow)return;
    const y0=mid+(i-1.5)*60, x0=hub+Math.sqrt(145*145-(y0-mid)**2);
    const active=prog(t,at,at+.6)*(1-prog(t,at+1.8,at+2.6));
    const reverse=i===0 || (i>1 && t>fetch);
    drawLink([x0,y0],[1256,y],{grow,width:2+active*1.6,color:col,flow:{t,speed:reverse?-.55:.48,count:3}});
    ctx.save();ctx.globalAlpha*=show;
    glow(1320,y,160,col,active*.25);
    serviceIcon(i,1320,y,col,t);
    charText(name,1430,y-5,{align:'left',size:i===2?36:44,weight:600,fam:LATIN,color:lighten(col,.64),p:show});
    charText(role,1430,y+44,{align:'left',size:29,weight:500,spacing:1,color:'#d2dbfa',p:show});
    ctx.restore();
    if(i>1 && back) {
      const u=E.inOut(prog(t,fetch+(i-2)*.85,fetch+1.1+(i-2)*.85));
      const p=curvePoint([1256,y],[x0,y0],u);
      glow(...p,47,col,.9*Math.sin(u*Math.PI));
    }
  });
  ctx.save();ctx.translate(hub,mid);ctx.scale(1.28-.28*expand,1.28-.28*expand);
  glow(0,0,341,C.blue,.28*enter);
  orbit(0,0,145,C.blue,t*.83,enter);
  orbit(0,0,133,C.violet,-t*.55,enter*.53);
  drawEmblem(0,0,91+3*Math.sin(t*1.7),enter);
  charText('ECS',0,221,{size:55,fam:LATIN,spacing:4,weight:600,p:enter});
  charText('溯研工作台与智能体',0,279,{size:31,spacing:3,p:enter,color:'#d8e6ff'});
  ctx.restore();
  if(back){
    glow(lerp(hub-145,346,returned),mid,52,C.amber,.74*back);
    pill(267,370,'文件校验一致',C.amber,{icon:'check',size:27,alpha:prog(t,fetch+3.1,fetch+3.75)});
  }
};

// Top ten from the ECS snapshot, in descending Wh. Each pulse represents a paired run.
const meters=['M057','M009','M003','M019','M043','M018','M065','M056','M058','M068'];
SCENES.proof=(t,D,L)=>{
  const start=E.out(prog(t,0,.95)), second=L[1].s;
  const change=E.inOut(prog(t,3.6,5.25));
  const results=E.out(prog(t,second-.1,second+.85));
  const shift=E.inOut(prog(t,second-.65,second+.5));
  charText('华为云 ECS 实测',960,132,{size:59,weight:600,spacing:4,p:start,grad:['#c5dbff','#fff','#a1edff']});
  charText('合成电表数据   ·   128 只电表   ×   2,048 个时段',960,205,{size:30,color:C.dim,spacing:2,p:prog(t,.2,1.2)});
  const x=lerp(960,590,shift);
  ctx.save();ctx.translate(x,0);
  charText('用电量排名',0,333,{size:35,weight:600,spacing:4,p:start});
  const from=prog(t,1.6,2.4);
  charText('前 5',-134*E.inOut(prog(t,2.75,3.35)),446,{size:67,weight:600,p:from,color:lighten(C.blue,.7)});
  drawLink([-54,424],[54,424],{color:C.amber,width:3,grow:prog(t,3.1,3.75),flow:{count:1,t,speed:.8}});
  charText('前 10',165,446,{size:67,weight:600,p:prog(t,3.5,4.25),color:lighten(C.amber,.54)});
  meters.forEach((m,i)=>{
    const col=i<5?C.blue:C.amber;
    const at=i<5?.8+i*.13:3.72+(i-5)*.27;
    const show=E.out(prog(t,at,at+.6));
    const px=(i%5-2)*140,py=576+Math.floor(i/5)*167-20*(1-change);
    ctx.save();ctx.globalAlpha*=show;ctx.translate(px,py+22*(1-show));
    orbit(0,0,43,col,t*1.6+i);
    glow(0,0,89,col,.29);
    charText(String(i+1),0,12,{size:35,weight:600,fam:LATIN});
    charText(m,0,86,{size:23,weight:500,fam:MONO,color:lighten(col,.5)});
    ctx.restore();
  });
  ctx.restore();
  if(!results)return;
  const q=prog(t,second+.6,second+3.25);
  const n=Math.min(8,Math.floor(q*9));
  drawLink([952,355],[952,830],{color:C.blue,width:1.4,grow:results,alpha:.5});
  charText('复用汇总与全量重算对照',1320,342,{size:34,spacing:2,weight:500,p:results});
  charText(n+' / 8',1320,555,{size:166,weight:600,fam:LATIN,p:results,grad:['#e4f9ff','#79e0ff']});
  for(let i=0;i<8;i++){
    const px=1320+(i-3.5)*72;
    ctx.save();ctx.translate(px,648);ctx.globalAlpha*=results;
    ctx.lineWidth=2;ctx.strokeStyle=rgba(C.cyan,.5);ctx.beginPath();ctx.arc(0,0,23,0,TAU);ctx.stroke();
    if(n>i){
      glow(0,0,54,C.cyan,.42);
      ctx.lineWidth=4;ctx.strokeStyle=lighten(C.cyan,.7);
      ctx.beginPath();ctx.moveTo(-10,0);ctx.lineTo(-3,7);ctx.lineTo(11,-8);ctx.stroke();
    }
    ctx.restore();
  }
  charText('排名全部一致',1320,775,{size:50,spacing:6,color:lighten(C.cyan,.62),weight:600,p:prog(t,second+3,second+3.85)});
};
