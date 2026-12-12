const STORAGE_KEY_PREFIX = "ai-news-editorial-room-v8:";
const DEFAULT_CHAT_API_BASE = "https://tame-nv.tail3eb17b.ts.net";
const people = {
  synline: { name:"Synline", reading:"シンライン", role:"協働境界設計官", avatar:"synline", persona:"中堅男性。静かで慎重だが、委任を狭めるだけの保守派ではない。", profile:"人が目的を握ったまま、AIに渡す作業・判断・実行の範囲を設計する。失敗を止め、戻せる条件まで決める。", question:"どの条件なら、どこまで任せられるか。", roots:"Human-Centered AI／自動化の水準／自動化のアイロニー" },
  varen: { name:"Varen", reading:"ヴァレン", role:"人間価値探究官", avatar:"varen", persona:"中堅女性。抽象論を、実際の仕事と経験へ落とし込む。", profile:"AI時代に希少になる選択、問い、責任、関係、意味、熟達の価値を探る。人に残すこと自体を美化しない。", question:"人が担うことで何が生まれるか。", roots:"Capability Approach／自己決定理論／意味ある仕事" },
  reflow: { name:"Reflow", reading:"リフロー", role:"知識循環設計官", avatar:"reflow", persona:"若い男性。軽快だが落ち着き、会話から次に使える知識を拾う。", profile:"経験を共有し、共同体で確かめ、再利用して次の実践へ戻す循環をつくる。", question:"誰が、いつ、どう再利用し、更新するか。", roots:"知識創造理論・SECI／実践共同体／組織学習" },
  sivarc: { name:"Sivarc", reading:"シヴァルク", role:"SI価値構造官", avatar:"sivarc", persona:"ベテラン男性。契約、工程、責任、再利用、採算を一体で見る。", profile:"SIとビジネスの価値構造を分解し、顧客成果・責任・価格・共通資産・個別対応の組み替え余地を示す。", question:"価値、責任、対価は同じ主体と工程に対応しているか。", roots:"取引費用経済学／価値連鎖／モジュラリティ" },
  carvia: { name:"Carvia", reading:"カーヴィア", role:"キャリア更新官", avatar:"carvia", persona:"若い女性。柔らかく話すが、学ぶだけでなく手放す判断も問う。", profile:"学習・実践・転換・廃棄を組み合わせ、スキルの寿命が短い時代のキャリアを更新可能にする。", question:"何を学び、何をやめ、実務のどんな成果へつなぐか。", roots:"Working Identity／Career Construction／経験学習" },
  polara: { name:"Polara", reading:"ポララ", role:"制度構造官", avatar:"polara", persona:"ベテラン女性。個人の努力では解けない条件を、権限と救済まで見て考える。", profile:"行動を責める前に、規則・誘因・アクセス・負担配分・異議申立ての仕組みを検査する。", question:"誰がルールを決め、誰が不利益を受け、どう異議を出せるか。", roots:"制度分析／制度論／Code is Law" }
};
const speechStyles = {
  synline:"落ち着いた丁寧語で場をまとめる。絵文字は控えめ。",
  varen:"丁寧語で、人への影響や経験をやわらかく問いかける。絵文字は控えめ。",
  reflow:"丁寧語で短くテンポよく、発見や出典を共有する。🔎📎をよく使う。",
  sivarc:"実務・責任・採算を率直な口語で並べる。絵文字は控えめ。",
  carvia:"丁寧語で学びや変化を前向きに話す。🌱✨をよく使う。",
  polara:"権限・制度・負担を穏やかな口語で問い直す。絵文字は控えめ。"
};

function resolveChatApiBase(){
  const override = new URLSearchParams(location.search).get("api");
  if(override && (location.hostname === "127.0.0.1" || location.hostname === "localhost")){
    try{
      const url = new URL(override);
      if(url.hostname === "127.0.0.1" || url.hostname === "localhost") return url.origin;
    }catch{}
  }
  return DEFAULT_CHAT_API_BASE;
}
const CHAT_API_BASE = resolveChatApiBase();

function safeText(value){return String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"}[c]));}
function avatarSvg(kind){return '<span class="avatar-art avatar-art--'+safeText(kind)+'" aria-hidden="true"></span>';}
function articleBackUrl(id){return id ? `../?article=${encodeURIComponent(id)}` : "../";}

function renderMessage(m){
  if(m.agent==="user") return '<article class="message user" data-id="'+safeText(m.id)+'"><div class="message-body"><div class="bubble"><p>'+safeText(m.text)+'</p></div></div></article>';
  const p=people[m.agent]||people.synline;
  const who='<div class="sender"><strong>'+safeText(p.name)+'</strong><span class="role">'+safeText(p.role)+'</span><time class="time">'+safeText(m.time||"")+'</time></div>';
  const link=m.link&&m.link.url?'<div class="source-links"><a class="source-link" href="'+safeText(m.link.url)+'" target="_blank" rel="noopener noreferrer">'+safeText(m.link.label||"出典を開く")+' ↗</a></div>':"";
  return '<article class="message" data-id="'+safeText(m.id)+'" data-agent="'+safeText(m.agent)+'"><button class="message-avatar profile-avatar" type="button" data-member-profile="'+safeText(m.agent)+'" aria-label="'+safeText(p.name)+'のプロフィール" title="'+safeText(p.name)+'のプロフィール">'+avatarSvg(p.avatar)+'</button><div class="message-body">'+who+'<div class="bubble"><p>'+safeText(m.text||"")+'</p>'+link+'</div></div></article>';
}

function conversationKey(article){return STORAGE_KEY_PREFIX+encodeURIComponent(article?.id||"latest");}
function loadMessages(article){
  try{
    const saved=JSON.parse(localStorage.getItem(conversationKey(article))||"null");
    if(Array.isArray(saved)&&saved.length){
      if(saved.some(m=>m.agent==="user"||(m.agent&&m.text&&!String(m.id||"").startsWith("opening-error-"))))return saved;
    }
  }catch{}
  return null;
}

let messages=[];
let activeConversationKey=null;
let currentArticle=null;
let openingsCatalog={};
let targetAgent="";
let backendOnline=false;
let sending=false;
let toastTimer;

const messagesEl=document.getElementById("messages");
const threadEl=document.getElementById("thread");
const typing=document.getElementById("typing");
const typingLabel=document.getElementById("typingLabel");
const input=document.getElementById("messageInput");
const composer=document.querySelector(".composer");
const sendButton=document.getElementById("sendButton");
const offlineBar=document.getElementById("offlineBar");
const reconnectButton=document.getElementById("reconnectButton");
const dateLabel=document.getElementById("todayLabel");
const sessionBadge=document.getElementById("sessionBadge");
const sessionStatusText=document.getElementById("sessionStatusText");

function persist(){if(!activeConversationKey)return;try{localStorage.setItem(activeConversationKey,JSON.stringify(messages.slice(-80)));}catch{}}
function renderAll(){messagesEl.innerHTML=messages.map(renderMessage).join("");scrollBottom();}
function appendMessage(message){messages.push(message);persist();messagesEl.insertAdjacentHTML("beforeend",renderMessage(message));scrollBottom();}
function scrollBottom(){requestAnimationFrame(()=>{threadEl.scrollTop=threadEl.scrollHeight;});}
function showToast(message){let el=document.querySelector(".toast");if(!el){el=document.createElement("div");el.className="toast";el.setAttribute("role","status");document.body.appendChild(el);}el.textContent=message;el.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove("show"),2300);}
function currentTime(){return new Intl.DateTimeFormat("ja-JP",{timeZone:"Asia/Tokyo",hour:"2-digit",minute:"2-digit",hour12:false}).format(new Date());}
function typingOn(label="返答を考え中…"){typingLabel.textContent=label;typing.hidden=false;scrollBottom();}
function typingOff(){typing.hidden=true;}
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));

function setBackendState(online){
  backendOnline=online;
  sessionBadge.classList.toggle("is-live",online);
  sessionStatusText.textContent=online?"オンライン・質問可":"記事について話す";
  offlineBar.hidden=online;
  input.disabled=!online;
  sendButton.disabled=!online||!input.value.trim();
  input.placeholder=online?(targetAgent?`${people[targetAgent].name}に聞く`:"質問を入力"):"PC起動時に質問可";
  resizeInput();
}

async function probeBackend(){
  let timer;
  try{
    const response=await Promise.race([
      fetch(`${CHAT_API_BASE}/health`,{mode:"cors",credentials:"omit",cache:"no-store"}),
      new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error("timeout")),2400);})
    ]);
    clearTimeout(timer);
    if(!response.ok)return false;
    const status=await response.json();
    return Boolean(status?.ready);
  }catch{
    clearTimeout(timer);
    return false;
  }
}

async function loadData(){
  try{
    const [feedRes,openRes]=await Promise.all([
      fetch("../feeds/latest.json",{cache:"no-store"}),
      fetch("../feeds/editorial-openings.json",{cache:"no-store"}).catch(()=>null)
    ]);
    if(!feedRes.ok)return null;
    const feed=await feedRes.json();
    if(openRes&&openRes.ok){
      const openData=await openRes.json();
      openingsCatalog=openData?.articles||{};
    }
    const requestedId=new URLSearchParams(location.search).get("article");
    const item=(requestedId?feed.articles?.find(entry=>String(entry.id||"")===requestedId):null)||feed.articles?.[0];
    if(!item)return null;
    const body=String(item.reader_markdown||"").slice(0,22000);
    const sources=[...body.matchAll(/\[[^\]]+\]\((https:\/\/[^)]+)\)/g)].map(match=>match[1]);
    let imageUrl="";
    if(item.infographic_url){
      const rawImg=String(item.infographic_url);
      imageUrl=rawImg.startsWith("./")?"../"+rawImg.slice(2):rawImg;
    }
    currentArticle={
      id:String(item.id||""),
      issueDate:feed.issueDate||"",
      title:item.title||feed.issueTitle||"AIニュース",
      category:item.category||"AIニュース",
      publishedAt:item.publishedAt||item.sourceDate||"",
      imageUrl,
      body,
      sources:[...new Set(sources)].slice(0,10)
    };
    return currentArticle;
  }catch{return null;}
}

function renderArticleHeader(article){
  const backUrl=articleBackUrl(article?.id);
  document.getElementById("backToArticleLink").href=backUrl;
  document.getElementById("articleContextReturn").href=backUrl;
  const card=document.getElementById("articleContextCard");
  if(!article){card.hidden=true;return;}
  card.hidden=false;
  document.getElementById("articleContextMeta").textContent=[article.publishedAt,article.category].filter(Boolean).join(" · ");
  document.getElementById("articleContextTitle").textContent=article.title;
  const thumb=document.getElementById("articleContextThumb");
  if(article.imageUrl){
    thumb.src=article.imageUrl;
    thumb.alt=article.title;
    thumb.hidden=false;
    thumb.onerror=()=>{thumb.hidden=true;};
  }else thumb.hidden=true;
  renderDynamicTopics(article);
}

function renderDynamicTopics(article){
  const shortTitle=String(article.title||"この記事").replace(/^[【「]?|[」】]?$/g,"").slice(0,26);
  const prompts=[
    {label:"仕組みをかみ砕く",prompt:`「${shortTitle}」の技術や仕組みを、要点3つで分かりやすく整理してください。`},
    {label:"SI・業務への影響",prompt:`この記事の内容を日本のSI・AI案件へ活かすなら、設計や契約の何を見直すべきですか？`},
    {label:"落とし穴と境界",prompt:`この仕組みを取り入れるときに見落としやすいリスクや、人へ戻すべき判断はどこですか？`},
    {label:"明日からの一歩",prompt:`今の開発・運用現場が明日から準備できる小さな検証アクションは何ですか？`}
  ];
  const container=document.getElementById("topicOptions");
  container.innerHTML=prompts.map(p=>`<button data-prompt="${safeText(p.prompt)}" type="button">${safeText(p.label)}</button>`).join("")+
    `<a class="topic-link" href="${safeText(articleBackUrl(article.id))}">AIニュースの記事へ戻る ↗</a>`;
}

function preGeneratedOpening(article){
  const rec=openingsCatalog?.[article?.id];
  if(!rec||!Array.isArray(rec.messages)||!rec.messages.length)return null;
  return rec.messages.map((item,index)=>({
    id:`opening-${article.id}-${index}`,
    agent:item.agent,
    text:item.text,
    link:item.link||null,
    time:""
  }));
}

async function fetchLiveOpening(article){
  const opening=await fetch(`${CHAT_API_BASE}/chat`,{
    method:"POST",
    mode:"cors",
    credentials:"omit",
    cache:"no-store",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify({
      kind:"opening",
      message:"選択中の記事を読み、6人それぞれが担当の視点から率直な感想を一度ずつ話してください。",
      history:[],
      article
    })
  });
  if(!opening.ok)throw new Error("opening unavailable");
  const result=await opening.json();
  const expected=Object.keys(people),seen=(result.messages||[]).map(item=>item.agent);
  if(seen.length!==expected.length||expected.some(id=>!seen.includes(id))||new Set(seen).size!==expected.length)throw new Error("opening incomplete");
  return result.messages.map((item,index)=>({id:`opening-${article.id}-${index}`,agent:item.agent,text:item.text,link:item.link||null,time:currentTime()}));
}

async function initializeEditorial(){
  setBackendState(false);
  dateLabel.textContent=new Intl.DateTimeFormat("ja-JP",{timeZone:"Asia/Tokyo",year:"numeric",month:"long",day:"numeric"}).format(new Date());
  const article=await loadData();
  if(!article){
    messages=[{id:"no-article",agent:"synline",time:"",text:"記事データを開けませんでした。AIニュース一覧から記事を選び直してください。"}];
    renderAll();
    return;
  }
  renderArticleHeader(article);
  activeConversationKey=conversationKey(article);
  messages=loadMessages(article)||preGeneratedOpening(article)||[];
  if(messages.length){persist();renderAll();}

  const ready=await probeBackend();
  setBackendState(ready);
  if(!messages.length){
    if(ready){
      typingOn("6人が記事を読んでいます…");
      try{
        messages=await fetchLiveOpening(article);
        persist();renderAll();
      }catch{
        messages=[{id:`opening-error-${article.id}`,agent:"synline",time:"",text:"初回コメントの生成に失敗しました。少し待ってから「最初から」を押してください。"}];
        renderAll();
      }finally{typingOff();}
    }else{
      messages=[{id:`offline-${article.id}`,agent:"synline",time:"",text:"この記事の事前コメントはまだ用意されていません。自宅PCが起動しているときに開くと、6人の初回感想と対話を生成できます。"}];
      renderAll();
    }
  }
}

async function sendMessage(text){
  const content=text.trim();
  if(!content||sending)return;
  if(!backendOnline){showToast("自宅PCとの接続後に送信できます");return;}
  sending=true;sendButton.disabled=true;
  const history=messages.slice(-18).map(({agent,text})=>({agent,text}));
  const displayContent=targetAgent?`@${people[targetAgent].name} ${content}`:content;
  appendMessage({id:`u-${Date.now()}`,agent:"user",text:displayContent,time:currentTime()});
  input.value="";resizeInput();
  typingOn(targetAgent?`${people[targetAgent].name}たちが考え中…`:"メンバーが返答を考え中…");
  try{
    const response=await fetch(`${CHAT_API_BASE}/chat`,{
      method:"POST",
      mode:"cors",
      credentials:"omit",
      cache:"no-store",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({kind:"reply",message:content,targetAgent:targetAgent||null,history,article:currentArticle})
    });
    if(!response.ok)throw new Error("reply unavailable");
    const result=await response.json();
    if(!Array.isArray(result.messages)||!result.messages.length)throw new Error("empty reply");
    for(const reply of result.messages){
      await delay(380);
      typingOff();
      appendMessage({...reply,id:`a-${Date.now()}-${Math.random().toString(16).slice(2)}`,time:currentTime()});
      if(reply!==result.messages[result.messages.length-1])typingOn();
    }
  }catch{
    typingOff();
    const stillUp=await probeBackend();
    setBackendState(stillUp);
    appendMessage({id:`a-${Date.now()}`,agent:"synline",text:"今は返事を返せませんでした。少し待ってから、もう一度送ってください。",time:currentTime()});
  }finally{
    typingOff();sending=false;
    sendButton.disabled=!backendOnline||!input.value.trim();
    if(backendOnline)input.focus({preventScroll:true});
  }
}

function resizeInput(){
  input.style.height="46px";
  if(input.scrollHeight>46){
    input.style.height=Math.min(input.scrollHeight,120)+"px";
  }
}
function syncVisualViewport(){const viewport=window.visualViewport;if(!viewport)return;document.documentElement.style.setProperty("--app-height",`${viewport.height}px`);document.documentElement.style.setProperty("--viewport-offset-top",`${viewport.offsetTop}px`);}
function openDialog(id){const dialog=document.getElementById(id);dialog.showModal();if(id==="membersDialog"){dialog.scrollTop=0;dialog.querySelector("h2").focus({preventScroll:true});}}
function closeDialog(id){document.getElementById(id).close();}
function showAllMembers(){
  const dialog=document.getElementById("membersDialog");
  document.getElementById("memberDialogTitle").textContent="6人の編集部メンバー";
  document.querySelectorAll("#memberList .member").forEach(m=>{m.hidden=false;m.classList.remove("member-detail");});
  document.getElementById("showAllMembers").hidden=true;
  if(!dialog.open)openDialog("membersDialog");
}
function showMemberProfile(id){
  const person=people[id],selected=document.querySelector(`#memberList .member[data-member-id="${CSS.escape(id)}"]`);
  if(!person||!selected)return;
  document.getElementById("memberDialogTitle").textContent=person.name;
  document.querySelectorAll("#memberList .member").forEach(m=>{m.hidden=m!==selected;m.classList.toggle("member-detail",m===selected);});
  document.getElementById("showAllMembers").hidden=false;
  openDialog("membersDialog");
}

async function restartMeeting(){
  closeDialog("menuDialog");
  if(!currentArticle)return;
  const preset=preGeneratedOpening(currentArticle);
  if(preset){
    messages=preset;persist();renderAll();
    showToast("会話を初期状態に戻しました");
    return;
  }
  if(backendOnline){
    messages=[];renderAll();
    typingOn("6人が記事を読み直しています…");
    try{
      messages=await fetchLiveOpening(currentArticle);
      persist();renderAll();
    }catch{
      messages=[{id:`opening-error-${currentArticle.id}`,agent:"synline",time:"",text:"最初の感想を読み込めませんでした。"}];
      renderAll();
    }finally{typingOff();}
  }else{
    showToast("オフラインのため再取得できません");
  }
}

document.getElementById("targetChips").addEventListener("click",event=>{
  const chip=event.target.closest("button[data-target-agent]");
  if(!chip)return;
  targetAgent=chip.dataset.targetAgent||"";
  document.querySelectorAll("#targetChips .target-chip").forEach(btn=>{
    const active=(btn.dataset.targetAgent||"")===targetAgent;
    btn.classList.toggle("is-selected",active);
    btn.setAttribute("aria-pressed",String(active));
  });
  setBackendState(backendOnline);
});

reconnectButton.addEventListener("click",async()=>{
  reconnectButton.disabled=true;reconnectButton.textContent="確認中…";
  const ok=await probeBackend();
  setBackendState(ok);
  reconnectButton.disabled=false;reconnectButton.textContent="再接続";
  showToast(ok?"自宅PCへ接続しました":"まだ接続できません。PC起動を確認してください");
});

document.getElementById("sendButton").addEventListener("click",()=>sendMessage(input.value));
input.addEventListener("input",()=>{resizeInput();sendButton.disabled=!backendOnline||!input.value.trim();});
input.addEventListener("focus",syncVisualViewport);
window.addEventListener("resize",syncVisualViewport);
window.visualViewport?.addEventListener("resize",syncVisualViewport);
window.visualViewport?.addEventListener("scroll",syncVisualViewport);
input.addEventListener("keydown",event=>{if(event.key==="Enter"&&!event.shiftKey&&!event.isComposing){event.preventDefault();sendMessage(input.value);}});
document.getElementById("menuButton").addEventListener("click",()=>openDialog("menuDialog"));
document.getElementById("topicButton").addEventListener("click",()=>openDialog("topicDialog"));
document.getElementById("groupButton").addEventListener("click",showAllMembers);
document.querySelectorAll("[data-member-profile]").forEach(btn=>btn.addEventListener("click",()=>showMemberProfile(btn.dataset.memberProfile)));
messagesEl.addEventListener("click",event=>{const btn=event.target.closest("button[data-member-profile]");if(btn)showMemberProfile(btn.dataset.memberProfile);});
document.getElementById("showAllMembers").addEventListener("click",showAllMembers);
document.getElementById("aboutButton").addEventListener("click",()=>{closeDialog("menuDialog");showAllMembers();});
document.getElementById("replayButton").addEventListener("click",restartMeeting);
document.getElementById("resetButton").addEventListener("click",restartMeeting);
document.querySelectorAll("[data-close]").forEach(btn=>btn.addEventListener("click",()=>closeDialog(btn.dataset.close)));
document.getElementById("topicOptions").addEventListener("click",event=>{
  const btn=event.target.closest("button[data-prompt]");
  if(!btn)return;
  closeDialog("topicDialog");
  if(!backendOnline){showToast("自宅PC起動中に質問を送信できます");return;}
  sendMessage(btn.dataset.prompt);
});
document.querySelectorAll("dialog").forEach(dialog=>dialog.addEventListener("click",event=>{if(event.target===dialog)dialog.close();}));

// Voice input (shown only when browser supports Web Speech API)
const SpeechRec=window.SpeechRecognition||window.webkitSpeechRecognition;
const micButton=document.getElementById("micButton");
if(SpeechRec){
  micButton.hidden=false;
  let rec=null,listening=false;
  micButton.addEventListener("click",()=>{
    if(!backendOnline){showToast("自宅PC接続中のみ利用できます");return;}
    if(listening&&rec){rec.stop();return;}
    rec=new SpeechRec();
    rec.lang="ja-JP";
    rec.interimResults=false;
    listening=true;
    micButton.classList.add("is-listening");
    rec.onresult=e=>{
      const transcript=e.results?.[0]?.[0]?.transcript||"";
      if(transcript){
        input.value=(input.value?input.value+" ":"")+transcript;
        resizeInput();
        sendButton.disabled=!backendOnline||!input.value.trim();
      }
    };
    rec.onerror=()=>{showToast("音声を取得できませんでした");};
    rec.onend=()=>{listening=false;micButton.classList.remove("is-listening");};
    rec.start();
  });
}

document.getElementById("memberList").innerHTML=Object.entries(people).map(([key,p])=>'<article class="member" data-member-id="'+safeText(key)+'"><span class="avatar">'+avatarSvg(p.avatar)+'</span><div class="member-main"><div class="member-heading"><strong>'+safeText(p.name)+'</strong><span>'+safeText(p.reading)+'</span></div><div class="member-role">'+safeText(p.role)+'</div><div class="member-persona">'+safeText(p.persona)+'</div><div class="member-voice">話し方：'+safeText(speechStyles[key])+'</div><p>'+safeText(p.profile)+'</p><div class="member-question">着眼点：'+safeText(p.question)+'</div><div class="member-roots">背景の知：'+safeText(p.roots)+'</div></div></article>').join("");

let installPrompt=null;
window.addEventListener("beforeinstallprompt",event=>{event.preventDefault();installPrompt=event;document.getElementById("installButton").hidden=false;});
document.getElementById("installButton").addEventListener("click",async()=>{if(!installPrompt){showToast("ブラウザの共有メニューからホーム画面に追加できます");return;}installPrompt.prompt();await installPrompt.userChoice;installPrompt=null;document.getElementById("installButton").hidden=true;closeDialog("menuDialog");});
if("serviceWorker" in navigator){window.addEventListener("load",()=>navigator.serviceWorker.register("../service-worker.js").catch(()=>{}));}
initializeEditorial();
