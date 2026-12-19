const frame=document.querySelector('#stage'), canvas=frame.querySelector('canvas')
const reduce=matchMedia('(prefers-reduced-motion: reduce)')
async function mount(){
 const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true})
 renderer.setPixelRatio(Math.min(devicePixelRatio*1.3,2))
 const world=new THREE.Scene(), camera=new THREE.OrthographicCamera(-1,1,1,-1,.01,12)
 camera.position.set(0,0,4)
 const hemi=new THREE.HemisphereLight(0xfffafe,0xffe2e1,1.58)
 world.add(hemi)
 function light(color,power,x,y,z){
  const l=new THREE.DirectionalLight(color,power)
  l.position.set(x,y,z)
  world.add(l)
  return l
 }
 light(0xfff5f0,2.19,-3,4,4)
 light(0xffd1a2,4.15,2,3,-3)
 light(0xe7f3ff,.65,3,1,3)
 const {scene:model}=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(await modelBytes(),'')
 model.traverse(o=>{
   if(!o.isMesh)return
   if(o.name==='Eyes')o.morphTargetInfluences?.fill(0)
   const m=o.material
   m.normalScale?.setScalar(.44)
   m.roughnessMap=null
   m.metalnessMap=null
   m.roughness=.74
   m.metalness=0
   if(m.map)m.map.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),8)
 })
 world.add(model)
 const initial=-.11
 let yaw=initial, goal=yaw, zoom=0, full=false, dragging=false, start=0, last=0, active=true, running=false, previous=0, dirty=true
 const draw=()=>{
   const w=frame.clientWidth,h=frame.clientHeight
   if(!w||!h)return
   if(canvas.clientWidth!==w||canvas.clientHeight!==h||dirty)renderer.setSize(w,h)
   const height=.91+zoom*.99, width=height*w/h
   const top=1.748+zoom*.055
   const x=-.035*(1-zoom)
   Object.assign(camera,{left:x-width/2,right:x+width/2,top,bottom:top-height})
   camera.updateProjectionMatrix()
   model.rotation.y=yaw
   renderer.render(world,camera)
   dirty=false
 }
 function animate(t){
   running=false
   if(!active||document.hidden)return
   const dt=Math.min(t-previous,60)
   previous=t
   let k=reduce.matches?1:1-Math.exp(-dt/(dragging?45:108))
   yaw+=(goal-yaw)*k
   zoom+=(Number(full)-zoom)*k
   if(Math.abs(goal-yaw)<.0005)yaw=goal
   if(Math.abs(Number(full)-zoom)<.001)zoom=Number(full)
   draw()
   if(yaw!==goal||zoom!==Number(full))wake()
 }
 function wake(){if(!running){running=true;requestAnimationFrame(animate)}}
 new ResizeObserver(()=>{dirty=true;wake()}).observe(frame)
 new IntersectionObserver(([entry])=>{active=entry.isIntersecting;if(active)wake()}).observe(frame)
 document.addEventListener('visibilitychange',wake)
 canvas.addEventListener('pointerdown',e=>{
    if(!e.isPrimary||e.button!==0)return
    start=e.clientX
    last=goal
    dragging=true
    canvas.setPointerCapture(e.pointerId)
 })
 canvas.addEventListener('pointermove',e=>{
    if(!e.isPrimary||!dragging)return
    goal=last+(e.clientX-start)*6/frame.clientWidth
    wake()
 })
 canvas.addEventListener('lostpointercapture',()=>dragging=false)
 const reset=()=>{goal=initial+2*Math.PI*Math.round((yaw-initial)/(2*Math.PI));wake()}
 canvas.onkeydown=e=>{
   if(e.key==='ArrowRight'||e.key==='ArrowLeft'){goal+=e.key==='ArrowRight'?.4:-.4;wake();e.preventDefault()}
   if(e.key==='Home')reset()
 }
 frame.querySelector('#reset').onclick=reset
 frame.querySelector('#zoom').onclick=e=>{
   full=!full
   frame.classList.toggle('full',full)
   e.currentTarget.querySelector('use').setAttribute('href',full?'#collapse':'#expand')
   e.currentTarget.setAttribute('aria-pressed',String(full))
   e.currentTarget.title=full?'切换半身':'查看全身'
   e.currentTarget.setAttribute('aria-label',e.currentTarget.title)
   wake()
 }
 draw()
 frame.classList.add('ready')
 canvas.addEventListener('webglcontextlost',()=>frame.classList.remove('ready'))
 canvas.addEventListener('webglcontextrestored',()=>{frame.classList.add('ready');dirty=true;wake()})
}
mount().catch(err=>console.warn('使用静态肖像',err))
