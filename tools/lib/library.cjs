const {esc:e}=require('./content.cjs')
const {icon,intro,homeHero,layout}=require('./layout.cjs')
const date=p=>(p.updated||p.date||'').replaceAll('-','.')
const unique=a=>[...new Set(a)]
const tagPath=tag=>'tags/'+tag.replace(/[^\p{L}\p{N}._-]/gu,c=>'~'+c.codePointAt(0).toString(16)+'~').replace(/^\./,'~2e~')+'/index.html'
const chip=(ctx,t)=>`<a class="chip" href="${ctx.u(tagPath(t))}"># ${e(t)}</a>`
function itemTitle({u},p){
 return `<strong><a class="itemLink" href="${u(p.route)}">${e(p.title)}</a></strong>`
}
function preview({u},p){
 return `<button class="preview" type="button" aria-haspopup="dialog" aria-label="预览 ${e(p.title)}" data-open="${p.html?'html':'md'}" data-src="${u(p.payload)}" data-route="${u(p.route)}" data-title="${e(p.title)}">${icon('eye')}预览</button>`
}
function card(ctx,p,more=false){
 const cover=p.cover?`<img loading="lazy" alt="" src="${ctx.u('assets/'+p.cover)}">`:`<span class="art generated"><img src="${ctx.u('assets/'+(p.section==='games'?'game':p.html?'code':'archive')+'.webp')}" alt=""></span>`
 return `<article class="card" data-kind="${e(p.kind)}" data-group="${p.section}">
 <span class="cover">${cover}</span>
 <span class="meta row"><b>${e(p.kind)}</b>${date(p)?' · <time>'+date(p)+'</time>':''}</span>
 ${itemTitle(ctx,p)}${more&&p.summary?`<span class="summary">${e(p.summary)}</span>`:''}${preview(ctx,p)}</article>`
}
function shelf(ctx,items,title,home=false){
 const kinds=unique(items.map(p=>p.kind)).sort((a,b)=>Number(b==='技术')-Number(a==='技术'))
 const showFilters=kinds.length>1||(kinds.length===1&&(home||ctx.section==='posts'))
 const filters=['全部',...kinds.filter(k=>k!=='全部'&&k!=='实验室'),...kinds.includes('实验室')?['实验室']:[]]
 return `<section class="wrap latest" id="latest"><div class="sectionHead row">
 <h2 class="row">${icon('burst')}<span id="sectionName">${e(title)}</span></h2>
 ${showFilters?`<div class="filters row" aria-label="内容分类">${filters.map((k,i)=>`<button data-filter="${e(k)}" aria-pressed="${i===0}">${e(k)}</button>`).join('')}</div>`:''}</div>
 <div class="cards" aria-live="polite">${items.map(p=>card(ctx,p,!home)).join('')}</div>
 ${items.length?'':'<p>暂时没有公开内容。</p>'}
 <div class="browse row">${(home?['posts','archives']:['archives','tags']).map(id=>`<a class="row" href="${ctx.u(id)}">${ctx.site.sections[id][0]}${icon('arrow')}</a>`).join('')}</div></section>`
}
function indexPage(ctx,items){
 const {section,u}=ctx
 if(section==='home')return layout(ctx,ctx.site.author+' 的个人博客',homeHero(ctx)+shelf(ctx,items,'最近更新',true),'',`<!-- CLASSIC -->`)
 if(section==='archives'){
  const years=unique(items.map(p=>(p.updated||p.date).slice(0,4)||'未标日期'))
  const timeline=years.map(year=>`<section class="archiveYear"><h2>${year}</h2><div>${items.filter(p=>((p.updated||p.date).slice(0,4)||'未标日期')===year).map(p=>`<div class="entry"><time>${date(p).slice(5)}</time>${itemTitle(ctx,p)}<small>${e(p.kind)}</small>${preview(ctx,p)}</div>`).join('')}</div></section>`).join('')
  return layout(ctx,'时间归档',intro(ctx,null,`共 ${items.length} 篇文章与实验，按最近更新排列。`)+`<div class="wrap bodyArea timelineList">${timeline}</div>`)
 }
 if(section==='search')return layout(ctx,'站内搜索',intro(ctx)+'<div id="find" class="wrap bodyArea"></div>')
 const selected=section==='labs'?items.filter(i=>i.section==='labs'):items
 return layout(ctx,ctx.site.sections[section][0],intro(ctx)+shelf(ctx,selected,section==='labs'?'全部实验':'全部内容'))
}
function tagsPage(ctx,items,tag){
 if(tag)return layout(ctx,'# '+tag,intro(ctx,'# '+tag,'这个话题下的文章与实验。')+shelf(ctx,items.filter(p=>p.tags.includes(tag)),'相关内容'))
 return layout(ctx,'标签索引',intro(ctx)+`<div class="wrap bodyArea tagList">${unique(items.flatMap(p=>p.tags)).map(t=>chip(ctx,t)).join('')}</div>`)
}
function detail(ctx,p){
 const {u}=ctx
 const section=p.section==='games'?'gaming':p.section
 const groups=p.toc?.filter(h=>h.level<=2)||[]
 const outline=groups.length>1?`<details class="outline"><summary>文章目录 · ${groups.length}</summary>${groups.map(h=>`<a class="level${h.level}" href="#${h.id}">${h.name}</a>`).join('')}</details>`:''
 const work=p.html?`<p>${e(p.summary)}</p><div class="actions row"><button class="primary pill" id="focusWork" aria-pressed="false">放大体验 ${icon('expand')}</button></div>
 <iframe class="workFrame" sandbox="allow-scripts" referrerpolicy="no-referrer" src="${u(p.payload)}" title="${e(p.title)}"></iframe>`:
 `${outline}<article class="prose">${p.article}</article>`
 const page=`<div class="wrap reading ${p.html?'labPage':''}"><a class="back row" href="${u(section)}">${icon('arrow')}${ctx.site.sections[section][0]}</a>
 <div class="meta row"><b>${e(p.category)}</b><time>${date(p)}</time></div>
 <h1>${e(p.title)}</h1>${work}<div class="tagList">${p.tags.map(t=>chip(ctx,t)).join('')}</div></div>`
 return layout(ctx,p.title,page,p.summary)
}
module.exports={indexPage,detail,tagsPage,tagPath,card}

