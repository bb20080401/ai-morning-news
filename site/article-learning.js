(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.ArticleLearning=api;})(globalThis,function(){
 const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const icons={quiz:'<circle cx="12" cy="12" r="8.5"/><path d="M9.5 9a2.5 2.5 0 0 1 5 .3c0 1.8-2.5 1.8-2.5 3.7M12 16h.01"/>',timeline:'<path d="M4 5v14M4 7h5M4 17h5M12 7h8M12 17h8"/><circle cx="4" cy="7" r="1.3"/><circle cx="4" cy="17" r="1.3"/>',map:'<circle cx="5" cy="12" r="3"/><circle cx="19" cy="5" r="3"/><circle cx="19" cy="19" r="3"/><path d="m8 11 8-5M8 13l8 5"/>'};
 const icon=kind=>`<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[kind]}</svg>`;
 const MAX_ROLE_PREVIEW=5;
 const MAX_TIMELINE_PREVIEW=6;
 function records(data,feed,topic){return (feed.articles||[]).filter(a=>data?.articles?.[a.id]?.topic===topic).map(a=>({...data.articles[a.id],id:a.id,article:a}));}
 const recent=(a,b)=>String(b.source_date||'').localeCompare(String(a.source_date||''))||String(b.article?.publishedAt||'').localeCompare(String(a.article?.publishedAt||''))||String(a.id).localeCompare(String(b.id));
 function timeline(data,feed,id){
  const entry=data?.articles?.[id];if(!entry)return [];
  const groups=new Map();for(const r of records(data,feed,entry.topic)){const key=r.event_key||r.id;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(r);}
  return [...groups.values()].map(group=>{group.sort(recent);const row=group.find(r=>r.id===id)||group[0];return {...row,copies:group.length,current:group.some(r=>r.id===id),isFollowup:(row.follows||[]).length>0};}).sort(recent);
 }
 function mapGroups(data,feed,id){const entry=data?.articles?.[id],topic=data?.topics?.[entry?.topic];if(!topic)return [];const all=records(data,feed,entry.topic);return Object.entries(topic.roles).map(([key,label])=>({key,label,items:all.filter(r=>r.role===key).sort(recent)})).filter(g=>g.items.length);}
 function href(id){return '?article='+encodeURIComponent(id);}
 function link(row,extra=''){return `<a class="learning-article-link ${extra}" href="${href(row.id)}" data-learning-target="${esc(row.id)}">${esc(row.short_title)}<span aria-hidden="true">›</span></a>`;}
 function timelineItem(r){
  return `<li class="${r.current?'is-current':''}"><div class="learning-timeline-meta"><time datetime="${esc(r.source_date)}">${r.date_kind==='publication'?'掲載 ':''}${esc(String(r.source_date||'').slice(5).replace('-','/'))}</time><span>${esc(r.stage)}</span>${r.current?'<strong>この記事</strong>':r.isFollowup?'<strong>続報</strong>':'<span>関連事例</span>'}</div>${r.current?`<span class="learning-current-title">${esc(r.short_title)}</span>`:link(r)}${r.copies>1?`<span class="learning-duplicate-note">同じ出来事の掲載 ${r.copies}件</span>`:''}</li>`;
 }
 function renderTimeline(data,feed,id,expanded=false){
  const entry=data.articles[id],topic=data.topics[entry.topic],rows=timeline(data,feed,id);
  const direct=rows.filter(r=>r.current||(entry.follows||[]).includes(r.id)||(r.follows||[]).includes(id)||(r.event_key&&r.event_key===entry.event_key));
  const others=rows.filter(r=>!direct.includes(r));
  const shownOthers=expanded?others:others.slice(0,MAX_TIMELINE_PREVIEW);
  const moreCount=Math.max(0,others.length-shownOthers.length);
  const directHtml=direct.length?`<div class="learning-subblock"><h4 class="learning-subheading">この記事の位置づけ・直接の続報</h4><ol class="learning-timeline">${direct.map(timelineItem).join('')}</ol></div>`:'';
  const othersHtml=others.length?`<div class="learning-subblock"><h4 class="learning-subheading">同じ論点（${esc(topic.title)}）の事例</h4><ol class="learning-timeline">${shownOthers.map(timelineItem).join('')}</ol>${moreCount?`<button type="button" class="learning-more-btn" data-learning-expand-timeline="1">さらに${moreCount}件を見る</button>`:''}</div>`:'';
  return `<h3 class="learning-heading">${esc(topic.title)}</h3><p class="learning-intro">同じ論点の動きを、直接の続報と関連事例に分けて表示</p>${directHtml}${othersHtml}`;
 }
 function renderMap(data,feed,id,expandedRoles=null){
  const entry=data.articles[id],topic=data.topics[entry.topic],groups=mapGroups(data,feed,id),height=Math.max(160,groups.length*80),mid=height/2;
  const nodes=groups.map((g,i)=>{const y=i*80+6,row=g.items[0],name=row.short_title.split('：')[0],current=g.key===entry.role;return `<path class="learning-map-line" d="M128 ${mid} C152 ${mid},152 ${y+31},174 ${y+31}"/><a href="#learning-group-${esc(id)}-${esc(g.key)}" data-learning-group="${esc(g.key)}" aria-label="${esc(g.label+'：'+g.items.length+'記事から選ぶ')}"><rect class="learning-map-node ${current?'is-current':''}" x="174" y="${y}" width="182" height="62" rx="12"/><text class="learning-map-role" x="187" y="${y+24}">${esc(g.label)}</text><text class="learning-map-name" x="187" y="${y+45}">${esc(name.length>13?name.slice(0,12)+'…':name)}</text><text class="learning-map-count" x="343" y="${y+45}" text-anchor="end">${g.items.length}記事 ›</text></a>`;}).join('');
  const groupHtml=groups.map(g=>{
   const isCurrentRole=g.key===entry.role;
   const isRoleExpanded=Boolean(expandedRoles&&expandedRoles.has(g.key));
   const isOpen=isCurrentRole||isRoleExpanded;
   let visible=isRoleExpanded?g.items:g.items.slice(0,MAX_ROLE_PREVIEW);
   if(!isRoleExpanded&&isCurrentRole&&!visible.some(r=>r.id===id)){
    const cur=g.items.find(r=>r.id===id);
    if(cur)visible=[...visible.slice(0,MAX_ROLE_PREVIEW-1),cur];
   }
   const remaining=Math.max(0,g.items.length-visible.length);
   const moreBtn=remaining?`<button type="button" class="learning-more-btn" data-learning-expand-role="${esc(g.key)}">残り${remaining}件を表示（全${g.items.length}件）</button>`:'';
   return `<details class="learning-map-group" id="learning-group-${esc(id)}-${esc(g.key)}" data-learning-role="${esc(g.key)}" ${isOpen?'open':''}><summary>${esc(g.label)}<span>${g.items.length}記事</span></summary>${visible.map(r=>link(r,r.id===id?'is-current':'')).join('')}${moreBtn}</details>`;
  }).join('');
  return `<h3 class="learning-heading">${esc(topic.title)}</h3><p class="learning-intro">${esc(topic.description)}</p><svg class="learning-map" viewBox="0 0 360 ${height}" role="group" aria-labelledby="map-title-${esc(id)}"><title id="map-title-${esc(id)}">${esc(topic.title+'。各視点の記事一覧から選べます。')}</title>${nodes}<rect class="learning-map-center" x="2" y="${mid-38}" width="126" height="76" rx="15"/><text class="learning-map-center-text" x="65" y="${mid-6}" text-anchor="middle">${esc(topic.center[0])}</text><text class="learning-map-center-text" x="65" y="${mid+17}" text-anchor="middle">${esc(topic.center[1])}</text></svg><div class="learning-map-index">${groupHtml}</div>`;
 }
 function render({data,feed,id,active='',hasQuiz=false,quizHTML='',expandedRoles=null,timelineExpanded=false}){
  const hasLearning=Boolean(data?.articles?.[id]&&data?.topics?.[data.articles[id].topic]);
  const kinds=[];
  if(hasQuiz)kinds.push(['quiz','quiz2']);
  if(hasLearning){kinds.push(['timeline','続報']);kinds.push(['map','つながり']);}
  if(!kinds.some(([kind])=>kind===active))active='';
  const labels={quiz:'quiz2：仕組みと実務判断の2問',timeline:'続報と関連記事',map:'記事のつながり'};
  const content=active==='timeline'&&hasLearning?renderTimeline(data,feed,id,timelineExpanded):active==='map'&&hasLearning?renderMap(data,feed,id,expandedRoles):active==='quiz'&&hasQuiz?quizHTML:'';
  return `<section class="article-learning" data-learning-article="${esc(id)}"><div class="learning-tools" aria-label="記事から学ぶ">${kinds.map(([kind,label])=>`<button type="button" class="learning-tool ${active===kind?'is-active':''}" data-learning-action="toggle" data-learning-panel="${kind}" aria-label="${labels[kind]}" aria-expanded="${active===kind}" aria-controls="learning-pane-${esc(id)}">${icon(kind)}<span>${label}</span></button>`).join('')}</div><div class="learning-pane ${active==='quiz'?'is-quiz':''}" id="learning-pane-${esc(id)}" ${active?'':'hidden'}>${content}</div></section>`;
 }
 return {timeline,mapGroups,render};
});
