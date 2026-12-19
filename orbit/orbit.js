const $=s=>document.querySelector(s)
const stage=$('#stage'), modules=$('#modules'), dialog=$('dialog')
const reduce=matchMedia('(prefers-reduced-motion: reduce)')
const TAU=2*Math.PI, step=TAU/cfg.links.length
const useIcon=(el,name)=>el.querySelector('use').setAttribute('href','#'+name)
$('#standard').href=cfg.classic
const clock=new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'})
function tick(){$('time').textContent=clock.format(new Date())}
tick(); setInterval(tick,1000)
function theme(on){
 document.documentElement.classList.toggle('dark',on)
 useIcon($('#theme'),on?'sun':'moon')
 $('#theme').setAttribute('aria-pressed',String(on))
}
try{theme(localStorage.getItem('white-preview-theme')==='dark')}catch{}
$('#theme').onclick=()=>{
 const on=!document.documentElement.classList.contains('dark')
 theme(on)
 try{localStorage.setItem('white-preview-theme',on?'dark':'light')}catch{}
}
let seed=208
function random(){seed=Math.imul(seed,16807)>>>0;return seed/4294967296}
for(let i=0;i<78;i++){
 const el=document.createElement('i'),d=(i%9===0?6:1)+random()*3
 el.style.cssText='left:'+100*random()+'%;top:'+100*random()+'%;width:'+d+'px;height:'+d+'px;animation-delay:-'+random()*10+'s'
 $('#dust').append(el)
}
document.querySelectorAll('.ring').forEach(el=>el.append(document.createElement('div')))
const beads=Array.from({length:10},(_,n)=>{
 const el=document.createElement('i')
 el.className='bead'+(n%2?' amber':'')
 stage.append(el)
 return el
})
const buttons=cfg.links.map((link,i)=>{
 const a=document.createElement('a')
 a.href=link.url
 a.className='module'
 a.draggable=false
 a.style.setProperty('--tilt',link.tilt+'deg')
 a.innerHTML='<img alt="" draggable="false"><span><svg aria-hidden="true"><use href="#upRight"/></svg></span>'
 a.firstChild.src=link.art
 a.lastChild.prepend(document.createTextNode(link.title))
 a.addEventListener('focus',()=>{
   if(!a.matches(':focus-visible'))return
   if(behindCenter(i))snapTo(1-i,0)
   focusHold=true
 })
 a.addEventListener('blur',()=>{focusHold=false})
 modules.append(a)
 return a
})
// Today and the six preceding calendar days in Hangzhou, including across midnight.
const dayMs=86400000
function updateBadges(){
 const now=Date.now()+8*3600000
 const today=Math.floor(now/dayMs)
 buttons.forEach((button,i)=>{
  const {dates,title}=cfg.links[i]
  const count=dates.filter(date=>{
   const age=today-Date.parse(date)/dayMs
   return age>=0&&age<7
  }).length
  button.querySelector('.updates')?.remove()
  button.removeAttribute('aria-label')
  button.removeAttribute('title')
  if(!count)return
  const badge=document.createElement('b')
  badge.className='updates'
  badge.setAttribute('aria-hidden','true')
  badge.textContent=String(count)
  button.insertBefore(badge,button.lastChild)
  button.title='近 7 天更新 '+count+' 条'
  button.setAttribute('aria-label',title+'，'+button.title)
 })
 clearTimeout(updateBadges.timer)
 updateBadges.timer=setTimeout(updateBadges,dayMs-now%dayMs+100)
}
updateBadges()
document.addEventListener('visibilitychange',()=>{if(!document.hidden)updateBadges()})
let playing=!reduce.matches, phase=0, tween=null, elapsed=0, idle=0, prevTime=0
let spread=0, pointer=null, hovering=null, focusHold=false, ignoreClick=false, rx=0,ry=0,small=false
function angle(i){return (phase+i-.5)*step}
function behindCenter(i){return Math.cos(angle(i))<0&&Math.abs(Math.sin(angle(i)))<.35}
function project(theta){
 // Equal angular steps on a horizontal XZ circle. Compress Z vertically for the front view.
 const arc=theta+spread*Math.sin(2*theta)
 const x=Math.sin(arc),z=Math.cos(arc)
 return [rx*x,ry*z,z]
}
function position(){
 buttons.forEach((el,i)=>{
  const [x,y,z]=project(angle(i))
  const scale=1+z*(small?.123:.19)
  const hoverHeight=reduce.matches||!playing?0:Math.sin(elapsed*1.57+i*1.9)*Math.min(4,ry*.025)
  el.style.transform='translate(-50%,-50%) translate3d('+x.toFixed(2)+'px,'+(y+hoverHeight).toFixed(2)+'px,0) scale('+scale.toFixed(4)+')'
  el.style.zIndex=z>=-.36?String(20+Math.round(8*z)):String(8+Math.round(z*4))
  // Hide only the click target behind the figure, maintaining keyboard access.
  const hidden=behindCenter(i)

  el.style.pointerEvents=hidden?'none':'auto'
  el.lastChild.style.pointerEvents=hidden?'none':'auto'
 })
 beads.forEach((el,i)=>{
  const [x,y,z]=project(i*TAU/beads.length+phase*step*.25+elapsed*.081+.17)
  const k=i%2?1.067:1
  el.style.zIndex=z>0?'16':'3'
  el.style.transform='translate(-50%,-50%) translate('+x*k+'px,'+y*(i%2?1.105:1)+'px) scale('+(1+z*.35)+')'
 })
}
function size(){
 const ring=getComputedStyle($('.ring.back'),'::before')
 rx=parseFloat(ring.width)/2
 ry=parseFloat(ring.height)/2
 small=innerWidth<=720&&innerHeight>innerWidth
 spread=small?.265:innerWidth<=innerHeight*1.2?.14:0
 position()
}
new ResizeObserver(size).observe(stage)
size()
function snapTo(goal,duration=.65){
 idle=0
 if(reduce.matches||!duration||Math.abs(goal-phase)<.001){
  phase=goal;tween=null;position()
 }else tween={from:phase,to:goal,duration,time:0}
}
function stepBy(delta){
 hovering=null;focusHold=false
 const start=tween?tween.to:Math.round(phase)
 snapTo(start+delta)
}
function toggle(){
 playing=!playing;idle=0;hovering=null;focusHold=false
 if(!playing&&tween)snapTo(Math.round(phase),.28)
}
reduce.addEventListener('change',()=>{if(reduce.matches&&playing)toggle()})
window.addEventListener('keydown',e=>{
 if(dialog.open||pointer||e.altKey||e.ctrlKey||e.metaKey)return
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){stepBy(e.key==='ArrowLeft'?-1:1);e.preventDefault()}
 if(e.code==='Space'&&e.target===document.body){toggle();e.preventDefault()}
})
stage.addEventListener('pointermove',e=>{
 if(!pointer){
  if(e.pointerType==='mouse'&&e.isTrusted)hovering=e.target.closest('.module')
  return
 }
 if(e.pointerId!==pointer.id)return
 const dx=e.clientX-pointer.x
 if(!pointer.moved&&Math.abs(dx)>(pointer.actor?2:5)){
  stage.setPointerCapture(e.pointerId)
  stage.classList.add('grabbing')
  pointer.moved=true
  ignoreClick=true
 }
 if(pointer.moved){
   if(pointer.actor){turnTo(pointer.yaw+dx*TAU/(figure.clientWidth*.8));return}
   phase=pointer.phase+dx/(rx*.79)
   position()
 }
})
stage.addEventListener('pointerleave',()=>{hovering=null})
stage.addEventListener('pointerdown',e=>{
 if(!e.isPrimary||e.button!==0||pointer)return
 ignoreClick=false;hovering=null
 const actor=hitActor(e)
 pointer={x:e.clientX,y:e.clientY,time:e.timeStamp,id:e.pointerId,phase,moved:false,actor,yaw:actor?current.pivot.rotation.y:0}
 if(actor)stage.setPointerCapture(e.pointerId)
})
function up(e){
 if(!pointer||e.pointerId!==pointer.id)return
 if(pointer.actor&&!pointer.moved&&e.type==='pointerup'&&Math.abs(e.clientY-pointer.y)<9&&e.timeStamp-pointer.time<500)tapActor()
 if(pointer.moved&&!pointer.actor)snapTo(Math.round(phase),.38)
 pointer=null;idle=0
 stage.classList.remove('grabbing')
}
window.addEventListener('pointerup',up)
window.addEventListener('pointercancel',up)
stage.addEventListener('lostpointercapture',up)
window.addEventListener('blur',()=>{if(pointer)up({pointerId:pointer.id})})
stage.addEventListener('click',e=>{
 if(ignoreClick&&e.detail){e.preventDefault();ignoreClick=false}
},true)
document.addEventListener('visibilitychange',()=>{prevTime=0})
function spin(now){
 const dt=prevTime?Math.min((now-prevTime)/1000,.08):0
 prevTime=now
 if(!document.hidden&&!pointer&&!dialog.open){
  if(tween){
   const t=Math.min(1,(tween.time+=dt)/tween.duration)
   phase=tween.from+(tween.to-tween.from)*(t*t*t*(10+t*(-15+6*t)))
   if(t===1){phase=tween.to;tween=null;idle=0}
   position()
  }else if(playing&&!hovering&&!focusHold){
   elapsed+=dt;idle+=dt
   if(idle>=cfg.stepSeconds-cfg.transitionSeconds)snapTo(Math.round(phase)+1,cfg.transitionSeconds)
   position()
  }
 }
 requestAnimationFrame(spin)
}
requestAnimationFrame(spin)

