// Optional Chrome smoke test for the bundled rig, using the local file preview.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const url=require('node:url').pathToFileURL(require('node:path').resolve(__dirname,'../index.html')).href
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
 try{
  const page=await browser.newPage({offline:true,viewport:{width:1187,height:1261},reducedMotion:'no-preference'})
  page.setDefaultTimeout(15000)
  const errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  await page.goto(url)
  await page.waitForSelector('#stage.ready')
  await page.evaluate(()=>{
   const proto=Studio3D.THREE.AnimationMixer.prototype,update=proto.update
   proto.update=function(dt){
    const root=this.getRoot(),eye=root.getObjectByName('Eyes')
    window.rig={eye,head:root.getObjectByName('Head'),hand:root.getObjectByName('FingersR'),pivot:root.parent}
    return update.call(this,dt)
   }
  })
  await page.waitForSelector('#stage.greeting')
  await page.waitForFunction(()=>window.rig)
  const hand=await page.evaluate(()=>rig.hand.matrixWorld.elements[12])
  await page.waitForFunction(x=>Math.abs(rig.hand.matrixWorld.elements[12]-x)>.025,hand)
  await page.mouse.move(20,155)
  await page.waitForFunction(()=>rig.eye.morphTargetInfluences[rig.eye.morphTargetDictionary.LookLeft]>.45)
  const head=await page.evaluate(()=>rig.head.quaternion.y)
  await page.mouse.move(1170,500)
  await page.waitForFunction(y=>rig.eye.morphTargetInfluences[rig.eye.morphTargetDictionary.LookRight]>.35&&Math.abs(rig.head.quaternion.y-y)>.035,head)
  await page.waitForFunction(()=>rig.eye.morphTargetInfluences[rig.eye.morphTargetDictionary.Blink]>.35)
  await page.waitForSelector('#stage:not(.greeting)')
  const canvas=page.locator('#stage canvas')
  await canvas.click()
  await page.waitForSelector('#stage.greeting')
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.waitForSelector('#stage:not(.greeting)')
  const box=await canvas.boundingBox(),x=box.x+box.width*.5,y=box.y+box.height*.45
  await page.mouse.move(x,y)
  await page.mouse.down()
  await page.mouse.move(x+80,y,{steps:5})
  await page.mouse.up()
  await page.waitForFunction(()=>rig.pivot.rotation.y>.35)
  assert.equal(await page.locator('#stage.greeting').count(),0)
  await page.click('#reset')
  await page.waitForFunction(()=>Math.abs(rig.pivot.rotation.y)<.15)
  await page.click('#zoom')
  await page.waitForSelector('#stage.full')
  assert.deepEqual(errors,[])
  console.log('PASS classic: wave, eyes, head, blink, click, reduced motion, rotation, reset and zoom')
 }finally{await browser.close()}
})()

