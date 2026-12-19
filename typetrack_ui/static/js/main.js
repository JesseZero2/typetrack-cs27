import {wpm,count,change,variance,dateTime,eligibility,character} from './format.js';
import {initPipeline} from './pipeline.js';
import {request,refreshCsrf,logout,q,pathId,listAll,csvResponse} from './api.js';
import {$,$$,formValues,unwrap,object,rows,pick,show,percent,el,message,report,metrics,table,options,action,submit,chart,classLabel,studentName,demoName,attemptColumns,rankColumns} from './dom.js';
import {saveAttempt,initTyping} from './typing.js';
// Integration stabilization: Codex, for Jesse. Preserve backend scoring and Member 3's UI.
// Activity: client-side dictionary pronunciation with the browser Web Speech API.
const page=document.body.dataset.page,required=document.body.dataset.requiredRole,preview=document.body.dataset.preview==='true';
let speechSequence=0;
const speechAvailable=()=>typeof window!=='undefined'&&'speechSynthesis' in window&&typeof window.SpeechSynthesisUtterance==='function';
const englishVoice=synth=>{const voices=typeof synth.getVoices==='function'?(synth.getVoices()??[]):[];const english=voices.filter(v=>/^en([-_]|$)/i.test(v?.lang??''));return english.find(v=>/^en-US$/i.test(v.lang)&&v.localService)||english.find(v=>/^en-US$/i.test(v.lang))||english.find(v=>v.localService)||english[0]||null;};
function stopDictionarySpeech(){speechSequence++;const synth=window?.speechSynthesis;if(synth&&typeof synth.cancel==='function'){try{synth.cancel();}catch{}}}
function speakDictionaryWord(word,status){
 if(!speechAvailable()){status.textContent='Speech is not supported in this browser.';return;}
 const synth=window.speechSynthesis;stopDictionarySpeech();const seq=speechSequence;
 const utterance=new window.SpeechSynthesisUtterance(word);
 utterance.lang='en-US';utterance.rate=0.9;const voice=englishVoice(synth);if(voice)utterance.voice=voice;
 const update=text=>{if(seq===speechSequence)status.textContent=text;};
 utterance.onstart=()=>update(`Speaking “${word}”…`);
 utterance.onend=()=>update('Pronunciation finished.');
 utterance.onerror=event=>update(event?.error==='canceled'||event?.error==='interrupted'?'Pronunciation stopped.':'Pronunciation could not be played on this device.');
 update('Preparing pronunciation…');
 try{synth.speak(utterance);}catch{update('Pronunciation could not be played on this device.');}
}
async function lookupDictionary({word}){
 stopDictionarySpeech();
 if(preview)throw new Error('Dictionary API not connected.');
 const d=object(await request(`/api/dictionary/${pathId(word.trim())}`),'dictionary','entry');
 const out=$('#dictionary-output');
 const shownWord=String(d.word??word);
 const headingRow=el('div',null,'dictionary-word-row');
 headingRow.append(el('h3',shownWord));
 const speakButton=el('button','◇ Pronounce','outline small dictionary-speak');
 speakButton.type='button';
 speakButton.setAttribute('aria-label',`Pronounce ${shownWord}`);
 const speechStatus=el('span',null,'dictionary-speech-status');
 speechStatus.setAttribute('role','status');
 speechStatus.setAttribute('aria-live','polite');
 if(speechAvailable()){
  speakButton.addEventListener('click',()=>speakDictionaryWord(shownWord,speechStatus));
 }else{
  speakButton.disabled=true;
  speechStatus.textContent='Speech is not supported in this browser.';
 }
 headingRow.append(speakButton);
 let defs=rows(d,'definitions');
 if(!defs.length&&Array.isArray(d.meanings))defs=d.meanings.flatMap(m=>m.definitions??[]);
 out.replaceChildren(headingRow,el('p',d.phonetic??''),speechStatus);
 for(const item of defs.slice(0,3))out.append(el('p',typeof item==='string'?item:pick(item,'definition','text')));
 out.append(el('p',`Source: ${show(pick(d,'source','provider'))} · Cached: ${show(d.cached)} · Stale: ${show(d.stale)}`));
}
const fail=e=>report('#global-notice',e), userRole=u=>String(u.role??'').toLowerCase();
const dashboard=role=>role==='student'?'/student/dashboard':role==='instructor'?'/instructor/dashboard':null;
const classes=()=>listAll('/api/classes');
const classPath=(id,part)=>`/api/classes/${pathId(id)}/${part}`;
const progressMetrics=d=>{const s=object(d,'summary','statistics');return [['Best speed',pick(s,'best_wpm','max_wpm'),'WPM'],['Average accuracy',pick(s,'average_accuracy','avg_accuracy','mean_accuracy'),'%'],['Completed attempts',pick(s,'total_attempts','attempt_count','completed_attempts','count'),'TESTS'],['WPM change',pick(s,'wpm_change','improvement'),'WPM',change]];};
const authPages=()=>{
 $$('[data-password]').forEach(b=>b.onclick=()=>{const i=b.parentElement.querySelector('input');i.type=i.type==='password'?'text':'password';b.textContent=i.type==='password'?'Show':'Hide';});
 if(preview){for(const f of $$('form'))f.addEventListener('submit',e=>{e.preventDefault();message('#form-message','Connect this frontend to the Flask backend to enable authentication.','error');});return;}
 if(page==='login')submit('#login-form',async data=>{await request('/api/auth/login',{method:'POST',body:data});await refreshCsrf();const u=object(await request('/api/me'),'user');const dest=dashboard(userRole(u));if(!dest)throw new Error('Unrecognized account role. Verify the /api/me contract.');location.assign(dest);});
 if(page==='register')submit('#register-form',async data=>{await request('/api/users',{method:'POST',body:data});location.assign('/login');});
};
function common(){
 window.addEventListener('tt:session-expired',()=>{if(required==='public')return;$('#connection').textContent='SIGN-IN REQUIRED';report('#global-notice',{code:'authentication_required'});});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('#sidebar')?.classList.contains('open')){$('#sidebar').classList.remove('open');$('#menu-toggle').setAttribute('aria-expanded','false');$('#menu-toggle').focus();}});
 $$('[data-match]').forEach(a=>{if(a.dataset.match.split(',').includes(page)){a.classList.add('active');a.setAttribute('aria-current','page');}});
 $('#menu-toggle')?.addEventListener('click',()=>{const open=$('#sidebar').classList.toggle('open');$('#menu-toggle').setAttribute('aria-expanded',String(open));});
 const dialog=$('#dictionary-dialog');
 const open=()=>dialog.showModal();$('#open-dictionary')?.addEventListener('click',open);$$('[data-dictionary]').forEach(b=>b.addEventListener('click',open));
 dialog?.addEventListener('close',stopDictionarySpeech);
 if($('#dictionary-form'))submit('#dictionary-form',lookupDictionary,'#dictionary-output');
 $('#logout')?.addEventListener('click',async()=>{if(preview){location.assign('/login');return;}try{await logout();for(const k of Object.keys(sessionStorage))if(k.startsWith('tt.active.'))sessionStorage.removeItem(k);location.assign('/login');}catch(e){fail(e);}});
}
async function student(u){if($('#welcome'))$('#welcome').textContent=`WELCOME, ${u.full_name??u.name??'STUDENT'}.`;metrics('#student-metrics',progressMetrics({}));async function loadClasses(){const c=await classes();const target=$('#student-classes');target.replaceChildren();if(!c.length)target.append(el('p','No joined classes.'));else c.forEach(x=>target.append(el('p',classLabel(x))));}submit('#join-form',async data=>{await request('/api/class-memberships',{method:'POST',body:data});message('#join-message','Class joined.','success');$('#join-form').reset();await loadClasses();},'#join-message');await Promise.allSettled([loadClasses().catch(e=>report('#student-classes',e)),request('/api/me/progress').then(d=>{metrics('#student-metrics',progressMetrics(d));chart('#dashboard-chart','/api/me/charts/wpm.png');}).catch(e=>message('#dashboard-chart',`Analytics unavailable: ${e.message}`,'error'))]);}
async function practice(){const f=$('#practice-form');const wanted=new URLSearchParams(location.search).get('mode');if(wanted==='ranked')f.elements.mode.value='ranked';let loadVersion=0;async function change(){const data=formValues(f),ranked=data.mode==='ranked';$('#passage-field').hidden=ranked;f.elements.text_id.disabled=ranked;f.elements.text_id.required=!ranked;f.elements.class_id.required=ranked;$('#class-hint').textContent=ranked?'(required)':'(optional)';if(ranked)f.elements.duration_seconds.value='60';f.elements.duration_seconds.disabled=ranked;message('#mode-notice',ranked?'Ranked: fixed 60 seconds, server-selected benchmark. At least 90% accuracy required for eligibility.':'Practice: choose a passage and 30, 60 or 120 seconds.');const version=++loadVersion;if(!ranked&&!preview){options('#practice-text',[],x=>x.title);try{const d=await listAll('/api/practice-texts',{difficulty:data.difficulty,mode:'practice'});if(version===loadVersion)options('#practice-text',rows(d,'practice_texts','texts','passages'),x=>x.title??x.name);}catch(e){if(version===loadVersion)report('#form-message',e);}}}f.addEventListener('change',e=>{if(['mode','difficulty'].includes(e.target.name))void change();});submit(f,async data=>{if(preview)throw new Error('Typing engine not connected.');const body={mode:data.mode,difficulty:data.difficulty,duration_seconds:data.mode==='ranked'?60:Number(data.duration_seconds)};if(data.class_id)body.class_id=Number(data.class_id);if(data.mode==='practice')body.text_id=Number(data.text_id);// Jake's start confirmation: create no server attempt until the user is ready.
const confirmed=window.confirm('Ready to start your typing test?\n\nMode: '+body.mode.toUpperCase()+'\nDifficulty: '+body.difficulty.toUpperCase()+'\nDuration: '+body.duration_seconds+' seconds\n\nThe timer starts when the server creates your attempt.\n\nSelect OK when you are ready.');
if(!confirmed)return;
const a=await request('/api/attempts',{method:'POST',body});const id=saveAttempt(a,body);location.assign(`/typing-test/${pathId(id)}`);});await change();if(!preview)options('#practice-class',await classes(),classLabel);}
async function results(){const id=document.body.dataset.attemptId;const a=object(await request(`/api/attempts/${pathId(id)}`),'attempt','result');const s=a.metrics??a.scores??a;metrics('#result-metrics',[['Speed',pick(s,'wpm','words_per_minute'),'WPM'],['Accuracy',pick(s,'accuracy','accuracy_percent'),'%'],['Keystrokes',pick(s,'total_keystrokes','keystrokes','total_scored_keystrokes'),'KEYS'],['Correct',pick(s,'correct_keystrokes','correct_count','correct_chars'),'KEYS'],['Incorrect',pick(s,'incorrect_keystrokes','incorrect_count','incorrect_chars'),'KEYS'],['Rank eligibility',eligibility(a),'']]);message('#result-state',`Stored attempt ${id} · ${show(a.status)} · ${show(a.mode)}${a.is_demo?' · Demo':''}`);table('#result-errors',[['Expected',r=>character(r.expected_char)],['Actual',r=>character(r.actual_char)],['Count',r=>count(r.error_count)]],rows(a,'character_errors','errors','error_pairs'),'No character errors returned.');}
async function progress(){
 let current=1,version=0;const f=$('#progress-filter');
 metrics('#progress-metrics',progressMetrics({}));
 async function load(){
  const token=++version,page=current,filters=formValues(f);
  $('#previous-page').disabled=true;$('#next-page').disabled=true;
  metrics('#progress-metrics',progressMetrics({}));message('#history','Loading history…');
  for(const kind of ['wpm','accuracy','errors'])message(`#chart-${kind}`,'Loading chart…');
  try{
   const d=unwrap(await request(q('/api/me/progress',{...filters,page})));
   if(token!==version)return;
   metrics('#progress-metrics',progressMetrics(d));
   table('#history',attemptColumns,rows(d,'history','attempts'));
   const p=d.pagination??{};$('#page-number').textContent=`Page ${page}`;
   $('#previous-page').disabled=page<=1;$('#next-page').disabled=!p.has_next;
   for(const kind of ['wpm','accuracy','errors'])chart(`#chart-${kind}`,q(`/api/me/charts/${kind}.png`,filters));
  }catch(e){if(token!==version)return;report('#history',e);$('#previous-page').disabled=page<=1;throw e;}
 }
 submit(f,async()=>{current=1;await load();},'#global-notice');
 $('#previous-page').onclick=()=>{if(current>1){current--;load().catch(fail);}};
 $('#next-page').onclick=()=>{current++;load().catch(fail);};
 await load();
}
async function rankings(){
 const f=$('#rank-filter'),c=await classes();let version=0;
 options('#rank-class',c,classLabel);
 async function load(data){
  const token=++version;$('#podium').replaceChildren();
  message('#rank-benchmark','');
  message('#rank-table',data.class_id?'Loading rankings…':'Select a class.');
  if(!data.class_id){message('#rank-benchmark','Join or select a class to view rankings.');return;}
  try{
   const d=unwrap(await request(q(classPath(data.class_id,'leaderboard'),{difficulty:data.difficulty})));
   if(token!==version)return;
   const list=rows(d,'leaderboard','rankings','entries'),b=d.benchmark??d;
   message('#rank-benchmark',`Benchmark: ${show(pick(b,'benchmark_key','key'))} · Revision: ${show(pick(b,'revision','benchmark_revision'))}`);
   table('#rank-table',rankColumns,list,'No eligible ranked attempts.');
   for(const n of [2,1,3]){const r=list.find(x=>Number(x.rank)===n),item=el('div',String(n).padStart(2,'0'));item.append(el('small',r?demoName(r):'Unassigned'),el('small',r?`${wpm(r.wpm)} WPM`:'—'));$('#podium').append(item);}
  }catch(e){if(token!==version)return;report('#rank-table',e);throw e;}
 }
 submit(f,load,'#rank-benchmark');
 if(c.length){f.elements.class_id.value=c[0].id;await load(formValues(f));}else await load({});
}
async function instructor(u){
 $('#welcome').textContent=`COMMAND CENTER // ${u.full_name??u.name??'INSTRUCTOR'}`;
 const f=$('#statistics-filter'),c=await classes();let version=0;
 options('#statistics-class',c,classLabel);
 const stat=s=>[['Students',pick(s,'student_count','total_students'),'STUDENTS'],['Attempts',pick(s,'attempt_count','total_attempts','count'),'TESTS'],['Mean WPM',pick(s,'mean_wpm','avg_wpm'),'WPM'],['Mean accuracy',pick(s,'mean_accuracy','avg_accuracy'),'%'],['WPM variance',pick(s,'wpm_variance','variance_wpm'),'',variance],['Accuracy variance',pick(s,'accuracy_variance','variance_accuracy'),'',variance]];
 metrics('#statistics-metrics',stat({}));
 async function load(data){
  const token=++version;metrics('#statistics-metrics',stat({}));
  message('#statistics-table',data.class_id?'Loading statistics…':'Select a class.');
  if(!data.class_id)return;
  try{
   const d=unwrap(await request(q(classPath(data.class_id,'statistics'),{difficulty:data.difficulty}),{notifyAuth:()=>token===version}));
   if(token!==version)return;
   metrics('#statistics-metrics',stat(object(d,'summary','statistics')));
   table('#statistics-table',[['Student',demoName],['Attempts',r=>count(pick(r,'attempt_count','count','total_attempts'))],['Mean WPM',r=>wpm(pick(r,'mean_wpm','avg_wpm'))],['Mean accuracy',r=>percent(pick(r,'mean_accuracy','avg_accuracy'))]],rows(d,'students','per_student','student_statistics'));
  }catch(e){if(token!==version)return;report('#statistics-table',e);throw e;}
 }
 submit(f,load,'#global-notice');
 if(c.length){f.elements.class_id.value=c[0].id;await load(formValues(f));}else message('#statistics-table','Create a class first.');
}
async function classManagement(){
 let list=[],reportPage=1,classVersion=0,reportVersion=0,rankVersion=0;
 const select=$('#owned-class'),f=$('#report-filter');
 const selected=()=>list.find(x=>String(x.id)===select.value);
 async function loadClasses(){list=await classes();options(select,list,classLabel);if(!select.value&&list.length)select.value=list[0].id;await change();}
 async function attempts(){
  const token=++reportVersion,c=selected(),page=reportPage,filters=formValues(f);
  $('#report-prev').disabled=true;$('#report-next').disabled=true;
  message('#attempts-table',c?'Loading attempts…':'No class selected.');
  if(!c)return;
  try{
   const d=unwrap(await request(q(classPath(c.id,'attempts'),{...filters,page}),{notifyAuth:()=>token===reportVersion&&selected()?.id===c.id}));
   if(token!==reportVersion||selected()?.id!==c.id)return;
   table('#attempts-table',[['Student',demoName],...attemptColumns],rows(d,'attempts','history'));
   $('#report-page').textContent=`Page ${page}`;$('#report-prev').disabled=page<=1;$('#report-next').disabled=!d.pagination?.has_next;
  }catch(e){if(token!==reportVersion||selected()?.id!==c.id)return;report('#attempts-table',e);$('#report-prev').disabled=page<=1;}
 }
 async function rank(){
  const token=++rankVersion,c=selected();message('#class-rank-table',c?'Loading rankings…':'No class selected.');if(!c)return;
  try{const d=await request(q(classPath(c.id,'leaderboard'),{difficulty:$('#class-rank-difficulty').value}),{notifyAuth:()=>token===rankVersion&&selected()?.id===c.id});if(token===rankVersion&&selected()?.id===c.id)table('#class-rank-table',rankColumns,rows(d,'leaderboard','rankings','entries'),'No eligible ranked attempts for this class and difficulty.');}
  catch(e){if(token===rankVersion&&selected()?.id===c.id)report('#class-rank-table',e);}
 }
 async function change(){
  const token=++classVersion,c=selected();reportVersion++;rankVersion++;reportPage=1;
  $('#class-code').textContent=show(c?.join_code);$('#copy-code').disabled=!c?.join_code;
  $('#export-report').disabled=!c;$('#report-page').textContent='Page 1';
  $('#report-prev').disabled=true;$('#report-next').disabled=true;
  options('#report-student',[],studentName,x=>x.id,'All');
  for(const target of ['#members-table','#attempts-table','#class-rank-table'])message(target,c?'Loading…':'No class selected.');
  if(!c)return;
  try{const roster=await listAll(classPath(c.id,'members'),{},{notifyAuth:()=>token===classVersion});if(token!==classVersion)return;table('#members-table',[['Student',demoName]],roster);options('#report-student',roster,demoName,x=>x.student_id??x.id,'All');}
  catch(e){if(token!==classVersion)return;report('#members-table',e);}
  if(token===classVersion)await Promise.all([attempts(),rank()]);
 }
 submit('#create-class',async data=>{await request('/api/classes',{method:'POST',body:data});$('#create-class').reset();message('#create-message','Class created.','success');await loadClasses();},'#create-message');
 select.onchange=()=>change().catch(fail);
 $('#copy-code').onclick=async()=>{try{await navigator.clipboard.writeText(selected().join_code);message('#class-message','Join code copied.','success');}catch{message('#class-message','Clipboard unavailable; copy displayed code manually.','error');}};
 submit(f,async()=>{reportPage=1;await attempts();},'#attempts-table');
 $('#class-rank-difficulty').onchange=rank;
 $('#report-prev').onclick=()=>{if(reportPage>1){reportPage--;void attempts();}};
 $('#report-next').onclick=()=>{reportPage++;void attempts();};
 $('#export-report').onclick=async()=>{
  const c=selected(),token=classVersion;if(!c)return;$('#export-report').disabled=true;
  try{const response=await csvResponse(q(classPath(c.id,'report.csv'),formValues(f)),{notifyAuth:()=>token===classVersion&&selected()?.id===c.id});const url=URL.createObjectURL(await response.blob()),a=el('a');a.href=url;a.download=`class-${c.id}-report.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  catch(e){if(token===classVersion)report('#class-message',e);}finally{$('#export-report').disabled=!selected();}
 };
 await loadClasses();
}
async function passages(){let editId=null;const f=$('#passage-form');const reset=()=>{editId=null;f.reset();$('#passage-heading').textContent='Create custom passage';};$('#cancel-edit').onclick=reset;const benchmark=x=>x.is_benchmark===true||!!x.benchmark_key||x.mode==='ranked';async function load(){const all=await listAll('/api/practice-texts',{scope:'owned'});table('#owned-passages',[['Title','title'],['Difficulty','difficulty'],['Created (PHT)',r=>dateTime(r.created_at)],['Updated (PHT)',r=>dateTime(r.updated_at)],['Status',x=>x.active===false||x.is_active===false?'Archived':'Active'],['Actions',x=>{const wrap=el('div',null,'actions');wrap.append(action('Edit',async()=>{try{const p=object(await request(`/api/practice-texts/${pathId(x.id)}`),'practice_text','text');editId=x.id;for(const k of ['title','difficulty','content'])f.elements[k].value=p[k]??'';$('#passage-heading').textContent='Edit custom passage';f.scrollIntoView();}catch(e){report('#passage-message',e);}}),action('Delete / archive',async()=>{if(!confirm('Delete unused or archive used passage?'))return;try{await request(`/api/practice-texts/${pathId(x.id)}`,{method:'DELETE'});reset();await load();}catch(e){report('#passage-message',e);}}));return wrap;}]],all.filter(x=>!benchmark(x)));try{const b=await listAll('/api/practice-texts',{mode:'ranked'});table('#benchmarks',[['Title','title'],['Difficulty','difficulty'],['Key','benchmark_key'],['Revision',x=>pick(x,'revision','benchmark_revision')],['Status',()=> 'Read-only']],b);}catch(e){report('#benchmarks',e);}}submit(f,async data=>{await request(editId==null?'/api/practice-texts':`/api/practice-texts/${pathId(editId)}`,{method:editId==null?'POST':'PUT',body:data});reset();message('#passage-message','Passage saved.','success');await load();},'#passage-message');await load();}
async function pipeline(){await initPipeline();}
async function boot(){common();if(required==='public'){authPages();if(!preview&&['home','login'].includes(page)){try{const u=object(await request('/api/me'),'user');const dest=dashboard(userRole(u));if(dest)location.replace(dest);}catch(e){if(e.status!==401&&e.status!==403)console.warn('Session check unavailable:',e.message);}}return;}
 if(preview){$$('main form').forEach(f=>f.addEventListener('submit',e=>{e.preventDefault();message('#global-notice','Preview only. Connect the backend to use this action.','error');}));message('#global-notice','Design preview only. Connect the real backend to load data.');$('#connection').textContent='● PREVIEW';if(page==='student')metrics('#student-metrics',progressMetrics({}));if(page==='practice')await practice();if(page==='pipeline'){metrics('#pipeline-metrics',[['Run ID',null,''],['Origin',null,''],['Status',null,'']]);$('#pipeline-stages').replaceChildren(...['Acquire','Validate','Clean','Process','Store','Serve'].map(n=>el('p',`${n} · — ms`)));}return;}
 let u;try{u=object(await request('/api/me'),'user');const role=userRole(u);const dest=dashboard(role);if(!dest)throw new Error('Unknown account role.');if(required!=='authenticated'&&role!==required){location.replace(dest);return;}$$('[data-nav]').forEach(n=>n.hidden=n.dataset.nav!==role);$('#identity').textContent=u.full_name??u.name??role;$('#connection').textContent='● SESSION ACTIVE';}catch(e){if(e.status===401||e.status===403){location.replace('/login');return;}$('#connection').textContent='● API OFFLINE';fail(e);return;}
 const handlers={student:()=>student(u),practice,typing:initTyping,results,progress,leaderboard:rankings,instructor:()=>instructor(u),classes:classManagement,passages,pipeline};try{await handlers[page]?.();}catch(e){fail(e);}}
boot().catch(e=>{if(required==='public')report('#form-message',e);else fail(e);});
