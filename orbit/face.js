// Eyes and lids share the Head skin. Only drive the complete authored set.
const lookPointer={active:false,x:0,y:0}
window.addEventListener('pointermove',e=>{
 lookPointer.active=e.isPrimary && e.pointerType!=='touch'
 lookPointer.x=e.clientX
 lookPointer.y=e.clientY
},{passive:true})
function forgetPointer(){lookPointer.active=false}
document.documentElement.addEventListener('pointerleave',forgetPointer)
window.addEventListener('blur',forgetPointer)
document.addEventListener('visibilitychange',forgetPointer)
function setUpFace(asset){
 const eyes=asset.root.getObjectByName('Eyes')
 const keys=eyes?.morphTargetDictionary
 if(!keys||!['BlinkHalf','Blink','LookLeft','LookRight','LookUp','LookDown'].every(name=>name in keys))return
 const bones=[]
 for(const [name,weight] of [['Head',.78],['Neck',.22]]){
  const bone=asset.root.getObjectByName(name)
  if(bone?.isBone)bones.push({bone,weight,base:bone.quaternion.clone()})
 }
 asset.face={keys,values:eyes.morphTargetInfluences,bones,applied:false,
  gaze:new THREE.Vector2(),turn:new THREE.Vector2(),goal:new THREE.Vector2(),
  elapsed:0,next:1.6+Math.random()*1.2,double:false,
  rotation:new THREE.Quaternion(),angles:new THREE.Euler(0,0,0,'YXZ')}
}
function setEyes(face,x,y,blink){
 const {values:v,keys:k}=face
 v[k.LookLeft]=Math.max(0,-x)
 v[k.LookRight]=Math.max(0,x)
 v[k.LookUp]=Math.max(0,y)
 v[k.LookDown]=Math.max(0,-y)
 // Crossfade through an intermediate lid so it clears the rounded cornea.
 v[k.BlinkHalf]=1-Math.abs(2*blink-1)
 v[k.Blink]=Math.max(0,2*blink-1)
}
function restoreFace(face){
 if(!face?.applied)return
 for(const {bone,base} of face.bones)bone.quaternion.copy(base)
 face.applied=false
}
function applyFace(face,blink){
 const {gaze,turn,rotation,angles}=face
 setEyes(face,gaze.x,gaze.y,blink)
 for(const {bone,base,weight} of face.bones){
  base.copy(bone.quaternion)
  angles.set(-turn.y*.118*weight,turn.x*.19*weight,-turn.x*.027*weight)
  bone.quaternion.multiply(rotation.setFromEuler(angles))
 }
 face.applied=true
}
function eyelid(t){
 if(t<0||t>=.265)return 0
 if(t<.092)return THREE.MathUtils.smoothstep(t,0,.092)
 return 1-THREE.MathUtils.smoothstep(t,.126,.265)
}
function updateFace(asset,dt,tracking,eyeHeight=.195){
 const f=asset.face
 if(!f)return
 if(!asset.action||reduce.matches){
  setEyes(f,0,0,0)
  f.gaze.set(0,0);f.turn.set(0,0)
  return
 }
 f.elapsed+=Math.min(dt,.06)
 const since=f.elapsed-f.next
 if(since>=.265){
  f.double=!f.double&&Math.random()<.11
  f.next=f.elapsed+(f.double ? .11+Math.random()*.11 : 2.55+Math.random()*3.05)
 }
 f.goal.set(0,0)
 if(lookPointer.active&&tracking){
  const rect=canvas.getBoundingClientRect()
  const front=1-THREE.MathUtils.smoothstep(1-Math.cos(asset.pivot.rotation.y-asset.front),.015,.36)
  const dx=lookPointer.x-rect.left-rect.width*.5
  const dy=rect.top+rect.height*eyeHeight-lookPointer.y
  f.goal.set(Math.tanh(dx/(innerWidth*.30)),Math.tanh(dy/(innerHeight*.31))).multiplyScalar(front)
  f.goal.clampLength(0,1)
 }
 // The eyes lead, with the neck and head catching up over several frames.
 f.gaze.lerp(f.goal,1-Math.exp(-dt/.057))
 f.turn.lerp(f.gaze,1-Math.exp(-dt/.205))
 applyFace(f,eyelid(since))
}

