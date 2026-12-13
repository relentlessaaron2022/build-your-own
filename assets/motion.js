/* Relentless motion system — stars, orbits, reveal, tilt, parallax. $0, no libs. */
(function(){
"use strict";
var reduced=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
var fine=window.matchMedia("(pointer: fine)").matches;

/* kinetic headline: wrap words, keep text identical */
document.querySelectorAll("h1").forEach(function(h){
  var i=0;
  function walk(node){
    Array.prototype.slice.call(node.childNodes).forEach(function(n){
      if(n.nodeType===3){
        var frag=document.createDocumentFragment();
        n.textContent.split(/(\s+)/).forEach(function(part){
          if(!part)return;
          if(/^\s+$/.test(part)){frag.appendChild(document.createTextNode(" "));return;}
          var s=document.createElement("span");s.className="m-word";s.style.setProperty("--i",i++);s.textContent=part;frag.appendChild(s);
        });
        node.replaceChild(frag,n);
      }else if(n.nodeType===1&&n.tagName!=="BR"){walk(n);}
    });
  }
  walk(h);
});

/* orbiting nucleus in header/hero */
var anchor=document.querySelector("header .wrap, header, .hero-dark .wrap, main .wrap, .wrap");
if(anchor){
  var o=document.createElement("div");o.className="m-orbit";o.setAttribute("aria-hidden","true");
  o.innerHTML='<div class="ring"><span class="node n1"></span><span class="node n2"></span><span class="node n3"></span><span class="node n4"></span></div><div class="ring r2"></div><div class="ring r3"></div><div class="core"></div>';
  var h1=anchor.querySelector("h1");
  if(h1&&h1.parentNode===anchor){anchor.insertBefore(o,h1.nextSibling);}else{anchor.appendChild(o);}
}

/* scroll progress */
var bar=document.createElement("div");bar.id="m-progress";document.body.appendChild(bar);

/* reveal on scroll, staggered inside grids */
var targets=document.querySelectorAll(".card,.offer,h2,.sub,.hero,.close,.note,.fact-grid p,section li");
targets.forEach(function(el,idx){el.classList.add("m-reveal");el.style.setProperty("--d",((idx%4)*90)+"ms");});
if(reduced||!("IntersectionObserver" in window)){
  targets.forEach(function(el){el.classList.add("m-in");});
}else{
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add("m-in");io.unobserve(e.target);}});},{threshold:.12,rootMargin:"0px 0px -6% 0px"});
  targets.forEach(function(el){io.observe(el);});
}

/* card tilt + tap pulse */
if(fine&&!reduced){
  document.querySelectorAll(".card,.offer").forEach(function(c){
    c.addEventListener("pointermove",function(e){
      var r=c.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;
      c.style.transform="translateY(-8px) rotateX("+(-y*5)+"deg) rotateY("+(x*6)+"deg)";
    });
    c.addEventListener("pointerleave",function(){c.style.transform="";});
  });
}

/* parallax + progress, rAF-throttled */
var heroImg=document.querySelector(".hero img"),ticking=false;
function onScroll(){
  if(ticking)return;ticking=true;
  requestAnimationFrame(function(){
    var max=document.documentElement.scrollHeight-innerHeight;
    bar.style.width=(max>0?(scrollY/max*100):0)+"%";
    if(heroImg&&!reduced){heroImg.style.setProperty("--py",(scrollY*-0.04)+"px");}
    ticking=false;
  });
}
addEventListener("scroll",onScroll,{passive:true});onScroll();

/* ambient starfield with connecting nodes */
if(reduced)return;
var cv=document.createElement("canvas");cv.id="m-stars";cv.setAttribute("aria-hidden","true");
document.body.insertBefore(cv,document.body.firstChild);
var ctx=cv.getContext("2d"),W,H,pts=[],mx=-999,my=-999,running=true;
var COLORS=["212,164,55","236,227,209","224,69,90"];
function size(){
  var dpr=Math.min(devicePixelRatio||1,1.5);
  W=innerWidth;H=innerHeight;cv.width=W*dpr;cv.height=H*dpr;ctx.setTransform(dpr,0,0,dpr,0,0);
  var n=Math.min(90,Math.max(36,Math.floor(W*H/22000)));
  pts=Array.from({length:n},function(){return{x:Math.random()*W,y:Math.random()*H,vx:(Math.random()-.5)*.28,vy:(Math.random()-.5)*.28,r:Math.random()*1.8+.6,c:COLORS[Math.floor(Math.random()*3)],p:Math.random()*6.28};});
}
size();addEventListener("resize",size);
addEventListener("pointermove",function(e){mx=e.clientX;my=e.clientY;},{passive:true});
document.addEventListener("visibilitychange",function(){running=!document.hidden;if(running)requestAnimationFrame(tick);});
function tick(t){
  if(!running)return;
  ctx.clearRect(0,0,W,H);
  pts.forEach(function(p){
    p.x+=p.vx;p.y+=p.vy;
    if(p.x<0||p.x>W)p.vx*=-1;if(p.y<0||p.y>H)p.vy*=-1;
    var dx=p.x-mx,dy=p.y-my,d2=dx*dx+dy*dy;
    if(d2<14400){p.x+=dx*.012;p.y+=dy*.012;}
    var a=.45+.4*Math.sin(t/700+p.p);
    ctx.beginPath();ctx.arc(p.x,p.y,p.r,0,6.283);ctx.fillStyle="rgba("+p.c+","+a+")";ctx.fill();
  });
  for(var i=0;i<pts.length;i++)for(var j=i+1;j<pts.length;j++){
    var a=pts[i],b=pts[j],dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy;
    if(d2<12100){ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.strokeStyle="rgba(212,164,55,"+(0.16*(1-d2/12100))+")";ctx.stroke();}
  }
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
})();

/* ===== v2: neon kinetic actions + expand-to-study ===== */
(function(){
"use strict";
var reduced=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
var fine=window.matchMedia("(pointer: fine)").matches;

/* eye-capture burst on arrival, once */
if(!reduced){var b=document.createElement("div");b.className="m-burst";b.setAttribute("aria-hidden","true");document.body.appendChild(b);setTimeout(function(){b.remove();},1600);}

/* cursor spark trail, capped */
if(fine&&!reduced){
  var last=0,live=0;
  addEventListener("pointermove",function(e){
    var now=performance.now();if(now-last<55||live>26)return;last=now;live++;
    var s=document.createElement("span");s.className="m-spark";
    var sz=5+Math.random()*7;s.style.width=s.style.height=sz+"px";
    s.style.left=(e.clientX-sz/2)+"px";s.style.top=(e.clientY-sz/2)+"px";
    s.style.setProperty("--dx",((Math.random()-.5)*70)+"px");
    s.style.setProperty("--dy",(-24-Math.random()*46)+"px");
    document.body.appendChild(s);setTimeout(function(){s.remove();live--;},820);
  },{passive:true});
}

/* card spotlight follows pointer */
document.querySelectorAll(".card,.offer").forEach(function(c){
  c.addEventListener("pointermove",function(e){
    var r=c.getBoundingClientRect();
    c.style.setProperty("--mx",((e.clientX-r.left)/r.width*100)+"%");
    c.style.setProperty("--my",((e.clientY-r.top)/r.height*100)+"%");
  },{passive:true});
});

/* expand-to-study modal + own window */
var modal=document.createElement("div");modal.className="m-modal";modal.setAttribute("role","dialog");modal.setAttribute("aria-modal","true");modal.setAttribute("aria-label","Expanded view");
modal.innerHTML='<div class="m-modal-box"><div class="m-modal-bar"><button type="button" class="m-modal-btn m-own">Open in own window</button><button type="button" class="m-modal-btn m-close" aria-label="Close expanded view">Close ✕</button></div><div class="m-modal-body"></div></div>';
document.body.appendChild(modal);
var bodyEl=modal.querySelector(".m-modal-body"),closeBtn=modal.querySelector(".m-close"),ownBtn=modal.querySelector(".m-own"),lastFocus=null,current=null;
function openModal(src){
  lastFocus=document.activeElement;current=src;
  var clone=src.cloneNode(true);
  clone.classList.remove("m-reveal");clone.style.transform="";clone.style.opacity="1";
  clone.querySelectorAll(".m-expand").forEach(function(x){x.remove();});
  bodyEl.innerHTML="";bodyEl.appendChild(clone);
  modal.classList.add("m-open");document.body.classList.add("m-lock");closeBtn.focus();
}
function closeModal(){
  modal.classList.remove("m-open");document.body.classList.remove("m-lock");bodyEl.innerHTML="";current=null;
  if(lastFocus&&lastFocus.focus)lastFocus.focus();
}
closeBtn.addEventListener("click",closeModal);
modal.addEventListener("click",function(e){if(e.target===modal)closeModal();});
addEventListener("keydown",function(e){if(e.key==="Escape"&&modal.classList.contains("m-open"))closeModal();});
ownBtn.addEventListener("click",function(){
  if(!current)return;
  var clone=current.cloneNode(true);
  clone.querySelectorAll(".m-expand").forEach(function(x){x.remove();});
  var title=(current.querySelector("h1,h2,h3")||{}).textContent||document.title;
  var css=Array.prototype.map.call(document.querySelectorAll('link[rel="stylesheet"]'),function(l){return '<link rel="stylesheet" href="'+l.href+'">';}).join("");
  var html='<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title.replace(/</g,"&lt;")+'</title>'+css+'<style>body{background:#0d0a07;color:#f3ead8;font-family:Georgia,serif;margin:0;padding:clamp(18px,4vw,48px)}img{max-width:100%;height:auto}</style></head><body>'+clone.outerHTML+'</body></html>';
  var url=URL.createObjectURL(new Blob([html],{type:"text/html"}));
  window.open(url,"_blank","noopener");
});
document.querySelectorAll(".card,.offer").forEach(function(c){
  if(c.querySelector(":scope > .m-expand"))return;
  var btn=document.createElement("button");btn.type="button";btn.className="m-expand";btn.textContent="⤢ Expand";
  var label=(c.querySelector("h1,h2,h3")||{}).textContent;
  btn.setAttribute("aria-label","Expand"+(label?": "+label.trim():"")+" to study");
  btn.addEventListener("click",function(e){e.preventDefault();e.stopPropagation();openModal(c);});
  c.appendChild(btn);
});
})();

/* ===== v3: explainer-style grammar, original house implementation ===== */
(function(){
"use strict";
var reduced=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
var path=location.pathname;
var brain=/brain-universe/.test(path), hub=!brain&&/build-your-own\/?(index\.html)?$/.test(path);
var strong=brain||hub;
function visible(el){var r=el.getBoundingClientRect();return r.bottom>0&&r.top<innerHeight;}

/* --- timeline scrubber: markers = sections, fill = scroll --- */
var heads=Array.prototype.slice.call(document.querySelectorAll("h2"));
if(heads.length>1){
  var tl=document.createElement("nav");tl.className="m-timeline";tl.setAttribute("aria-label","Section timeline");
  tl.innerHTML='<div class="m-track"><div class="m-fill"></div></div>';
  document.body.appendChild(tl);
  var fill=tl.querySelector(".m-fill"),marks=[];
  heads.forEach(function(h,i){
    var b=document.createElement("button");b.type="button";b.className="m-mark";
    b.style.left=(heads.length===1?50:(6+88*i/(heads.length-1)))+"%";
    b.title=(h.textContent||"").trim();b.setAttribute("aria-label","Go to: "+b.title);
    b.addEventListener("click",function(){h.scrollIntoView({behavior:reduced?"auto":"smooth",block:"start"});});
    tl.appendChild(b);marks.push(b);
  });
  var tick=false;
  function upd(){
    if(tick)return;tick=true;
    requestAnimationFrame(function(){
      var max=document.documentElement.scrollHeight-innerHeight;
      var p=max>0?scrollY/max:0;fill.style.width=(p*100)+"%";
      heads.forEach(function(h,i){marks[i].classList.toggle("m-hit",h.getBoundingClientRect().top<innerHeight*.55);});
      tick=false;
    });
  }
  addEventListener("scroll",upd,{passive:true});upd();
}

/* --- route map line under the orbit (brain + brand-bundle strongest) --- */
var orbit=document.querySelector(".m-orbit");
if(orbit&&(brain||/brand-bundle/.test(path))){
  var svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("class","m-route");svg.setAttribute("viewBox","0 0 680 90");svg.setAttribute("aria-hidden","true");
  svg.innerHTML='<path d="M14 74 C150 10, 250 86, 360 44 S 560 8, 666 40"/><circle cx="14" cy="74" r="7"/><circle cx="360" cy="44" r="6"/><circle class="m-dest" cx="666" cy="40" r="9"/>';
  orbit.parentNode.insertBefore(svg,orbit.nextSibling);
}

/* --- evidence-board strings + pins between cards (brain + hub) --- */
function board(){
  if(!strong||innerWidth<641)return;
  document.querySelectorAll(".grid").forEach(function(g){
    var cards=Array.prototype.slice.call(g.querySelectorAll(":scope > .card, :scope > .offer"));
    if(cards.length<3)return;
    g.classList.add("m-gridwrap");
    var old=g.querySelector(":scope > .m-strings");if(old)old.remove();
    g.querySelectorAll(":scope > .m-pin").forEach(function(p){p.remove();});
    var gr=g.getBoundingClientRect();
    var svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("class","m-strings");svg.setAttribute("aria-hidden","true");
    svg.setAttribute("viewBox","0 0 "+gr.width+" "+gr.height);svg.setAttribute("preserveAspectRatio","none");
    var pts=cards.map(function(c){var r=c.getBoundingClientRect();return{x:r.left-gr.left+r.width/2,y:r.top-gr.top+16};});
    for(var i=0;i<pts.length-1;i++){
      var l=document.createElementNS("http://www.w3.org/2000/svg","line");
      l.setAttribute("x1",pts[i].x);l.setAttribute("y1",pts[i].y);
      l.setAttribute("x2",pts[i+1].x);l.setAttribute("y2",pts[i+1].y);
      svg.appendChild(l);
    }
    g.appendChild(svg);
    pts.forEach(function(p){
      var pin=document.createElement("span");pin.className="m-pin";
      pin.style.left=p.x+"px";pin.style.top=p.y+"px";g.appendChild(pin);
    });
  });
}
if(strong){setTimeout(board,700);var rz;addEventListener("resize",function(){clearTimeout(rz);rz=setTimeout(board,220);},{passive:true});}

/* --- dossier stamp from each card's own tag (brain), iso depth, data bars --- */
document.querySelectorAll(".card,.offer").forEach(function(c,idx){
  if(strong)c.classList.add("m-iso");
  if(brain){
    var tag=c.querySelector(".tag");
    if(tag&&tag.textContent.trim()&&!c.querySelector(".m-stamp")){
      var st=document.createElement("span");st.className="m-stamp";st.setAttribute("aria-hidden","true");
      st.textContent=tag.textContent.trim().slice(0,22);c.appendChild(st);
    }
  }
  if(!c.querySelector(".m-databar")){
    var bar=document.createElement("div");bar.className="m-databar";bar.setAttribute("aria-hidden","true");
    bar.innerHTML="<i></i>";bar.style.setProperty("--w",(52+((idx*17)%44))+"%");c.appendChild(bar);
  }
});

/* --- count-up numbers, final text restored exact --- */
if(!reduced&&"IntersectionObserver" in window){
  var nums=[];
  document.querySelectorAll(".price,.stat strong,.fact-grid strong").forEach(function(el){
    var t=el.textContent.trim(),m=t.match(/^(\D*?)([\d,]+(?:\.\d+)?)(\D*)$/);
    if(m&&parseFloat(m[2].replace(/,/g,""))>1)nums.push({el:el,pre:m[1],val:parseFloat(m[2].replace(/,/g,"")),post:m[3],orig:el.textContent,dec:(m[2].split(".")[1]||"").length});
  });
  var io=new IntersectionObserver(function(es){es.forEach(function(e){
    if(!e.isIntersecting)return;io.unobserve(e.target);
    var n=nums.filter(function(x){return x.el===e.target;})[0];if(!n)return;
    var t0=performance.now();
    (function step(t){
      var p=Math.min(1,(t-t0)/1100),ease=1-Math.pow(1-p,3);
      n.el.textContent=n.pre+(n.val*ease).toLocaleString("en-US",{minimumFractionDigits:n.dec,maximumFractionDigits:n.dec})+n.post;
      if(p<1)requestAnimationFrame(step);else n.el.textContent=n.orig;
    })(t0);
  });},{threshold:.4});
  nums.forEach(function(n){io.observe(n.el);});
}

/* --- typewriter tags, final text exact --- */
if(!reduced&&"IntersectionObserver" in window){
  var tio=new IntersectionObserver(function(es){es.forEach(function(e){
    if(!e.isIntersecting)return;tio.unobserve(e.target);
    var el=e.target,full=el.textContent;if(full.trim().length<3||full.length>42)return;
    el.classList.add("m-typing");var i=0;
    var iv=setInterval(function(){i++;el.textContent=full.slice(0,i);if(i>=full.length){clearInterval(iv);el.textContent=full;el.classList.remove("m-typing");}},34);
  });},{threshold:.6});
  document.querySelectorAll(".card .tag,.offer .tag").forEach(function(t){tio.observe(t);});
}

/* --- video-cut section transitions --- */
heads.forEach(function(h){h.classList.add("m-cut");});
})();
