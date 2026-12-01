/* فرق الصورتين — مؤثرات وموسيقى مبنية بالـ Web Audio API (بدون ملفات صوتية وبدون حقوق خارجية) */
(function(){
'use strict';
let ctx=null,master,music,sfx;
let musicOn=false,musicTimer=null,urgent=false,step=0,nextT=0,active=[],lastScene='';
let mv=.45,sv=.8,mm=false,sm=false;
try{
 mv=parseFloat(localStorage.getItem('farqMv'));if(isNaN(mv)||mv<0||mv>1)mv=.45;
 sv=parseFloat(localStorage.getItem('farqSv'));if(isNaN(sv)||sv<0||sv>1)sv=.8;
 mm=localStorage.getItem('farqMm')==='1';sm=localStorage.getItem('farqSm')==='1';
}catch(e){}
function ensure(){var AC=window.AudioContext||window.webkitAudioContext;if(!AC)return null;
 if(!ctx){ctx=new AC();master=ctx.createGain();master.gain.value=1;master.connect(ctx.destination);
  music=ctx.createGain();music.connect(master);sfx=ctx.createGain();sfx.connect(master);apply();}
 if(ctx.state==='suspended')ctx.resume();return ctx;}
function apply(){if(!ctx)return;music.gain.value=mm?0:mv;sfx.gain.value=sm?0:sv;}
function save(){try{localStorage.setItem('farqMv',String(mv));localStorage.setItem('farqSv',String(sv));localStorage.setItem('farqMm',mm?'1':'0');localStorage.setItem('farqSm',sm?'1':'0');}catch(e){}}
function reg(o){active.push(o);if(active.length>32)active=active.slice(-16);return o;}
function kill(){active.forEach(function(o){try{o.stop();}catch(e){}});active=[];}
function tone(dest,f0,f1,t0,dur,type,vol,keep){var o=ctx.createOscillator(),g=ctx.createGain();
 o.type=type;o.frequency.setValueAtTime(Math.max(20,f0),t0);
 if(f1&&Math.abs(f1-f0)>.01)o.frequency.exponentialRampToValueAtTime(Math.max(20,f1),t0+dur);
 g.gain.setValueAtTime(.0001,t0);g.gain.exponentialRampToValueAtTime(vol,t0+.02);g.gain.exponentialRampToValueAtTime(.0001,t0+dur);
 o.connect(g);g.connect(dest);o.start(t0);o.stop(t0+dur+.05);if(!keep)reg(o);return o;}
function noise(dest,t0,dur,vol,keep){var n=ctx.createBufferSource(),b=ctx.createBuffer(1,Math.max(1,(ctx.sampleRate*dur)|0),ctx.sampleRate),d=b.getChannelData(0),i;
 for(i=0;i<d.length;i++)d[i]=(Math.random()*2-1)*(1-i/d.length);
 n.buffer=b;var g=ctx.createGain();g.gain.value=vol;n.connect(g);g.connect(dest);n.start(t0);if(!keep)reg(n);return n;}
/* موسيقى خلفية حماسية مبنية مسبقًا: باص + إيقاع + لحن بسيط — تزداد سرعة عند اقتراب انتهاء الوقت */
function schedule(){if(!musicOn)return;var bpm=urgent?140:106,spb=60/bpm/2;
 while(nextT<ctx.currentTime+.4){var s=step%16,bass=[55,55,65.4,49][(step>>2)%4];
  if(s%4===0)tone(music,bass,bass,nextT,.24,'triangle',.5,true);
  if(s%4===2)noise(music,nextT,.05,urgent?.3:.15,true);
  if(s%8===4)noise(music,nextT,.13,.2,true);
  if(s%2===0)tone(music,220*Math.pow(2,[0,3,7,10][(step>>2)%4]/12)*(urgent?1.335:1),0,nextT,.11,'square',.05,true);
  nextT+=spb;step++;}}
function startMusic(){if(!ensure()||musicOn)return;musicOn=true;step=0;nextT=ctx.currentTime+.08;musicTimer=setInterval(schedule,120);}
function stopMusic(){musicOn=false;if(musicTimer){clearInterval(musicTimer);musicTimer=null;}}
function scene(s){if(s===lastScene){if(s==='play')apply();return;}lastScene=s;if(!ensure())return;
 if(s==='play'){urgent=false;apply();startMusic();}
 else if(s==='pause'){music.gain.value=mm?0:mv*.12;}
 else{stopMusic();apply();}}
function found(){if(!ensure())return;kill();var t=ctx.currentTime;
 [[523,0],[784,.09],[1046,.18]].forEach(function(x){tone(sfx,x[0],x[0],t+x[1],.15,'triangle',.5);});}
function win(){if(!ensure())return;kill();var t=ctx.currentTime;
 [[392,0,.15],[523,.15,.15],[659,.3,.15],[784,.45,.32]].forEach(function(x){tone(sfx,x[0],x[0],t+x[1],x[2],'triangle',.55);});}
function lose(){if(!ensure())return;kill();var t=ctx.currentTime;
 [[311,0,.2],[262,.2,.2],[208,.4,.36]].forEach(function(x){tone(sfx,x[0],x[0]*.96,t+x[1],x[2],'sawtooth',.22);});}
function matchWin(){if(!ensure())return;kill();var t=ctx.currentTime;
 [523,659,784,1046,784,1046,1319].forEach(function(f,i){tone(sfx,f,f,t+i*.13,.24,'triangle',.5);});noise(sfx,t+.95,.5,.22);}
function matchLose(){if(!ensure())return;kill();var t=ctx.currentTime;
 [392,330,262,208].forEach(function(f,i){tone(sfx,f,f*.96,t+i*.24,.3,'sine',.32);});}
function count(){if(!ensure())return;kill();tone(sfx,880,880,ctx.currentTime,.1,'square',.3);}
function urgentBeep(){if(!ensure())return;kill();urgent=true;tone(sfx,1250,950,ctx.currentTime,.09,'square',.22);}
function transition(){if(!ensure())return;kill();tone(sfx,440,660,ctx.currentTime,.2,'sine',.3);}
function panel(btn,box){if(!btn||!box)return;
 box.innerHTML='<b style="color:#ff9f43"> إعدادات الصوت</b>'+
 '<label style="display:flex;justify-content:space-between;gap:.5rem;align-items:center;margin:.4rem 0">موسيقى <span><input data-k="mv" type="range" min="0" max="1" step="0.05" style="width:6.5rem"> <input data-k="mm" type="checkbox"> كتم</span></label>'+
 '<label style="display:flex;justify-content:space-between;gap:.5rem;align-items:center">مؤثرات <span><input data-k="sv" type="range" min="0" max="1" step="0.05" style="width:6.5rem"> <input data-k="sm" type="checkbox"> كتم</span></label>';
 Array.prototype.forEach.call(box.querySelectorAll('input'),function(inp){var k=inp.dataset.k;
  if(inp.type==='range'){inp.value=String(k==='mv'?mv:sv);
   inp.oninput=function(){if(k==='mv')mv=+inp.value;else sv=+inp.value;apply();save();};}
  else{inp.checked=(k==='mm'?mm:sm);
   inp.onchange=function(){if(k==='mm')mm=inp.checked;else sm=inp.checked;apply();save();};}});
 btn.onclick=function(){box.hidden=!box.hidden;};}
window.FarqAudio={scene:scene,found:found,win:win,lose:lose,matchWin:matchWin,matchLose:matchLose,count:count,urgent:urgentBeep,transition:transition,panel:panel};
/* فك قفل الصوت على أول لمسة (مطلوب لمتصفحات الجوال) */
['pointerdown','touchstart','keydown'].forEach(function(ev){window.addEventListener(ev,function once(){ensure();window.removeEventListener(ev,once);},{once:true,passive:true});});
})();
