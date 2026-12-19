// Shared GLB actions. Wave is additive only for the bundled rig.
function idleIndex(clips){
   const names=clips.map(c=>c.name.toLowerCase())
   return cfg.idleClips.map(key=>names.findIndex(n=>n===key.toLowerCase()||n.endsWith('|'+key.toLowerCase()))).find(idx=>idx>=0)
}
function prepareWave(asset){
 const source=asset.clips.find(clip=>clip.name==='Wave')
 if(!asset.original||!source)return
 const overlay=THREE.AnimationUtils.makeClipAdditive(source.clone(),0,source,30)
 asset.greeting=asset.mixer.clipAction(overlay).setLoop(THREE.LoopOnce,1)
 asset.fingers=asset.root.getObjectByName('FingersR')
 asset.mixer.addEventListener('finished',event=>{
   if(event.action===asset.greeting)asset.greetingDone=true
 })
}
