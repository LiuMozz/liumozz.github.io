const {read,esc:e}=require('./content.cjs')
const sprites=read('src/icons.svg')
const hero=read('src/hero.html')
const icon=name=>`<svg class="ic" aria-hidden="true"><use href="#${name}"/></svg>`
const theme=`<script>try{document.documentElement.classList.toggle('dark',localStorage.getItem('white-preview-theme')==='dark')}catch{}if(window.self!==window.top)document.documentElement.classList.add('framed')</script>`
const jsonJS=obj=>JSON.stringify(obj).replaceAll('<','\\u003c')
function header({site,section,u}){
 const navLink=(id,label)=>`<a href="${u(id)}"${section===id?' class="active" aria-current="page"':''}>${label}</a>`
 const life=['music','travel','gaming']
 return `<header><div class="wrap head">
 <a class="brand" href="${u('home')}"><svg><use href="#house"/></svg>${e(site.name)}</a>
 <nav aria-label="主导航">
 ${navLink('home','首页')}${navLink('posts','文章')}${navLink('labs','实验室')}
 <div class="life"><button class="row ${life.includes(section)?'active':''}" id="life" aria-expanded="false" aria-controls="lifeMenu">生活 ${icon('chevron')}</button>
 <div id="lifeMenu" hidden>${life.map(id=>navLink(id,site.sections[id][0])).join('')}</div></div>
 ${navLink('experience','关于我')}
 </nav>
 <div class="tools row">
 <div class="modes row" role="navigation" aria-label="首页模式"><a href="${u('orbit')}">${icon('planet')}展示首页</a><a href="${u('home')}" aria-current="page">${icon('classic')}常规首页</a></div>
 <button id="searchBtn" title="搜索文章 (/)" aria-label="搜索文章">${icon('search')}</button><i></i>
 <button id="theme" title="切换深浅色" aria-label="切换深浅色">${icon('moon')}</button>
 <button id="hamburger" aria-expanded="false" aria-label="导航菜单">${icon('menu')}</button>
 </div></div></header>`
}
function layout(ctx,title,inner,desc='',tail=''){
 const {site,u,section}=ctx
 return `<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${e(title)} · ${e(site.name)}</title>
<meta name="description" content="${e(desc||site.bio.join(''))}">
<link rel="icon" href="${u('assets/favicon.svg')}">
<link rel="alternate" type="application/rss+xml" href="${u('rss.xml')}">
${theme}
<link rel="stylesheet" href="${u('assets/style.css')}">
<link rel="stylesheet" href="${u('assets/pages.css')}">
</head><body id="top" data-root="${u('assets/search.js').replace('assets/search.js','')}" data-search="${u('assets/search.js')}" class="section-${section}">
${sprites}${header(ctx)}
<main>${inner}</main>
<footer class="wrap row"><span>© ${new Date().getFullYear()} ${e(site.author)} · ${e(site.name)}</span>
<div class="row"><a href="${u('archives')}">时间归档</a><a href="${u('tags')}">标签</a><a href="${u('rss.xml')}">RSS</a><a href="#top" class="row">回到顶部 ${icon('down')}</a></div></footer>
<dialog id="viewer" aria-labelledby="modalTitle"><div class="modalBar row"><strong id="modalTitle"></strong>
<div class="row"><a id="standalone" target="_blank" rel="noopener" title="新标签页打开" aria-label="新标签页打开">${icon('arrow')}</a><button id="maximize" title="放大" aria-label="放大">${icon('expand')}</button><button aria-label="关闭" id="dismiss">${icon('close')}</button></div></div><div class="modalBody"></div></dialog>
<script src="${u('assets/ui.js')}" defer></script>${tail}</body></html>`
}
function intro({site,section,u},title,summary){
 const [name,sub,img]=site.sections[section]
 return `<div class="mast"><div class="wrap mastInner"><div><h1>${e(title||name)}<em>.</em></h1><p>${e(summary||sub)}</p></div><div class="object" aria-hidden="true">${icon('spark')}<img src="${u('assets/'+img+'.webp')}" alt="">${icon('spark')}</div></div></div>`
}
function homeHero({u,site}){
 return hero.replace('[location]',e(site.location)).replaceAll('[author]',()=>e(site.author))
 .replace('[bio]',site.bio.map(e).join('<br>'))
 .replace('[github]',e(site.github))
 .replace('[route:posts]',u('posts')).replace(/\[asset:([^\]]+)\]/g,(_,s)=>u('assets/'+s))
 .replace(/<button class="prop (\w+)" data-route="(\w+)"(.*?)<\/button>/g,(_,cls,id,rest)=>`<a class="prop ${cls}" href="${u(id)}"${rest}</a>`)
}
module.exports={icon,layout,intro,homeHero,jsonJS,theme}

