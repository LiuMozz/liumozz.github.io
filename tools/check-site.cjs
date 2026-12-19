const fs=require('node:fs'),path=require('node:path')
const {read}=require('./lib/content.cjs')
function check(root=path.resolve(__dirname,'../dist')){
 const problems=[]
 const files=fs.readdirSync(root,{recursive:true,withFileTypes:true}).filter(f=>f.isFile())
 const known=new Set(files.map(f=>path.relative(root,path.join(f.parentPath,f.name)).split(path.sep).join('/')))
 const seen=new Set()
 let count=0
 for(const file of known){
  if(seen.has(file.toLowerCase()))problems.push('大小写冲突 '+file)
  seen.add(file.toLowerCase())
  if(!/\.(?:html?|css)$/i.test(file))continue
  const raw=read(path.join(root,file))
  const markup=raw.replace(/<!--[\s\S]*?-->/g,'').replace(/(<script\b[^>]*>)[\s\S]*?<\/script>/gi,'$1')
  const links=[...markup.matchAll(/\s(?:href|src|poster|data-src|data-search)\s*=\s*["']([^"']+)["']/gi)].map(m=>m[1])
  for(const m of markup.matchAll(/url\(\s*['"]?([^'"\s)]+)/gi))links.push(m[1])
  if(file==='orbit.html'){
   const cfg=JSON.parse(raw.match(/id="config">([\s\S]*?)<\/script>/)[1])
   for(const m of cfg.links)links.push(m.url,m.art)
  }
  for(const url of links){
   if(/^(?:#|https?:|data:|blob:|mailto:|tel:|\/\/)/i.test(url))continue
   const part=url.split(/[?#]/)[0]
   if(!part)continue
   count++
   const target=path.posix.normalize(path.posix.join(path.posix.dirname(file),decodeURIComponent(part)))
   if(/^(?:\/|[a-z]+:)/i.test(part)||part.includes('\\')||!known.has(target)&&!known.has(target.replace(/\/$/,'')+'/index.html'))problems.push(file+' → '+url.slice(0,160))
  }
 }
 if(problems.length)throw Error('请检查站内链接或附件\n'+problems.join('\n'))
 console.log('Checked',known.size,'files,',count,'local references')
}
if(require.main===module)check()
module.exports={check}

