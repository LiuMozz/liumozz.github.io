const http=require('node:http'),fs=require('node:fs'),path=require('node:path')
const {spawnSync}=require('node:child_process')
const root=path.resolve(__dirname,'..'),dir=path.join(root,'dist')
function rebuild(){
 const result=spawnSync(process.execPath,['tools/build.cjs','--web-only'],{cwd:root,stdio:'inherit'})
 return result.status===0
}
const preview=process.argv.includes('--preview')
if(require.main===module&&!preview){
 if(!rebuild())process.exit(1)
 let waiting
 for(const source of ['content','assets','src','orbit','tools']){
  fs.watch(path.join(root,source),{recursive:true},()=>{
   clearTimeout(waiting)
   waiting=setTimeout(rebuild,250)
  })
 }
}
const types={html:'text/html; charset=utf-8',css:'text/css',js:'text/javascript',mjs:'text/javascript',xml:'application/xml',json:'application/json',webp:'image/webp',avif:'image/avif',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',svg:'image/svg+xml',glb:'model/gltf-binary',wasm:'application/wasm',mp4:'video/mp4',mp3:'audio/mpeg',woff2:'font/woff2'}
function serve(req,res){
 try{
  const url=decodeURIComponent(new URL(req.url,'http://localhost').pathname)
  const file=path.resolve(dir,'.'+url+(url.endsWith('/')?'index.html':''))
  if(!file.startsWith(dir+path.sep)||!fs.existsSync(file)){res.writeHead(404);return res.end('Not found')}
  if(fs.statSync(file).isDirectory()){res.writeHead(302,{Location:encodeURI(url+'/')});return res.end()}
  res.setHeader('Content-Type',types[file.split('.').pop()]||'application/octet-stream')
  res.setHeader('Cache-Control','no-cache')
  fs.createReadStream(file).on('error',()=>res.destroy()).pipe(res)
 }catch{res.writeHead(400);res.end()}
}
module.exports={serve}
if(require.main===module){
 const port=Number(process.env.PORT||4321)
 http.createServer(serve).listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+port+'/'))
}

