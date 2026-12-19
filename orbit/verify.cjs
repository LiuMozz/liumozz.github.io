require('node:fs').mkdirSync(__dirname+'/preview',{recursive:true})
const {chromium}=require('playwright'),assert=require('node:assert/strict')
const config=require('./config.json')
const url=require('node:url').pathToFileURL(require('node:path').resolve(__dirname,'../orbit.html')).href
// A minimal skinned triangle: one joint with translation keyframes and two clips.
function skin(){
 const bytes=[],views=[],accessors=[]
 function add(data,type,count,meta={}){
  const b=Buffer.from(data.buffer)
  views.push({buffer:0,byteOffset:bytes.length,byteLength:b.length})
  bytes.push(...b)
  return accessors.push({bufferView:views.length-1,componentType:data instanceof Uint16Array?5123:5126,type,count,...meta})-1
 }
 const attrs={
  POSITION:add(new Float32Array([-.2,0,0,.2,0,0,0,1,0]),'VEC3',3,{min:[-.2,0,0],max:[.2,1,0]}),
  WEIGHTS_0:add(new Float32Array([1,0,0,0,1,0,0,0,1,0,0,0]),'VEC4',3),
  JOINTS_0:add(new Uint16Array(12),'VEC4',3)
 }
 const input=add(new Float32Array([0,1,2]),'SCALAR',3,{min:[0],max:[2]})
 const output=add(new Float32Array([0,0,0,.22,0,0,0,0,0]),'VEC3',3)
 const animations=['Wave','Idle'].map(name=>({name,samplers:[{input,output}],channels:[{sampler:0,target:{node:1,path:'translation'}}]}))
 const json={asset:{version:'2.0'},scenes:[{nodes:[0,1]}],scene:0,skins:[{joints:[1]}],nodes:[{skin:0,mesh:0},{name:'joint'}],meshes:[{primitives:[{attributes:attrs}]}],animations,accessors,bufferViews:views,buffers:[{byteLength:bytes.length}]}
 let str=JSON.stringify(json)
 while(str.length%4)str+=' '
 const header=Buffer.from(new Uint32Array([0x46546c67,2,28+str.length+bytes.length,str.length,0x4e4f534a]).buffer)
 return Buffer.concat([header,Buffer.from(str),Buffer.from(new Uint32Array([bytes.length,0x004e4942]).buffer),Buffer.from(bytes)])
}
;(async()=>{
 const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
 try{
 const p=await b.newPage({offline:true,viewport:{width:1440,height:900},reducedMotion:'reduce'})
 p.setDefaultTimeout(5200)
 let issues=[]
 p.on('pageerror',e=>issues.push(e.message))
 p.on('requestfailed',r=>{if(r.url().startsWith('file:')&&!r.failure()?.errorText.includes('ABORTED'))issues.push(r.url().slice(0,200))})
 await p.goto(url)
 const ready=()=>p.waitForSelector('#figure.ready')
 await ready()
 for(const {path,title} of config.links){
  const a=p.getByRole('link',{name:title})
  await a.click()
  await p.waitForURL('**/'+path+'/index.html',{waitUntil:'domcontentloaded'})
  assert.ok(await p.locator('body').innerText())
  console.log(path,await p.title())
  await p.getByRole('link',{name:'展示首页'}).first().click()
  await ready()
 }
 const first=p.locator('.module').first()
 const x=async()=>Math.round((await first.boundingBox()).x)
 const x0=await x()
 // The torso and the transparent margin of the same canvas use separate gestures.
 const pose=()=>p.locator('#person').screenshot({animations:'disabled'})
 const home=await pose()
 await p.mouse.move(720,406)
 await p.mouse.down()
 await p.mouse.move(841,406,{steps:7})
 await p.mouse.up()
 await p.waitForSelector('.hello[hidden]',{state:'attached'})
 await p.waitForTimeout(180)
 assert.equal(await x(),x0,'dragging the figure must not spin the links')
 const profile=await pose()
 assert.ok(!home.equals(profile),'drag did not turn the avatar')
 await p.screenshot({path:__dirname+'/preview/turn.png'})
 await p.mouse.dblclick(720,406)
 await p.waitForSelector('.hello:not([hidden])')
 await p.waitForTimeout(150)
 await p.focus('#person');await p.keyboard.press('ArrowLeft')
 await p.waitForSelector('.hello[hidden]',{state:'attached'})
 assert.equal(await x(),x0)
 await p.keyboard.press('Home')
 await p.waitForSelector('.hello:not([hidden])')
 await p.mouse.dblclick(720,406)
 await p.locator('#person').evaluate(c=>c.blur())

 await p.keyboard.press('ArrowRight');assert.ok(await x()>x0+200)
 await p.keyboard.press('ArrowLeft');assert.equal(await x(),x0)
 await p.mouse.move(535,455);await p.mouse.down();await p.mouse.move(985,455,{steps:5});await p.mouse.up()
 assert.ok(await x()>x0+200)
 await p.keyboard.press('ArrowLeft')
 await p.click('#standard');await p.waitForURL('**/index.html');await p.getByRole('link',{name:'展示首页'}).click();await ready()
 assert.equal(await p.locator('footer button,footer .help').count(),0)
 for(const [width,height] of [[320,568],[360,800],[390,844],[430,932],[600,900],[768,1024],[850,395],[960,650],[1024,768],[1280,720],[1366,768],[1920,1080]]){
  await p.setViewportSize({width,height})
  await p.waitForTimeout(130)
  const bad=await p.locator('.module').evaluateAll(els=>els.filter(el=>{
   const rect=el.getBoundingClientRect(),lbl=el.lastChild.getBoundingClientRect()
   return document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2)?.closest('a')!==el||lbl.x<0||lbl.right>innerWidth||lbl.bottom>innerHeight
  }).map(e=>e.innerText))
  assert.deepEqual(bad,[],width+' inaccessible icons '+bad)
 }
 await p.setViewportSize({width:1280,height:800})
 const phone=await b.newPage({offline:true,hasTouch:true,isMobile:true,viewport:{width:390,height:844},reducedMotion:'reduce'})
 await phone.goto(url);await phone.waitForSelector('#figure.ready')
 const touch=await phone.context().newCDPSession(phone)
 for(const [type,x] of [['touchStart',195],['touchMove',222],['touchMove',267],['touchEnd',267]]){
  await touch.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y:416}]})
 }
 await phone.waitForSelector('.hello[hidden]',{state:'attached',timeout:3000})
 await phone.screenshot({path:__dirname+'/preview/turn-mobile.png'})
 await phone.touchscreen.tap(195,416);await phone.touchscreen.tap(195,416)
 await phone.waitForSelector('.hello:not([hidden])',{timeout:3000})
 await phone.close()
 await p.emulateMedia({reducedMotion:'no-preference'})
 await p.click('#choose')
 await p.locator('#file').setInputFiles({name:'skin.glb',mimeType:'model/gltf-binary',buffer:skin()})
 await p.waitForFunction(()=>document.querySelector('#name').textContent==='skin.glb' && document.querySelector('#figure').dataset.clips==='2')
 assert.equal(await p.inputValue('#clip'),'1')
 await p.selectOption('#clip','0')
 await p.click('#dismiss')
 await p.waitForTimeout(200)
 const one=await p.locator('#person').screenshot()
 await p.waitForTimeout(380)
 const two=await p.locator('#person').screenshot()
 assert.ok(!one.equals(two),'animated frame must move')
 await p.click('#choose')
 await p.click('#restore')
 await p.waitForFunction(()=>document.querySelector('#name').textContent==='liu-eyes-web.glb' && document.querySelector('#clip').value==='0')
 await p.click('#dismiss')
 await p.mouse.click(75,215)
 await p.keyboard.press('Space')
 const old=await x()
 await p.waitForFunction(old=>Math.abs(document.querySelector('.module').getBoundingClientRect().x-old)>100,old,{timeout:8000})
 await p.keyboard.press('Space')
 const f=await b.newPage({offline:true})
 await f.addInitScript(()=>{HTMLCanvasElement.prototype.getContext=()=>null})
 await f.goto(url)
 assert.ok(await f.locator('.poster').isVisible())
 assert.equal(await f.locator('.module').count(),6)
 assert.deepEqual(issues,[])
 console.log('PASS: six routes, home, figure/ring drag, touch, reset, keyboard, auto, 12 sizes, classic, GLB, skeletal playback, restore, fallback')
 }finally{await b.close()}
})()
