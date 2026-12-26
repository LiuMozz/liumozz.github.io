const fs=require('node:fs')
const path=require('node:path')
const yaml=require('js-yaml')
const {marked}=require('marked')
const clean=require('sanitize-html')
const read=file=>fs.readFileSync(file,'utf8').replace(/^\uFEFF/,'')
const json=file=>JSON.parse(read(file))
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const text=html=>clean(html,{allowedTags:[],allowedAttributes:{}}).replace(/\s+/g,' ').trim()
const list=value=>[...new Set((Array.isArray(value)?value:String(value||'').split(/[,，]/)).map(v=>String(v).trim()).filter(Boolean))]
function validSlug(id){
 if(!/^[\p{L}\p{N}][\p{L}\p{N}_.-]*$/u.test(id)||id.endsWith('.')||/^(?:index|category|con|prn|aux|nul|com\d|lpt\d)$/i.test(id))throw Error('请换一个不含路径的文件标识 '+id)
 return id
}
function day(value,file){
 if(!value)return ''
 const s=String(value).slice(0,10)
 if(!/^\d{4}-\d\d-\d\d$/.test(s)||!Number.isFinite(Date.parse(s))||new Date(s).toISOString().slice(0,10)!==s)throw Error(file+' 的日期须为 YYYY-MM-DD')
 return s
}
function parse(raw,html){
 if(!html){
  const front=raw.match(/^---[ \t]*\r?\n([\s\S]*?)^---[ \t]*\r?$/m)
  const meta=front?.index===0?yaml.load(front[1],{schema:yaml.JSON_SCHEMA}):{}
  const body=raw.slice(front?.index===0?front[0].length:0).trim()
  return {meta:{title:body.match(/^#\s+(.+)/m)?.[1],...meta},body}
 }
 const head=raw.split(/<\/head\s*>/i)[0]
 const meta={title:head.match(/<title[^>]*>([\s\S]*?)<\/title>/i)?.[1]?.trim()}
 for(const tag of head.match(/<meta\s[^>]+>/ig)||[]){
  const attrs=Object.fromEntries(Array.from(tag.matchAll(/(\w+)\s*=\s*(["'])(.*?)\2/g),m=>[m[1].toLowerCase(),m[3]]))
  if(attrs.name==='description')meta.description=attrs.content
  if(/^blog-(?:tags|category|date|updated|cover|draft)$/.test(attrs.name))meta[attrs.name.slice(5)]=attrs.content
 }
 return {meta,body:raw}
}
function renderMarkdown(body){
 const html=marked.parse(body.replace(/^\[TOC\]\s*$/gm,''),{gfm:true})
 const toc=[]
 const article=clean(html,{
  allowedTags:clean.defaults.allowedTags.concat(['img','details','summary','del','s','kbd','sup','sub','mark','input']),
  allowedAttributes:{a:['href','title','rel','target'],img:['src','alt','title','loading','referrerpolicy'],code:['class'],input:['type','checked','disabled'],th:['align'],td:['align']},
  allowedSchemes:['http','https','mailto','tel'],
  transformTags:{
   a:(tagName,a)=>({tagName,attribs:/^https?:/i.test(a.href)?{...a,rel:'noopener noreferrer',target:'_blank'}:a}),
   img:(tagName,a)=>({tagName,attribs:{...a,loading:'lazy',referrerpolicy:'no-referrer'}}),
   input:(tagName,a)=>({tagName,attribs:{type:'checkbox',disabled:'',...('checked' in a?{checked:''}:{})}})
  }
 }).replace(/<h([1-4])>(.*?)<\/h\1>/g,(_,level,inner)=>{
  const id='part-'+(toc.length+1)
  toc.push({level:Number(level),name:text(inner),id})
  return '<h'+level+' id="'+id+'">'+inner+'</h'+level+'>'
 })
 return {article,toc}
}
function inspect(file,section,side={}){
 const ext=path.extname(file)
 const html=/^\.html?$/.test(ext.toLowerCase())
 const {meta,body}=parse(read(file),html)
 const m={...meta,...side}
 const bundle=path.basename(file,ext)==='index'
 const id=validSlug(bundle?path.basename(path.dirname(file)):path.basename(file,ext))
 if(m.draft===true||m.draft==='true')return null
 const date=day(m.date,file),updated=day(m.updated||m.updatedAt||m.lastmod,file)
 if(!date&&section!=='games')console.warn('未标注日期，不计入周更新：'+file)
 const title=String(m.title||id.replaceAll('-',' ')).trim()
 const tags=list(m.tags)
 const category=String(m.category||list(m.categories)[0]||(section==='labs'?'交互实验':section==='games'?'小游戏':'随笔'))
 const kind=section==='labs'?'实验室':section==='games'?'游戏':(['碎碎念','思考'].includes(category)?'随笔':category)
 const route=(html?'html/':'posts/')+id+'/index.html'
 const payload=html?'play/'+id+'/index.html':route
 const rendered=html?{}:renderMarkdown(body.replace(/^#\s+([^\n]+)\n/, (s,h)=>h.trim()===title?'':s))
 const cover=m.cover||['webp','svg','png','jpg','jpeg'].map(ext=>'covers/'+id+'.'+ext).find(name=>fs.existsSync('assets/'+name))
 if(cover&&(!/^[\p{L}\p{N}_./-]+\.(webp|png|jpg|jpeg|svg|avif)$/iu.test(cover)||cover.includes('..')||!fs.existsSync('assets/'+cover)))throw Error('封面文件不存在 '+cover)
 // Only article content belongs in search. Leave games and lab source code out.
 const plain=html
  ? (section==='posts'?text(body.match(/<article\b[^>]*>([\s\S]*?)<\/article>/i)?.[1]||''):'')
  : text(rendered.article)
 const summary=m.description||m.summary||plain.slice(0,92)
 return {section,file,bundle,id,html,date,updated,title,tags,category,kind,route,payload,cover,summary,plain,...rendered}
}
function catalog(dir='content'){
 const all=[],seen=new Set()
 for(const section of ['posts','labs','games']){
  const folder=path.join(dir,section)
  if(!fs.existsSync(folder))continue
  for(const f of fs.readdirSync(folder,{withFileTypes:true})){
   if(f.name.startsWith('.'))continue
   if(f.isSymbolicLink())throw Error('内容不支持符号链接 '+f.name)
   let file=path.join(folder,f.name)
   if(f.isDirectory()){
    const entries=fs.readdirSync(file).filter(n=>/^index\.(md|html?)$/.test(n))
    if(entries.length!==1)throw Error(file+' 需要唯一的 index.md 或 index.html')
    file=path.join(file,entries[0])
   }else if(!/\.(md|html?)$/i.test(f.name))continue
   else if(/^index\./i.test(f.name))throw Error('请给单文件命名或放入独立目录 '+file)
   const extra=file.slice(0,-path.extname(file).length)+'.json'
   const item=inspect(file,section,fs.existsSync(extra)?json(extra):{})
   if(!item)continue
   const key=item.id.normalize().toLowerCase()
   if(seen.has(key))throw Error('文件标识重复 '+item.id)
   seen.add(key)
   all.push(item)
  }
 }
 return all.sort((a,b)=>(b.updated||b.date).localeCompare(a.updated||a.date)||a.id.localeCompare(b.id))
}
module.exports={read,json,esc,text,day,validSlug,parse,inspect,renderMarkdown,catalog}

