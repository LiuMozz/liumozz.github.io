const {test}=require('node:test')
const assert=require('node:assert/strict')
const fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const {catalog,day,renderMarkdown,validSlug}=require('../tools/lib/content.cjs')
const {add}=require('../tools/add.cjs')
function fixture(t){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'white-blog-'))
 t.after(()=>fs.rmSync(root,{recursive:true,force:true}))
 return root
}
test('Markdown → 完整文章、日期、目录与标签',t=>{
 const root=fixture(t),file=path.join(root,'one.md')
 fs.writeFileSync(file,'---\ntitle: 我的新笔记\ndate: 2026-03-08\ntags: [算法, 算法, 笔记]\n---\n## 第一节\n\n**正文**\n\n## 第二节\n\n|甲|乙|\n|--|--|\n|1|2|')
 add([file],root)
 const [p]=catalog(path.join(root,'content'))
 assert.equal(p.route,'posts/one/index.html')
 assert.equal(p.date,'2026-03-08')
 assert.equal(p.title,'我的新笔记')
 assert.equal(p.toc.length,2)
 assert.match(p.article,/<table>/)
 assert.deepEqual(p.tags,['算法','笔记'])
 assert.throws(()=>add([file],root),/未覆盖/)
})
test('HTML 项目 → 保留相对资源，单文件可加侧边元数据',t=>{
 const root=fixture(t),folder=path.join(root,'my lab')
 fs.mkdirSync(folder)
 fs.writeFileSync(path.join(folder,'index.html'),'<title>测试作品</title><meta content="2026-01-02" name="blog-date"><script src="work.js"></script>')
 fs.writeFileSync(path.join(folder,'work.js'),'document.title="OK"')
 const out=add([folder,'--tags','图形,交互'],root)
 assert.ok(fs.existsSync(path.join(out,'work.js')))
 const [p]=catalog(path.join(root,'content'))
 assert.equal(p.payload,'play/my-lab/index.html')
 assert.equal(p.title,'测试作品')
 assert.deepEqual(p.tags,['图形','交互'])
 assert.equal(p.date,'2026-01-02')
 fs.writeFileSync(path.join(root,'my.html'),'<title>草稿</title>')
 add([path.join(root,'my.html'),'--draft'],root)
 assert.equal(catalog(path.join(root,'content')).length,1)
})
test('拒绝越界文件名与非法日期，过滤 Markdown 中的脚本',()=>{
 for(const name of ['..','../x','C:/temp','index','/abc',''])assert.throws(()=>validSlug(name))
 assert.throws(()=>day('2026-02-30','test'))
 assert.doesNotMatch(renderMarkdown('<script>alert(1)</script>\n\n[链接](javascript:alert(1))\n\n<img src="x" onerror="alert(1)">').article,/script|onerror/i)
})

test('条目使用全页链接，只有独立预览按钮加载弹窗内容',()=>{
 const {card}=require('../tools/lib/library.cjs')
 for(const html of [true,false]){
  const route=(html?'html':'posts')+'/item/index.html'
  const payload=html?'play/item/index.html':route
  const item={section:html?'labs':'posts',kind:'示例',title:'页面示例',route,payload,html}
  const content=card({u:path=>'../'+path},item,true)
  assert.ok(content.includes('<a class="itemLink" href="../'+route+'">页面示例</a>'))
  assert.doesNotMatch(content,/<a [^>]*data-open=/)
  assert.match(content,/<button class="preview"[^>]+aria-haspopup="dialog"/)
  assert.ok(content.includes('data-src="../'+payload+'" data-route="../'+route+'"'))
  assert.equal((content.match(/data-open=/g)||[]).length,1)
 }
})

test('独立 HTML 教程按技术文章收录，检索正文不包含脚本和页头',t=>{
 const root=fixture(t),file=path.join(root,'guide.html')
 fs.writeFileSync(file,'<title>教程</title><meta name="blog-category" content="技术"><header>导航</header><article><p>权重绘制</p><script>hidden()</script></article>')
 add([file,'--section','posts'],root)
 const [p]=catalog(path.join(root,'content'))
 assert.equal(p.kind,'技术')
 assert.equal(p.route,'html/guide/index.html')
 assert.equal(p.plain,'权重绘制')
})
