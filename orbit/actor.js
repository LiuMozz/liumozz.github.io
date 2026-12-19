// Keep model-local coordinates and tracks intact; normalize the containing group.
const figure=$('#figure'), canvas=$('#person'), statusText=$('#status')
const chooser=$('#file'), clipList=$('#clip')
const world=new THREE.Scene(), camera=new THREE.OrthographicCamera(-.95,.95,1.803,-.097,.01,30)
camera.position.z=6
world.add(new THREE.HemisphereLight(0xfffafe,0xffe2e1,1.58))
function light(color,power,x,y,z){
 const lamp=new THREE.DirectionalLight(color,power)
 lamp.position.set(x,y,z)
 world.add(lamp)
}
light(0xfff5f0,2.19,-3,4,4)
light(0xffd1a2,4.15,2,3,-3)
light(0xe7f3ff,.65,3,1,3)
let renderer, current=null, serial=0, raf=0, lastFrame=0
// Test the rendered mesh only on press. Keep the transparent part of the canvas
// available for navigation, and never take a press away from an icon.
const pickRay=new THREE.Raycaster(), cursor=new THREE.Vector2()
const rays=$('.hello'), contact=$('.feet')
function hitActor(e){
 if(!current||!figure.classList.contains('ready')||e.target.closest('a,button'))return false
 const box=canvas.getBoundingClientRect()
 if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)return false
 current.pivot.updateMatrixWorld(true)
 const offsets=e.pointerType==='touch'?[[0,0],[-5,0],[5,0],[0,-5],[0,5]]:[[0,0]]
 for(const [u,v] of offsets){
   cursor.set(2*(e.clientX+u-box.left)/box.width-1,1-2*(e.clientY+v-box.top)/box.height)
   pickRay.setFromCamera(cursor,camera)
   if(pickRay.intersectObject(current.pivot,true).length)return true
 }
 return false
}
function turnTo(angle){
 current.target=angle
 schedule()
}
function faceFront(){
 if(current)turnTo(current.front+Math.round((current.pivot.rotation.y-current.front)/TAU)*TAU)
}
function updatePose(dt){
 const pivot=current.pivot
 const diff=current.target-pivot.rotation.y
 const grabbed=pointer?.actor
 const amount=reduce.matches?1:1-Math.exp(-dt/(grabbed ? .033 : .094))
 pivot.rotation.y+=diff*amount
 if(Math.abs(current.target-pivot.rotation.y)<.0006)pivot.rotation.y=current.target
 else schedule()
 const offset=pivot.rotation.y-current.front
 const away=Math.abs(Math.atan2(Math.sin(offset),Math.cos(offset)))
 rays.toggleAttribute('hidden',!current.original||away>.17)
 contact.style.transform='scaleX('+(1-.24*Math.sin(offset)**2)+')'
}
stage.addEventListener('dblclick',e=>{if(hitActor(e)){clearTimeout(tapTimer);tapTimer=0;faceFront()}})
canvas.addEventListener('keydown',e=>{
 if(!current||dialog.open)return
 if(e.key==='Enter'||e.code==='Space')greet()
 else if(e.key==='Home')faceFront()
 else if(e.key==='ArrowLeft'||e.key==='ArrowRight')turnTo(current.target+(e.key==='ArrowRight'?1:-1)*Math.PI/6)
 else return
 e.stopPropagation();e.preventDefault()
})
// Additive Wave is authored from the neutral pose. Only use that contract
// for our own asset. Imported GLBs keep their original clips and blend modes.
let greetingTimer, tapTimer
function setUpGreeting(asset){
 clearTimeout(greetingTimer);clearTimeout(tapTimer);tapTimer=0
 const source=asset.clips.find(clip=>clip.name==='Wave')
 if(!asset.original||!source)return
 const overlay=THREE.AnimationUtils.makeClipAdditive(source.clone(),0,source,30)
 asset.greeting=asset.mixer.clipAction(overlay).setLoop(THREE.LoopOnce,1)
 asset.fingers=asset.root.getObjectByName('FingersR')
 asset.mixer.addEventListener('finished',event=>{
   if(event.action===asset.greeting)asset.greetingDone=true
 })
}
function greet(){
 clearTimeout(greetingTimer)
 if(!current?.greeting||dialog.open||document.hidden||current.greeting.isRunning())return
 if(current.action?.getClip().name==='Wave'){current.action.reset().play();schedule();return}
 current.greetingDone=false
 current.greeting.reset().setEffectiveWeight(1).play()
 figure.classList.add('greeting')
 schedule()
}
function tapActor(){
 if(tapTimer){clearTimeout(tapTimer);tapTimer=0;faceFront();return}
 tapTimer=setTimeout(()=>{tapTimer=0;greet()},235)
}
function poseAccent(){
 if(!current.fingers||rays.hasAttribute('hidden'))return
 const v=current.fingers.getWorldPosition(new THREE.Vector3()).project(camera)
 rays.style.left=((v.x+1)*50-6.9)+'%'
 rays.style.top=((1-v.y)*50-11)+'%'
}
function schedule(){if(!raf&&!document.hidden)raf=requestAnimationFrame(draw)}
function draw(t){
 raf=0
 if(!renderer||!current||document.hidden)return
 const dt=lastFrame?Math.min((t-lastFrame)/1000,.14):0
 restoreFace(current.face)
 updatePose(Math.min(Math.max(dt,.008),.08))
 if(current.action||current.greeting?.isRunning()){
   current.mixer.update(dt)
   if(current.greetingDone){
    current.greeting.stop();current.greetingDone=false;figure.classList.remove('greeting')
   }
   schedule()
 }
 updateFace(current,dt)
 lastFrame=t
 renderer.render(world,camera)
 poseAccent()
 figure.classList.add('ready')
 if(canvas.tabIndex!==0)canvas.tabIndex=0
}
function resizeModel(){
 if(!renderer)return
 renderer.setPixelRatio(Math.min(devicePixelRatio*1.4,2))
 renderer.setSize(figure.clientWidth,figure.clientHeight,false)
 schedule()
}
function makeRenderer(){
 if(renderer)return
 renderer=new THREE.WebGLRenderer({canvas,alpha:true,antialias:true})
 resizeModel()
 new ResizeObserver(resizeModel).observe(figure)
}
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();figure.classList.remove('ready');canvas.tabIndex=-1})
canvas.addEventListener('webglcontextrestored',schedule)
document.addEventListener('visibilitychange',()=>{lastFrame=0;schedule()})
function release(asset){
 if(!asset)return
 asset.mixer.stopAllAction()
 asset.mixer.uncacheRoot(asset.root)
 world.remove(asset.pivot)
 const used=new Set()
 asset.root.traverse(obj=>{
  if(obj.geometry)used.add(obj.geometry)
  if(obj.skeleton)used.add(obj.skeleton)
  for(const m of [obj.material].flat().filter(Boolean)){
   used.add(m)
   for(const texture of Object.values(m))if(texture?.isTexture)used.add(texture)
  }
 })
 for(const thing of used){thing.dispose();if(thing.isTexture)thing.image?.close?.()}
}
function playClip(index){
 if(!current)return
 clearTimeout(greetingTimer);clearTimeout(tapTimer);tapTimer=0
 figure.classList.remove('greeting')
 restoreFace(current.face)
 current.mixer.stopAllAction()
 current.action=index>=0?current.mixer.clipAction(current.clips[index]).reset().play():null
 clipList.value=String(index);lastFrame=0;schedule()
}
clipList.addEventListener('change',()=>playClip(Number(clipList.value)))
async function install(file){
 const ticket=++serial
 statusText.textContent='正在载入人物…'
 try{
   makeRenderer()
   let buffer
   if(file){
    if(!/\.glb$/i.test(file.name))throw Error('请选择 .glb 文件。')
    buffer=await file.arrayBuffer()
   }else buffer=await modelBytes()
   const manager=new THREE.LoadingManager()
   manager.setURLModifier(path=>{
    if(!/^(blob:|data:)/i.test(path))throw Error('请将外部资源打包进 GLB。')
    return path
   })
   const {scene:root,animations:clips}=await new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder).parseAsync(buffer,'')
   const pivot=new THREE.Group(), holder=new THREE.Group()
   holder.add(root);pivot.add(holder)
   const asset={root,pivot,clips,mixer:new THREE.AnimationMixer(root),action:null}
   if(ticket!==serial){release(asset);return}
   const bounds=new THREE.Box3().setFromObject(root,true)
   const height=bounds.max.y-bounds.min.y
   if(!Number.isFinite(height)||height<=0){release(asset);throw Error('没有找到有效的可见模型。')}
   // The prepared figure is already centered on its feet; others use their bounding box.
   const original=!file&&cfg.nativeRig
   const center=bounds.getCenter(new THREE.Vector3())
   holder.position.set(original?0:-center.x,-bounds.min.y,original?0:-center.z)
   pivot.scale.setScalar(1.7/height)
   pivot.rotation.y=THREE.MathUtils.degToRad(file?0:cfg.frontDegrees)
   asset.original=original;asset.target=asset.front=pivot.rotation.y
   root.traverse(obj=>{
    if(!obj.isMesh)return
    for(const mat of [obj.material].flat().filter(Boolean)){
     if(original){
      mat.normalScale?.setScalar(.44);mat.roughnessMap=null;mat.metalnessMap=null
      mat.roughness=.74;mat.metalness=0
     }
     if(mat.map)mat.map.anisotropy=Math.min(renderer.capabilities.getMaxAnisotropy(),8)
    }
   })
   release(current)
   current=asset;world.add(pivot)
   setUpGreeting(asset)
   setUpFace(asset)
   const names=clips.map(c=>c.name.toLowerCase())
   const idle=cfg.idleClips.map(key=>names.findIndex(n=>n===key.toLowerCase()||n.endsWith('|'+key.toLowerCase()))).find(idx=>idx>=0)
   clipList.replaceChildren(new Option('静止姿势','-1'))
   clips.forEach((c,i)=>clipList.add(new Option((original&&({Idle:'自然呼吸 · Idle',Wave:'挥手预览 · Wave'})[c.name])||c.name||'动作 '+(i+1),String(i))))
   $('#clips').hidden=!clips.length
   $('#name').textContent=file?.name||cfg.model.split('/').pop()
   rays.toggleAttribute('hidden',!original)
   statusText.textContent=clips.length?'已识别 '+clips.length+' 段动画，可选择播放。':'当前模型没有内置动画。'
   playClip(reduce.matches?-1:(idle??(clips.length?0:-1)))
   figure.dataset.clips=clips.length
   if(asset.greeting&&!reduce.matches&&!file&&!dialog.open)greetingTimer=setTimeout(greet,480)
 }catch(err){
   if(ticket!==serial)return
   statusText.textContent=!renderer?'设备无法启用 WebGL 2，已使用静态肖像。':'载入失败。请使用内嵌贴图且未压缩或使用 Meshopt 压缩的 GLB。'+(current?'已保留原模型。':'')
   console.warn(err.message)
 }
}
reduce.addEventListener('change',()=>{if(current?.original)playClip(reduce.matches?-1:current.clips.findIndex(c=>c.name==='Idle'))})
$('#choose').onclick=()=>dialog.showModal()
$('#dismiss').onclick=()=>dialog.close()
$('#restore').onclick=()=>install()
$('#load').onclick=()=>chooser.click()
chooser.onchange=()=>{if(chooser.files[0])install(chooser.files[0]);chooser.value=''}
document.addEventListener('dragover',e=>{if(e.dataTransfer.types.includes('Files'))e.preventDefault()})
document.addEventListener('drop',e=>{
 if(!e.dataTransfer.files.length)return
 e.preventDefault()
 if(!dialog.open)dialog.showModal()
 install(e.dataTransfer.files[0])
})
install()

