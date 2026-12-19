// Shared navigation, reader, search and music controls. No 3D engine on content pages.
;(()=>{
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)]
const icon=id=>`<svg class="ic" aria-hidden="true"><use href="#${id}"/></svg>`
const dialog=$('#viewer'),body=$('.modalBody'),nav=$('nav')
function theme(dark){
 document.documentElement.classList.toggle('dark',dark)
 $('#theme').innerHTML=icon(dark?'sun':'moon')
 $('#theme').setAttribute('aria-pressed',String(dark))
}
theme(document.documentElement.classList.contains('dark'))
$('#theme').onclick=()=>{
 const on=!document.documentElement.classList.contains('dark')
 theme(on)
 try{localStorage.setItem('white-preview-theme',on?'dark':'light')}catch{}
}
window.addEventListener('storage',e=>{if(e.key==='white-preview-theme')theme(e.newValue==='dark')})
if($('#clock')){
 const clock=new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'})
 const tick=()=>$('#clock').textContent=clock.format(new Date())
 tick();setInterval(tick,1000)
}
function menu(open){
 nav.classList.toggle('open',open)
 $('#hamburger').setAttribute('aria-expanded',String(open))
 $('#hamburger').innerHTML=icon(open?'close':'menu')
}
function life(open){
 $('#lifeMenu').hidden=!open
 $('#life').setAttribute('aria-expanded',String(open))
}
function expand(on){
 dialog.classList.toggle('max',on)
 const btn=$('#maximize')
 btn.title=on?'缩小':'放大'
 btn.setAttribute('aria-label',btn.title)
 btn.innerHTML=icon(on?'collapse':'expand')
}
function show(title,type,url){
 dialog.className=type
 expand(false)
 $('#modalTitle').textContent=title
 $('#standalone').hidden=!url
 $('#maximize').hidden=!url
 if(url)$('#standalone').href=url
 body.replaceChildren()
 if(!dialog.open)dialog.showModal()
 body.scrollTop=0
}
function openItem(link){
 const {open:type,src,title}=link.dataset
 show(title,type,link.dataset.route||src)
 const frame=document.createElement('iframe')
 frame.title=title
 frame.referrerPolicy='no-referrer'
 if(type==='html')frame.setAttribute('sandbox','allow-scripts')
 if(type==='media'){
  frame.setAttribute('sandbox','allow-scripts allow-same-origin allow-presentation')
  frame.allow='autoplay; fullscreen; picture-in-picture'
 }
 frame.src=src
 body.append(frame)
 $('#dismiss').focus()
}
$('#dismiss').onclick=()=>dialog.close()
$('#maximize').onclick=()=>expand(!dialog.classList.contains('max'))
dialog.addEventListener('close',()=>{if(!dialog.open)body.replaceChildren()})
dialog.addEventListener('click',ev=>{
 if(ev.target!==dialog)return
 const r=dialog.getBoundingClientRect()
 if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)dialog.close()
})
let searchTask
function loadIndex(){
 if(!searchTask)searchTask=new Promise((resolve,reject)=>{
  const script=document.createElement('script')
  script.src=document.body.dataset.search
  script.onload=()=>resolve(window.studioIndex)
  script.onerror=()=>{searchTask=null;reject(new Error('无法读取搜索索引'))}
  document.head.append(script)
 })
 return searchTask
}
async function search(where,initial=''){
 where.innerHTML='<input type="search" id="query" aria-label="搜索关键词" placeholder="搜索标题、标签或正文…" autocomplete="off"><div class="results" aria-live="polite">正在加载…</div>'
 const field=where.querySelector('input'),results=where.querySelector('.results')
 field.value=initial;field.focus()
 let index
 try{index=await loadIndex()}catch(err){results.textContent=err.message;return}
 const base=document.body.dataset.root
 function refresh(){
  results.replaceChildren()
  const query=field.value.toLowerCase().trim().split(/\s+/)
  for(const p of index){
   const value=[p.title,p.category,p.kind,...p.tags,p.summary,p.plain].join(' ').toLowerCase()
   if(!query.every(q=>value.includes(q)))continue
   const row=document.createElement('div')
   row.className='result'
   row.innerHTML='<span><strong><a class="itemLink"></a></strong><small></small></span><button type="button" class="preview" aria-haspopup="dialog">'+icon('eye')+'预览</button>'
   const a=row.querySelector('a'),button=row.querySelector('button')
   a.href=base+p.route
   a.textContent=p.title
   button.setAttribute('aria-label','预览 '+p.title)
   Object.assign(button.dataset,{open:p.html?'html':'md',src:base+p.payload,route:base+p.route,title:p.title})
   row.querySelector('small').textContent=[p.date,p.kind,...p.tags].filter(Boolean).join(' · ')
   results.append(row)
  }
  if(!results.childElementCount)results.textContent='没有匹配的内容，换个关键词试试。'
 }
 field.oninput=refresh
 field.onkeydown=ev=>{if(ev.key==='Enter'&&!ev.isComposing)results.querySelector('a')?.click()}
 refresh()
}
function find(){
 if($('#find')){$('#find input').focus();return}
 show('搜索博客','search')
 search(body)
}
if($('#find'))search($('#find'),new URLSearchParams(location.search).get('q')||'')
document.addEventListener('click',ev=>{
 const target=ev.target.closest('button,a')
 if(target?.id==='hamburger'){menu(!nav.classList.contains('open'));life(false);return}
 if(target?.id==='life'){life($('#lifeMenu').hidden);return}
 life(false);menu(false)
 if(!target||ev.ctrlKey||ev.metaKey||ev.shiftKey||ev.altKey)return
 if(target.id==='searchBtn')find()
 if(target.matches('button[data-open]'))openItem(target)
 if(target.dataset.filter){
  all('[data-filter]').forEach(el=>el.setAttribute('aria-pressed',String(el===target)))
  all('.card').forEach(el=>el.hidden=target.dataset.filter!=='全部'&&el.dataset.kind!==target.dataset.filter)
 }
})
document.addEventListener('keydown',ev=>{
 if(ev.key==='Escape'){menu(false);life(false)}
 if(!dialog.open&&!ev.target.matches('input,textarea')&&(ev.key==='/'||((ev.ctrlKey||ev.metaKey)&&ev.key==='k'))){ev.preventDefault();find()}
})
if(self!==top)all('a[href]:not([href^="#"])').forEach(a=>{if(!a.target)a.target='_top'})
for(const img of all('.prose img')){
 function missing(){
  const a=document.createElement('a')
  a.href=img.src;a.textContent='查看原文配图 ↗';a.target='_blank';a.rel='noreferrer'
  img.replaceWith(a)
 }
 if(img.complete&&!img.naturalWidth)missing()
 else img.addEventListener('error',missing,{once:true})
}
if($('#focusWork')){
 function zoomWork(on){
  document.body.classList.toggle('focused',on)
  $('#focusWork').setAttribute('aria-pressed',String(on))
  $('#focusWork').innerHTML=on?'查看详情 '+icon('collapse'):'放大体验 '+icon('expand')
 }
 zoomWork(true)
 $('#focusWork').onclick=()=>zoomWork(!document.body.classList.contains('focused'))
 window.addEventListener('keydown',ev=>{if(ev.key==='Escape')zoomWork(false)})
}
if($('.track')){
 const tracks=all('.track')
 let current=0
 function select(i,play=false){
  current=(i+tracks.length)%tracks.length
  const track=tracks[current],{album,id,music,video}=track.dataset
  tracks.forEach(t=>t.setAttribute('aria-pressed',String(t===track)))
  $('#songTitle').textContent=track.querySelector('strong').textContent
  $('#artist').textContent=track.querySelector('span').textContent
  $('#album').textContent='《'+album+'》'
  $('#services').replaceChildren();$('#player').replaceChildren()
  for(const [url,label] of [[music,'网易云音乐'],[video,'YouTube Music']]){
   if(!url)continue
   const a=document.createElement('a')
   a.href=url;a.textContent=label+' ↗';a.target='_blank';a.rel='noreferrer'
   $('#services').append(a)
  }
  const canPlay=/^\d+$/.test(id)
  $('#listen').hidden=!canPlay
  play=play&&canPlay
  $('.record').classList.toggle('playing',play)
  $('#listen').textContent=play?'停止试听':'试听'
  if(play){
   const player=document.createElement('iframe')
   player.title='网易云音乐播放器';player.allow='autoplay'
   player.src='https://music.163.com/outchain/player?type=2&id='+id+'&auto=1&height=66'
   $('#player').append(player)
  }
 }
 tracks.forEach((t,i)=>t.onclick=()=>select(i))
 $('#listen').onclick=()=>select(current,!$('#player iframe'))
 $('#prevTrack').onclick=()=>select(current-1,!!$('#player iframe'))
 $('#nextTrack').onclick=()=>select(current+1,!!$('#player iframe'))
 select(0)
}
})()

