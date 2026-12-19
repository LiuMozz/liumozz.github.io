const {chromium}=require('playwright'),path=require('path'),fs=require('fs')
fs.mkdirSync('preview',{recursive:true})
const url=require('url').pathToFileURL(path.resolve('index.html')).href
;(async()=>{
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await b.newPage({viewport:{width:1310,height:900},offline:true,reducedMotion:'reduce'})
 p.setDefaultTimeout(5000)
 p.on('pageerror',e=>console.log('ERROR',String(e).slice(0,130)))
 p.on('requestfailed',r=>{if(r.url().startsWith('file:'))console.log('failed',r.url().slice(0,150))})
 for(const name of ['home','orbit','posts','labs','archives','experience','music','travel','gaming','tags','posts/java-algorithms-summary']){
  await p.goto(new URL(name==='home'?'index.html':name==='orbit'?'orbit.html':'site/'+name+'/index.html',url).href)
  if(name==='orbit'||name==='home')await p.waitForSelector(name==='orbit'?'#figure.ready':'#stage.ready')
  const id=name.split('/').pop()
  await p.screenshot({path:'preview/new-'+id+'.png'})
  console.log(id,await p.title())
  if(name==='posts'){
   await p.locator('.card .preview[data-open=md]').first().click()
   await p.frameLocator('#viewer iframe').locator('article').waitFor()
   await p.screenshot({path:'preview/new-read.png'})
  }
 }
}finally{await b.close()}
})()
