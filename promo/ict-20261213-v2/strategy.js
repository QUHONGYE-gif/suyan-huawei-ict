// Animated method illustrations. The measured reranking example lives in cloud.js.
function heading(name,sub,t) {
  charText(name,960,151,{size:63,weight:600,spacing:5,p:prog(t,-.18,.85),grad:['#c7d8ff','#ffffff','#b1edff']});
  charText(sub,960,219,{size:29,weight:500,color:C.dim,spacing:4,p:prog(t,.2,1.25)});
}
function segment(x,y,u,v,col,weight=2,alpha=1,dash=[]) {
  ctx.save();ctx.lineWidth=weight;ctx.strokeStyle=rgba(col,alpha);ctx.lineCap='round';
  ctx.setLineDash(dash);ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke();ctx.restore();
}
function lightPoint(x,y,col,r,alpha=1) {
  if(r<=0 || alpha<=0)return;
  glow(x,y,r*4,col,.43*alpha);
  ctx.fillStyle=rgba(lighten(col,.64),alpha);
  ctx.beginPath();ctx.arc(x,y,r,0,TAU);ctx.fill();
}
function featureTitle(x,y,label,caption,p,color) {
  if(!p)return;
  charText(label,x,y,{align:'left',size:50,weight:600,color:lighten(color,.65),p});
  charText(caption,x,y+63,{align:'left',size:30,weight:500,color:C.dim,p});
}
SCENES.estimate=(t,D,L)=>{
  const fit=L[1].s,cal=L[2].s;
  const exit=1-E.inOut(prog(t,fit-.85,fit+.05));
  if(exit>0) {
    ctx.save();ctx.globalAlpha*=exit;
    const a=E.out(prog(t,0,1.2));
    drawLink([571,499],[1349,499],{grow:a,width:2,flow:{t,speed:.35,count:4}});
    for(let i=0;i<2;i++) {
      const x=i?1440:480,c=i?C.cyan:C.amber;
      orbit(x,499,94,c,t*(i?-1:1),a);
      drawArtifact('backbone',x,499,74,{ring:c,alpha:a});
      charText(i?'重新计算':'取回文件',x,676,{size:40,p:a,spacing:3,color:lighten(c)});
    }
    glow(960,503,245,C.blue,.32*a);
    charText('哪条路更快？',960,405,{size:72,weight:600,spacing:5,p:prog(t,.55,1.7)});
    ctx.restore();
  }
  if(exit===1)return;
  const u=t-fit,wide=E.inOut(prog(t,cal+2.35,cal+4.35));
  ctx.save();ctx.globalAlpha*=1-exit;
  heading('预测一次任务要花多久','耗时估计   ·   方法示意',u+.5);
  const x=230, y=812,w=920,h=460;
  const cx=q=>x+w*q;
  const cy=q=>y-64-315*q;
  const width=q=>32+62*(q-.52)**2+wide*42;
  const draw=E.inOut(prog(u,.85,3.7));
  for(let i=0;i<5;i++)segment(x,y-105*i,x+w,y-105*i,'#98afff',1.4,.18,[6,10]);
  segment(x,y,x+w+15,y,C.dim,2,.6);
  segment(x,y,x,y-h,C.dim,2,.6);
  charText('对数耗时',x,315,{size:28,color:C.dim});
  charText('任务规模',x+w*.5,881,{size:30,color:C.dim,spacing:2});
  const points=rng(427);
  for(let i=0;i<45;i++) {
    const q=.045+points()*.9;
    const residual=(points()+points()-1)*87;
    const show=E.out(prog(u,.035*i-.1,.035*i+.66));
    lightPoint(cx(q),cy(q)+residual,C.blue,5.1*show,.82);
  }
  if(draw>0) {
    const area=ctx.createLinearGradient(x,y,x+w,cy(1));
    area.addColorStop(0,rgba(C.violet,.18));area.addColorStop(1,rgba(C.cyan,.33));
    const boundary=sign=>Array.from({length:81},(_,i)=>{
      const q=draw*i/80;
      return [cx(q),cy(q)+sign*width(q)];
    });
    const hi=boundary(-1),lo=boundary(1);
    polyPath([...hi,...lo.reverse()]);ctx.fillStyle=area;ctx.fill();
    ctx.strokeStyle=rgba(C.cyan,.6);ctx.lineWidth=2;ctx.stroke();
    segment(x,cy(0),cx(draw),cy(draw),lighten(C.cyan,.55),3.4);
    lightPoint(cx(draw),cy(draw),C.cyan,7);
  }
  const separate=prog(t,cal-.3,cal+.6);
  const cues=[[.15,-42],[.28,58],[.43,-64],[.57,36],[.72,-54],[.86,65]];
  cues.forEach(([q,e],i)=>{
    const f=E.out(prog(t,cal+i*.26,cal+.65+i*.26));
    segment(cx(q),cy(q),cx(q),cy(q)+e*f,C.amber,2.8,f);
    lightPoint(cx(q),cy(q)+e*f,C.amber,7*f);
  });
  featureTitle(1260,421,'贝叶斯线性回归','任务规模  ×  算力配置',prog(u,-.15,1),C.blue);
  featureTitle(1260,638,'保形推断','独立校准集  ·  预测误差',separate,C.amber);
  if(draw>.75) {
    const a=prog(draw,.75,1);
    pill(1494,800,wide>.55?'校准后的预测区间':'耗时预测区间',C.cyan,{alpha:a,size:30});
  }
  ctx.restore();
};

function interval(x1,x2,y,col,p) {
  if(p<=0)return;
  const end=lerp(x1,x2,p);
  glow((end+x1)/2,y,153,col,.18*p);
  segment(x1,y,end,y,col,36,.19);
  segment(x1,y,end,y,col,5,.95);
  [x1,end].forEach(x=>{
    segment(x,y-25,x,y+25,lighten(col),4);
    lightPoint(x,y,col,7);
  });
}
SCENES.compare=(t,D,L)=>{
  const test=L[1].s, overlap=L[2].s;
  const move=E.inOut(prog(t,overlap-.1,overlap+1.45));
  const rx=lerp(864,1220,move),cx=lerp(1144,1020,move);
  const a=prog(t,.15,1),focus=prog(t,test-.4,test+.6);
  heading('复用，还是重算？','区间占优判据   ·   方法示意',t);
  ctx.save();ctx.globalAlpha*=a;
  for(let i=0;i<7;i++)segment(454+i*200,297,454+i*200,738,C.dim,1,.18,[5,12]);
  segment(430,739,1690,739,C.dim,2,.7);
  segment(1675,730,1690,739,C.dim,2,.7);segment(1675,748,1690,739,C.dim,2,.7);
  charText('耗时',1746,750,{size:28,color:C.dim});
  charText('复用',270,430,{size:49,spacing:5,color:lighten(C.amber),weight:600});
  charText('重算',270,657,{size:49,spacing:5,color:lighten(C.cyan),weight:600});
  charText('读取 + 传输 + 校验',270,484,{size:26,color:C.dim,p:prog(t,.5,2.8)});
  charText('沿依赖重新执行',270,712,{size:26,color:C.dim,p:prog(t,2.3,4)});
  interval(525,rx,415,C.amber,E.inOut(prog(t,.35,2.4)));
  interval(cx,1560,642,C.cyan,E.inOut(prog(t,2.2,4.25)));
  if(focus>0) {
    const mid=(rx+cx)/2;
    const red=prog(rx-cx,0,130);
    ctx.fillStyle=rgba(mixHex(C.green,C.red,red),.12*focus);
    ctx.fillRect(rx,376,cx-rx,305);
    segment(rx,374,rx,687,C.amber,2.2,focus,[7,7]);
    segment(cx,374,cx,687,C.cyan,2.2,focus,[7,7]);
    charText('复用上界',rx,344,{size:32,weight:600,color:lighten(C.amber),alpha:focus});
    charText('重算下界',cx,715,{size:32,weight:600,color:lighten(C.cyan),alpha:focus});
    const separated=rx<cx;
    charText(separated?'更快':'重叠',mid,550,{size:38,weight:600,color:lighten(separated?C.green:C.red),alpha:focus*clamp(Math.abs(rx-cx)/150)});
    const verdict=separated?'复用上界 < 重算下界    优先复用':'预测区间重叠    选择重算';
    pill(960,863,verdict,separated?C.amber:C.cyan,{alpha:prog(t,test+.8,test+1.6)*clamp(Math.abs(rx-cx)/90),size:34});
  }
  ctx.restore();
};

// Keep the file and its provenance visually separate. The dashed node survives eviction.
SCENES.storage=(t,D,L)=>{
  const branch=L[1].s,rank=L[2].s,evict=L[3].s,record=L[4].s;
  const open=E.out(prog(t,.25,1.6)), spread=E.inOut(prog(t,branch-1,branch+.65));
  const choose=E.inOut(prog(t,rank-.5,rank+1));
  const remove=E.inOut(prog(t,evict+1.3,evict+3.2));
  const saved=E.out(prog(t,record-.1,record+1.05));
  const original=lerp(960,1480,spread);
  heading('有限空间，优先留下什么？','依赖感知的存储保留策略',t);
  ctx.save();ctx.globalAlpha*=open;
  ctx.translate(original,0);
  const lift=96*(1-spread);
  ctx.translate(0,lift);
  // Each block is occupied or available. The top rail marks the target capacity.
  const count=16, step=lerp(35,54,1-spread);
  const limit=step*4, left=-count*step/2;
  charText('存储空间',0,333,{size:34,weight:600,spacing:4});
  for(let i=0;i<count;i++) {
    const x=left+i*step;
    const p=E.out(prog(t,.65+i*.083,1.12+i*.083));
    const used=i<12?p:p*(1-remove);
    const col=i<12?C.blue:C.amber;
    roundRect(x+3,390,step-6,68,7);
    ctx.fillStyle=rgba(col,.07);ctx.fill();ctx.strokeStyle=rgba(col,.45);ctx.lineWidth=1.5;ctx.stroke();
    if(used>0) {
      roundRect(x+5,392+64*(1-used),step-10,64*used,5);
      ctx.fillStyle=rgba(col,.82*used);ctx.fill();
      glow(x+step/2,424,49,col,.22*used);
    }
  }
  const target=prog(t,1.95,2.55);
  segment(limit,366,limit,478,'#ffffff',2.5,target);
  charText('预算线',limit,514,{size:25,alpha:target,color:'#e5eeff'});
  charText('需要释放空间',0,598,{size:39,spacing:3,weight:600,color:lighten(C.amber),alpha:target*(1-prog(t,rank-1.2,rank-.55))});
  if(choose>0) {
    const settle=prog(t,evict+1.9,evict+2.75);
    charText('每释放一单位空间',0,590,{size:31,weight:500,p:choose,color:C.dim,alpha:1-settle});
    charText('预计增加的重算时间',0,647,{size:39,weight:600,p:choose,color:'#f1f5ff',alpha:1-settle});
    const bars=[['共享骨架',295,C.amber],['候选结构 C',57,C.cyan]];
    bars.forEach(([name,w,col],i)=>{
      const y=728+i*80;
      const p=E.inOut(prog(t,rank+1.35+i*.9,rank+2.7+i*.9));
      charText(name,-76,y+10,{size:29,align:'right',color:lighten(col,.67),alpha:p*(1-settle)});
      segment(-40,y,275,y,C.dim,15,.12*p*(1-settle));
      segment(-40,y,-40+w*p,y,col,15,.9*p*(1-settle));
    });
    pill(0,593,'已满足存储预算',C.cyan,{icon:'check',alpha:prog(t,evict+2.8,evict+3.55),size:31});
    if(saved){
      const cardY=779;
      ctx.save();ctx.globalAlpha*=saved;ctx.translate(0,(1-saved)*22);
      glassPanel(-280,cardY-94,560,188,22,{edge:C.cyan});
      charText('候选结构 C   ·   生成记录',0,cardY-22,{size:33,weight:600,color:lighten(C.cyan,.73)});
      charText('输入    参数    模型版本    上游来源',0,cardY+42,{size:26,color:C.dim});
      ctx.restore();
    }
  }
  ctx.restore();
  if(!spread)return;
  const mid=563, x=298;
  const node=E.out(prog(t,branch-.9,branch+.4));
  ctx.save();ctx.globalAlpha*=node;
  glow(x,mid,235,C.amber,.2);
  drawArtifact('backbone',x,mid,93,{ring:C.amber});
  orbit(x,mid,110,C.amber,t*.85);
  charText('共享骨架',x,mid+171,{size:39,weight:600,color:lighten(C.amber,.7)});
  charText('体积小  ·  多个分支共用',x,mid+222,{size:24,color:C.dim});
  ctx.restore();
  const fade=1-remove;
  [346,563,780].forEach((y,i)=>{
    const name='ABC'[i],at=branch+.32+i*.64;
    const seq=E.out(prog(t,at+.35,at+1.15)),structure=E.out(prog(t,at+1.25,at+2.1));
    const highlight=prog(t,rank+2,rank+3.8);
    const col=i===2?mixHex(C.cyan,C.amber,highlight):C.cyan;
    const active=i===2?fade:1;
    const speed=.47;
    drawLink([x+108,mid],[605,y],{color:C.amber,grow:E.inOut(prog(t,at,at+.88)),width:2.6,flow:{t,speed,count:2}});
    drawArtifact('sequence',663,y,58,{ring:C.violet,alpha:seq});
    charText('序列 '+name,663,y+105,{size:27,alpha:seq,color:'#dfd8ff'});
    drawLink([723,y],[930,y],{color:col,grow:E.inOut(prog(t,at+.85,at+1.65)),width:2.6,alpha:.5+.5*active,flow:active>.5?{t,speed,count:2}:null});
    drawArtifact('structure',990,y,59,{ring:col,alpha:structure*active});
    charText('候选结构 '+name,990,y+105,{size:27,color:lighten(col,.6),alpha:structure});
    if(i!==2)return;
    const pulse=prog(t,evict-.55,evict+.45)*(1-remove);
    orbit(990,y,74,C.amber,t*1.25,pulse);
    if(remove>0){
      ctx.save();ctx.globalAlpha*=remove;
      ctx.strokeStyle=rgba(C.dim,.7);ctx.lineWidth=2;ctx.setLineDash([6,7]);ctx.beginPath();ctx.arc(990,y,61,0,TAU);ctx.stroke();ctx.restore();
      charText('已移出',990,y+8,{size:23,alpha:remove,color:C.dim});
      drawLink([1055,y],[1194,y],{grow:saved,color:C.cyan,dash:[6,4],flow:{t,speed:.45,count:1}});
      const update=prog(t,evict+2.82,evict+3.5)*(1-prog(t,record-.75,record-.15));
      orbit(663,y,73,C.violet,-t*1.7,update);
      pill(1480,739,'更新关联分支的估计',C.violet,{size:28,alpha:update});
    }
  });
};
