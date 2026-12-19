require('node:fs').mkdirSync(__dirname+'/preview',{recursive:true})
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const url=require('node:url').pathToFileURL(require('path').resolve(__dirname,'../orbit.html')).href
;(async()=>{
 const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
 try{
 for(const touch of [false,true]){
  const p=await b.newPage({offline:true,hasTouch:touch,isMobile:touch,viewport:touch?{width:390,height:844}:{width:1440,height:900},reducedMotion:'no-preference'})
  const errors=[]
  p.on('pageerror',err=>errors.push(err.message))
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,250))})
  p.setDefaultTimeout(9000)
  await p.goto(url)
  await p.waitForSelector('#figure.ready.greeting')
  assert.equal(await p.locator('#clip').inputValue(),'0')
  const handPos=()=>p.locator('.hello').evaluate(el=>parseFloat(el.style.left))
  const x=await handPos()
  await p.waitForFunction(x=>Math.abs(parseFloat(document.querySelector('.hello').style.left)-x)>3,x)
  await p.screenshot({path:__dirname+'/preview/'+(touch?'mobile-wave':'desktop-wave')+'.png'})
  await p.waitForSelector('#figure:not(.greeting)')
  const rest=await handPos()
  await p.waitForFunction(x=>Math.abs(parseFloat(document.querySelector('.hello').style.left)-x)>.08,x)
  assert.ok(Math.abs(await handPos()-rest)<2)
  const box=await p.locator('#person').boundingBox()
  const pt=[box.x+box.width*.5,box.y+box.height*.44]
  if(touch)await p.touchscreen.tap(...pt);else await p.mouse.click(...pt)
  await p.waitForSelector('#figure.greeting')
  await p.click('#choose')
  await p.selectOption('#clip','-1')
  await p.waitForSelector('#figure:not(.greeting)')
  await p.selectOption('#clip','1')
  const base=await handPos()
  await p.waitForFunction(x=>Math.abs(parseFloat(document.querySelector('.hello').style.left)-x)>3,base)
  await p.selectOption('#clip','0')
  await p.click('#dismiss')
  assert.deepEqual(errors,[])
  console.log(touch?'Touch':'Mouse','passed: automatic greeting, settling, breathing, click/tap, manual clip switch')
  await p.close()
 }
 }finally{await b.close()}
})()
