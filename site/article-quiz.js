(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.ArticleQuiz=api;})(globalThis,function(){
 const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 function attempted(saved){return Array.isArray(saved?.answers)&&saved.answers.some(Number.isInteger);}
 function activeQuiz(quiz,saved){
  if(attempted(saved)&&saved.snapshot?.revision===saved.revision&&saved.snapshot.questions?.length===2)return saved.snapshot;
  return quiz;
 }
 function progress(quiz,saved){
  const active=activeQuiz(quiz,saved),hasAttempt=attempted(saved);
  if(hasAttempt&&saved.revision!==active.revision)return {revision:saved.revision,index:saved.index===1?1:0,answers:[...(saved.answers||[])],locked:true};
  const old=saved?.revision===active.revision?saved:{};
  return {revision:active.revision,index:old.index===1?1:0,answers:active.questions.map((q,i)=>Number.isInteger(old.answers?.[i])&&old.answers[i]>=0&&old.answers[i]<q.options.length?old.answers[i]:null),snapshot:{revision:active.revision,questions:active.questions}};
 }
 function answer(quiz,saved,choice){const state=progress(quiz,saved),active=activeQuiz(quiz,state),q=active.questions[state.index];if(state.locked||state.answers[state.index]!==null||!Number.isInteger(choice)||choice<0||choice>=q.options.length)return state;state.answers[state.index]=choice;return state;}
 function next(quiz,saved){const state=progress(quiz,saved);if(!state.locked&&state.answers[state.index]!==null&&state.index<1)state.index++;return state;}
 function result(quiz,saved){
  const state=progress(quiz,saved),active=activeQuiz(quiz,state),answered=state.answers.filter(Number.isInteger).length;
  return {answered,complete:answered===2,correct:state.locked?null:state.answers.reduce((n,value,i)=>n+(Number.isInteger(value)&&value===active.questions[i]?.correct?1:0),0),locked:!!state.locked};
 }
 function renderBadge(quiz,saved){
  if(!quiz||!attempted(saved))return '';
  const score=result(quiz,saved);
  if(score.locked)return '<span class="quiz-achievement is-complete" aria-label="回答済み">✓ 回答済み</span>';
  if(!score.complete)return `<span class="quiz-achievement is-progress" aria-label="2問中${score.answered}問に回答"><span aria-hidden="true">◔</span> ${score.answered}/2問</span>`;
  const full=score.correct===2,cls=full?'is-perfect':score.correct===1?'is-one':'is-complete';
  return `<span class="quiz-achievement ${cls}" aria-label="${full?'全問正解、満点':`${score.correct}問正解、回答完了`}"><span aria-hidden="true">${full?'🏆':'✓'}</span><span>${score.correct}/2</span>${full?'<span class="quiz-sparkle" aria-hidden="true">✦</span>':''}</span>`;
 }
 function render(id,quiz,saved,isOpen){
  if(!quiz)return '';
  const state=progress(quiz,saved),active=activeQuiz(quiz,state),score=result(quiz,saved);
  const action=(name,label,cls='')=>`<button type="button" class="${cls}" data-quiz-action="${name}">${label}</button>`;
  const finish=score.complete&&!score.locked?`<div class="quiz-finish ${score.correct===2?'is-perfect':score.correct===1?'is-one':'is-complete'}" role="status"><span class="quiz-finish-icon" aria-hidden="true">${score.correct===2?'🏆':'✓'}</span><div><strong>${score.correct===2?'全問正解':`${score.correct}問正解`}</strong><span>${score.correct} / 2</span></div>${score.correct===2?'<span class="quiz-finish-sparkle" aria-hidden="true">✦</span>':''}</div>`:'';
  if(!isOpen)return `<section class="quiz-box" data-quiz-article="${esc(id)}">${action('open',`<span>${score.complete||score.locked?'結果を見る':score.answered?'続きの問題へ':'quiz2'}</span><span aria-hidden="true">›</span>`,'quiz-start')}</section>`;
  if(state.locked)return `<section class="quiz-box is-open" data-quiz-article="${esc(id)}"><div class="quiz-toolbar"><span>回答済み</span>${action('close','閉じる','quiz-text-button')}</div></section>`;
  const q=active.questions[state.index],selected=state.answers[state.index],answered=selected!==null,correct=answered&&selected===q.correct;
  const options=q.options.map((option,i)=>`<button type="button" class="quiz-option${answered&&i===q.correct?' is-correct':''}${answered&&i===selected&&i!==q.correct?' is-selected-wrong':''}" data-quiz-action="answer" data-choice="${i}" aria-pressed="${i===selected}" ${answered?'disabled':''}><span class="quiz-letter">${'ABCD'[i]}</span><span>${esc(option)}</span>${answered&&i===q.correct?'<span class="quiz-mark" aria-label="正解">✓</span>':''}</button>`).join('');
  const allReasons=answered?q.options.map((opt,i)=>{
   const tag=i===q.correct?'正解':i===selected?'選択':'';
   const cls=i===q.correct?'is-correct':i===selected?'is-wrong':'';
   const reason=Array.isArray(q.optionReasons)?q.optionReasons[i]:'';
   return `<li class="${cls}"><div class="quiz-reason-head"><span class="quiz-letter">${'ABCD'[i]}</span><span>${esc(opt)}</span>${tag?`<em>${tag}</em>`:''}</div>${reason?`<p>${esc(reason)}</p>`:''}</li>`;
  }).join(''):'';
  const otherReasons=answered?`<details class="quiz-other-reasons"><summary>他の選択肢の解説を見る</summary><ul class="quiz-reasons-list">${allReasons}</ul></details>`:'';
  const explanation=answered?`<div class="quiz-explanation" data-quiz-result tabindex="-1" role="status"><strong>${correct?'正解':`正解は ${'ABCD'[q.correct]}`}</strong><p>${esc(q.optionReasons[selected])}</p><p>${esc(q.explanation)}</p>${otherReasons}</div><div class="quiz-bottom">${state.index===1?action('previous','‹ 前の問題','quiz-text-button'):''}${state.index===0?action('next','次の問題 <span aria-hidden="true">›</span>','quiz-next'):''}</div>`:'';
  return `<section class="quiz-box is-open" data-quiz-article="${esc(id)}">${finish}<div class="quiz-toolbar"><span>${state.index+1} / 2</span>${action('close','閉じる','quiz-text-button')}</div><h3 class="quiz-question" id="quiz-question-${esc(id)}">${esc(q.prompt)}</h3><div class="quiz-options" role="group" aria-labelledby="quiz-question-${esc(id)}">${options}</div>${explanation}</section>`;
 }
 return {progress,answer,next,result,renderBadge,render};
});
