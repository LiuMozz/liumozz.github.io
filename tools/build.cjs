const fs=require('node:fs')
const path=require('node:path')
const {createHash}=require('node:crypto')
const esbuild=require('esbuild')
const {read,json,catalog,esc:e}=require('./lib/content.cjs')
const {indexPage,detail,tagsPage,tagPath}=require('./lib/library.cjs')
const {layout,theme,jsonJS}=require('./lib/layout.cjs')
const {life}=require('./lib/life.cjs')
process.chdir(path.resolve(__dirname,'..'))
const site=json('content/site.json')
if(process.argv.includes('--worker'))site.origin='https://liuzs.liurushwhite.workers.dev/'
else if(process.env.SITE_URL)site.origin=process.env.SITE_URL.replace(/\/*$/,'/')
const config=json('orbit/config.json')
const all=catalog()
const library=all.filter(p=>p.section!=='games')
const games=all.filter(p=>p.section==='games')
const sections=Object.fromEntries(['experience','music','travel','gaming'].map(id=>[id,json('content/data/'+id+'.json')]))
for(const [key,items] of Object.entries(sections)){
 for(const record of items)for(const field of ['neteaseUrl','youtubeUrl','externalUrl','embedUrl']){
  if(record[field]&&!/^https:\/\//i.test(record[field]))throw Error('需要 HTTPS 链接 '+key+' '+field)
 }
}
const modules={...sections,posts:library,archives:library,gaming:[...games,...sections.gaming]}
const input=fs.readFileSync(config.model)
const model='assets/avatar-'+createHash('sha256').update(input).digest('hex').slice(0,12)+'.glb'
const licenses=['three/LICENSE','esbuild/LICENSE.md'].filter(s=>fs.existsSync('node_modules/'+s)).map(s=>read('node_modules/'+s))
const bundle=esbuild.buildSync({stdin:{contents:`export * as THREE from 'three'
 export {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
 export {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'`,resolveDir:process.cwd()},bundle:true,minify:true,format:'iife',globalName:'Studio3D',write:false,target:'es2021'}).outputFiles[0].contents
const bootstrap=`const {THREE,GLTFLoader,MeshoptDecoder}=Studio3D
async function modelBytes(){
 const model=document.querySelector('#model')
 if(model.dataset.src){
  const response=await fetch(model.dataset.src)
  if(!response.ok)throw Error('GLB '+response.status)
  return response.arrayBuffer()
 }
 const text=model.textContent.trim()
 return (Uint8Array.fromBase64?Uint8Array.fromBase64(text):Uint8Array.from(atob(text),c=>c.charCodeAt(0))).buffer
}
`
const stageScript=body=>'(()=>{\n'+bootstrap+read('src/motion.js')+'\n'+body+'\n})()'
const engineOrbit=stageScript("const cfg=JSON.parse(document.querySelector('#config').textContent)\n"+['orbit/orbit.js','orbit/face.js','orbit/actor.js'].map(read).join('\n'))
const classicConfig={nativeRig:config.nativeRig,idleClips:config.idleClips,frontDegrees:config.frontDegrees}
const engineClassic=stageScript('const cfg='+jsonJS(classicConfig)+'\n'+read('orbit/face.js')+'\n'+read('src/scene.js'))
const iso=day=>new Date(day+'T00:00:00+08:00').toUTCString()
const abs=route=>new URL(route,site.origin).href
const rss=`<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>${e(site.name)}</title><link>${e(site.origin)}</link><description>${e(site.bio.join(''))}</description>${library.map(p=>`<item><title>${e(p.title)}</title><link>${e(abs(p.route))}</link><guid>${e(abs(p.route))}</guid>${p.date?'<pubDate>'+iso(p.date)+'</pubDate>':''}<description>${e(p.summary)}</description></item>`).join('')}</channel></rss>`
const resources=['assets/favicon.svg','assets/portrait.webp','assets/full.webp',...config.links.map(m=>m.art),...sections.experience.filter(x=>x.logo).map(x=>'assets'+x.logo),...all.filter(p=>p.cover).map(p=>'assets/'+p.cover),'assets/covers/road.svg']
function build(offline){
 const dir=offline?'site':'dist'
 const out=route=>offline&&['index.html','orbit.html'].includes(route)?route:dir+'/'+route
 const page=id=>({home:'index.html',orbit:'orbit.html'})[id]||(!id.includes('/')&&!id.includes('.')?id+'/index.html':id)
 const link=(route,id)=>path.posix.relative(path.posix.dirname(out(route)),out(page(id)))||'./'
 const context=(route,section)=>({section,site,u:id=>link(route,id)})
 const files=new Map()
 function put(name,data){
  if(name.startsWith('/')||name.split('/').some(s=>s==='..'||!s)||files.has(name))throw Error('输出路径冲突 '+name)
  files.set(name,data)
 }
 function stage(route,kind){
  const u=id=>link(route,id)
  return `<script type="text/plain" id="model"${offline?'':' data-src="'+u(model)+'"'}>${offline?input.toString('base64'):''}</script><script src="${u('assets/engine.js')}" defer></script><script src="${u('assets/'+kind+'.js')}" defer></script>`
 }
 if(!offline)put(model,input)
 for(const file of new Set(resources))put(file,fs.readFileSync(file))
 for(const name of ['ui.js','style.css','pages.css'])put('assets/'+name,read('src/'+name))
 put('assets/engine.js',bundle)
 put('assets/licenses.txt',licenses.join('\n')+'\n'+read('vendor/meshopt-license.md'))
 put('assets/classic.js',engineClassic)
 put('assets/orbit.js',engineOrbit)
 put('assets/orbit.css',read('orbit/style.css'))
 put('assets/search.js','window.studioIndex='+jsonJS(all.map(({title,category,tags,plain,summary,route,payload,html,date,kind})=>({title,category,tags,plain,summary,route,payload,html,date,kind}))))
 const u=id=>link('orbit.html',id)
 const cfg={...config,classic:u('home'),links:config.links.map(m=>({...m,art:u(m.art),url:u(m.path),
 dates:[...(modules[m.path]||[]),...(m.updates||[])].map(x=>x.updated||x.updatedAt||x.date).filter(s=>/^\d{4}-\d\d-\d\d$/.test(s))}))}
 const preload=offline?'':`<link rel="preload" href="${u(model)}" as="fetch" crossorigin>`
 put('orbit.html',read('orbit/home.html').replace('<!-- HEAD -->',theme+preload+`<link rel="icon" href="${u('assets/favicon.svg')}"><link rel="stylesheet" href="${u('assets/orbit.css')}">`)
  .replace('<!-- STAGE -->',()=>`<script type="application/json" id="config">${jsonJS(cfg)}</script>`+stage('orbit.html','orbit'))
  .replace('ACTOR_WEBP',u('assets/full.webp')).replaceAll('SITE_NAME',e(site.name)).replace('杭州，中国',e(site.location))
  .replaceAll('[author]',()=>e(site.author)).replace('[authorParts]',()=>site.author.trim().split(/\s+(.*)/,2).map(word=>`<span>${e(word)}</span>`).join(' ')).replace('liu-eyes-web.glb',path.basename(config.model))
  .replace('LOGO_SVG',read('src/icons.svg').match(/<symbol id="house"[^]*?<\/symbol>/)[0]))
 for(const id of ['home','posts','labs','archives','search']){
  let html=indexPage(context(page(id),id),library)
  if(id==='home')html=html.replace('<!-- CLASSIC -->',()=>stage('index.html','classic')).replace('</head>',preload+'</head>')
  put(page(id),html)
 }
 for(const [id,data] of Object.entries(sections))put(page(id),life(context(page(id),id),data,games))
 for(const p of all){
  put(p.route,detail(context(p.route,p.section==='games'?'gaming':p.section),p))
  if(p.html)put(p.payload,fs.readFileSync(p.file))
  if(p.bundle){
   const folder=path.dirname(p.file)
   for(const asset of fs.readdirSync(folder,{recursive:true,withFileTypes:true})){
    const source=path.join(asset.parentPath,asset.name)
    if(asset.isSymbolicLink())throw Error('请移除符号链接 '+source)
    const rel=path.relative(folder,source).split(path.sep).join('/')
    if(!asset.isFile()||source===p.file||rel==='index.json'||rel.split('/').some(k=>k.startsWith('.')||k==='node_modules'))continue
    if(!/\.(?:css|m?js|html?|json|txt|csv|webp|png|jpe?g|avif|gif|svg|ico|woff2?|ttf|mp3|mp4|webm|ogg|wav|glb|gltf|bin|wasm|pdf)$/i.test(rel))throw Error('请先检查附件类型 '+source)
    put(path.posix.join(path.posix.dirname(p.payload),rel),fs.readFileSync(source))
   }
  }
 }
 put(page('tags'),tagsPage(context(page('tags'),'tags'),all))
 for(const tag of new Set(all.flatMap(p=>p.tags))){
  const route=tagPath(tag)
  put(route,tagsPage(context(route,'tags'),all,tag))
 }
 put('rss.xml',rss)
 put('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+[...files.keys()].filter(s=>s.endsWith('.html')&&!s.startsWith('play/')).map(s=>'<url><loc>'+e(abs(s))+'</loc></url>').join('')+'</urlset>')
 put('.nojekyll','')
 put('404.html',layout(context('404.html','home'),'页面未找到','<section class="wrap bodyArea"><h1>找不到这一页。</h1><a class="primary pill row" href="index.html">回到首页</a></section>').replace('<head>','<head><base href="'+e(site.origin)+'">'))
 // Only replace directories marked by this builder. A removed draft must never linger.
 if(fs.existsSync(dir)){
  if(!fs.existsSync(dir+'/.studio-output')||fs.lstatSync(dir).isSymbolicLink())throw Error('已有非构建目录 '+dir)
  fs.rmSync(dir,{recursive:true,force:true})
 }
 fs.mkdirSync(dir)
 fs.writeFileSync(dir+'/.studio-output','Generated by white-studio')
 for(const [name,data] of files){
  const dest=out(name)
  fs.mkdirSync(path.dirname(dest),{recursive:true})
  fs.writeFileSync(dest,data)
 }
 console.log(dir,files.size,'files')
}
build(false)
if(!process.argv.includes('--web-only'))build(true)
console.log('Published entries:',all.map(p=>p.id).join(', '))

