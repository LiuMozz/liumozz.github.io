// Import by copying one original document or a self-contained static project.
const fs=require('node:fs'),path=require('node:path')
const {parseArgs}=require('node:util')
const {catalog,read,parse,day,validSlug}=require('./lib/content.cjs')
function add(argv,root=path.resolve(__dirname,'..')){
 const {values:flags,positionals:args}=parseArgs({args:argv,allowPositionals:true,options:{
  section:{type:'string'},slug:{type:'string'},title:{type:'string'},date:{type:'string'},tags:{type:'string'},draft:{type:'boolean'},description:{type:'string'}
 }})
 if(args.length!==1)throw Error('示例：npm run add -- "/完整路径/新文章.md" --slug my-post')
 const source=path.resolve(args[0]),stat=fs.lstatSync(source),bundle=stat.isDirectory()
 if(stat.isSymbolicLink()||!(bundle||stat.isFile()))throw Error('请选择普通文件或独立作品目录')
 const candidates=bundle?fs.readdirSync(source).filter(n=>/^index\.(html?|md)$/.test(n)):[path.basename(source)]
 if(candidates.length!==1)throw Error('项目目录应有唯一的 index.html 或 index.md 入口')
 const entry=bundle?path.join(source,candidates[0]):source
 const ext=path.extname(entry).toLowerCase()
 if(!['.md','.htm','.html'].includes(ext))throw Error('支持 Markdown 或 HTML。其他格式请先转换。')
 const html=ext!=='.md',section=flags.section||(html?'labs':'posts')
 if(!['posts','labs','games'].includes(section))throw Error('--section 可用 posts、labs、games')
 const name=bundle?path.basename(source):path.parse(source).name
 const slug=validSlug(flags.slug||name.normalize().trim().replace(/[^\p{L}\p{N}_.-]+/gu,'-').replace(/^[-_.]+|[-_.]+$/g,''))
 const dir=path.join(root,'content',section)
 const dest=path.join(dir,slug+(bundle?'':ext))
 const extra=bundle?path.join(dest,'index.json'):path.join(dir,slug+'.json')
 const srcExtra=bundle?path.join(source,'index.json'):null
 const side=srcExtra&&fs.existsSync(srcExtra)?JSON.parse(read(srcExtra)):{}
 const m={...parse(read(entry),html).meta,...side}
 for(const k of ['title','tags','description','draft'])if(flags[k]!==undefined)side[k]=flags[k]
 if(!m.title&&!flags.title)side.title=name
 const today=new Date(Date.now()+8*3600000).toISOString().slice(0,10)
 if(flags.date||!m.date)side.date=day(flags.date||today,entry)
 day(side.date||m.date,entry)
 for(const folder of ['posts','labs','games']){
  const p=path.join(root,'content',folder)
  if(fs.existsSync(p)&&fs.readdirSync(p,{withFileTypes:true}).some(f=>(f.isDirectory()?f.name:path.parse(f.name).name).normalize().toLowerCase()===slug.toLowerCase()))throw Error('已存在同名内容，未覆盖 '+slug)
 }
 if(bundle){
  if(dest.startsWith(source+path.sep))throw Error('请传入独立静态目录，不要传入整个仓库')
  for(const f of fs.readdirSync(source,{recursive:true,withFileTypes:true})){
   if(f.name.startsWith('.')||f.name==='node_modules'||f.isSymbolicLink())throw Error('请先清理源码、隐藏项或符号链接 '+f.name)
  }
 }
 fs.mkdirSync(dir,{recursive:true})
 if(bundle)fs.cpSync(source,dest,{recursive:true,force:false,errorOnExist:true})
 else fs.copyFileSync(source,dest,fs.constants.COPYFILE_EXCL)
 if(Object.keys(side).length)fs.writeFileSync(extra,JSON.stringify(side,null,2)+'\n')
 const item=catalog(path.join(root,'content')).find(p=>p.id===slug)
 console.log('已复制',dest,'→',item?.route||'草稿，未发布')
 return dest
}
if(require.main===module){
 try{add(process.argv.slice(2))}catch(err){console.error(err.message);process.exitCode=1}
}
module.exports={add}

