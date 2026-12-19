const {intro,layout,icon}=require('./layout.cjs')
const {card}=require('./library.cjs')
const {esc:e}=require('./content.cjs')
const external=(url,label)=>`<a class="row external" href="${e(url)}" rel="noopener noreferrer" target="_blank">${e(label)}${icon('arrow')}</a>`
function music({u},songs){
 if(!songs.length)return '<p>歌单还在整理中。</p>'
 return `<div class="musicGrid"><aside class="record">
 <div class="disc"><img src="${u('assets/vinyl.webp')}" alt=""></div>
 <h2 id="songTitle">${e(songs[0].title)}</h2><p id="artist">${e(songs[0].artist)}</p><p id="album"></p>
 <div class="listen row"><button id="prevTrack" aria-label="上一首">${icon('arrow')}</button><button class="primary pill" id="listen">试听</button><button id="nextTrack" aria-label="下一首">${icon('arrow')}</button></div>
 <div id="player"></div><div id="services" class="row"></div></aside>
 <div class="tracks"><h2>我的歌单 <small>${songs.length} 首</small></h2>
 ${songs.map((s,i)=>`<button class="track" data-id="${e(s.neteaseId||'')}" data-album="${e(s.album)}" data-music="${e(s.neteaseUrl)}" data-video="${e(s.youtubeUrl)}"><small>${String(i+1).padStart(2,'0')}</small><strong>${e(s.title)}</strong><span>${e(s.artist)}</span>${icon('arrow')}</button>`).join('')}</div></div>`
}
function experience({u},items){
 return items.map(p=>`<section class="career">
 <div><time>${e(p.period)}</time><small>${e(p.location)}</small></div>
 <div class="stamp">${p.logo?`<img src="${u('assets'+p.logo)}" alt="">`:e(p.shortName?.[0]||p.org[0])}</div>
 <div><h2>${e(p.org)}</h2><p>${e(p.dept)} · ${e(p.role)}</p>
 <div class="tagList">${p.tags.map(t=>`<span class="chip">${e(t)}</span>`).join('')}</div>
 <ul>${p.highlights.map(h=>`<li>${e(h)}</li>`).join('')}</ul></div></section>`).join('')
}
function videos({u},items){
 return items.map(t=>`<section class="journey"><img src="${e(t.cover||u('assets/covers/road.svg'))}" alt="${e(t.title)}"><div>
 <span class="meta">${e([t.tag,t.date].filter(Boolean).join(' · '))}</span><h2>${e(t.title)}</h2>
 <p>${e(t.subtitle)}</p>
 <div class="row watch">${t.embedUrl?`<button class="primary pill" data-open="media" data-title="${e(t.title)}" data-src="${e(t.embedUrl)}">播放影片 ${icon('expand')}</button>`:''}
 ${external(t.externalUrl,t.platform+' 打开')}</div></div></section>`).join('')
}
function life(ctx,data,games){
 const id=ctx.section
 const body=id==='experience'?experience(ctx,data):id==='music'?music(ctx,data):videos(ctx,data)
 const play=id==='gaming'?`<div class="cards games">${games.map(g=>card(ctx,g,true)).join('')}</div>`:''
 return layout(ctx,ctx.site.sections[id][0],intro(ctx)+`<div class="wrap bodyArea">${play}${body}</div>`)
}
module.exports={life}

