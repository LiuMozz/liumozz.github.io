require('node:fs').mkdirSync(__dirname+'/preview',{recursive:true})
const {chromium}=require('playwright')
const url=require('node:url').pathToFileURL(require('node:path').resolve(__dirname,'../orbit.html')).href
;(async()=>{
 const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
 try{
 const p=await b.newPage({offline:true,reducedMotion:'reduce'})
 p.on('pageerror',e=>console.error(e))
 p.on('console',m=>console.log(m.text().slice(0,135)))
 await p.goto(url)
 await p.waitForSelector('#figure.ready',{timeout:4000})
 for (const [width,height,file] of [[1440,900,'desktop'],[390,844,'phone'],[1280,720,'laptop'],[820,990,'tablet'],[1440,900,'night']]){
  await p.setViewportSize({width,height})
  if(file==='night')await p.click('#theme')
  await p.waitForTimeout(300)
  await p.screenshot({path:__dirname+'/preview/'+file+'.png'})
 }
 }finally{await b.close()}
})()
