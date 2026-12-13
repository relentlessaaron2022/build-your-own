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
