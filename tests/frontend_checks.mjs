// TypeTrack CS-27 - Codex, for Jesse: actual-module regressions, run by unittest.
// This DOM double tests event and contract logic; native browser checks are separate.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';

class Element {
 constructor(tag='div'){this.tagName=tag;this.children=[];this.listeners={};this.dataset={};this._value='';this._text='';this.disabled=false;const classes=new Set();this.classList={add:(...xs)=>xs.forEach(x=>classes.add(x)),remove:(...xs)=>xs.forEach(x=>classes.delete(x)),contains:x=>classes.has(x)};}
 set textContent(v){this._text=String(v);this.children=[];} get textContent(){return this._text+this.children.map(c=>c.textContent).join('');}
 set value(v){this._value=String(v);} get value(){return this._value;}
 get options(){return this.children;}
 append(...xs){for(let x of xs){if(typeof x==='string'){const t=new Element();t.textContent=x;x=t;}x.parentNode=this;this.children.push(x);}}
 appendChild(x){this.append(x);return x;}
 replaceChildren(...xs){this._text='';this.children=[];this.append(...xs);}
 addEventListener(n,fn){(this.listeners[n]??=[]).push(fn);}
 removeEventListener(n,fn){this.listeners[n]=(this.listeners[n]??[]).filter(x=>x!==fn);}
 async emit(n,e={}){for(const fn of this.listeners[n]??[])await fn({preventDefault(){},...e});}
 querySelector(){return null;} setAttribute(n,v){this[n]=v;}
 getBoundingClientRect(){return {top:0,bottom:100};}
 setSelectionRange(a,b){this.selectionStart=a;this.selectionEnd=b;}
 focus(){} scrollIntoView(){}
}
const elements=new Map(),get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
const document=new Element();document.body=new Element();document.body.dataset={page:'architecture',requiredRole:'public',attemptId:'7'};
document.querySelector=id=>elements.get(id)??null;document.querySelectorAll=()=>[];document.getElementById=id=>elements.get('#'+id)??null;
document.createElement=tag=>new Element(tag);document.createTextNode=text=>{const e=new Element();e.textContent=text;return e;};document.createDocumentFragment=()=>new Element();
const window=new Element(),storage=new Map(),sessionStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,String(v)),removeItem:k=>storage.delete(k)};
window.dispatchEvent=e=>window.emit(e.type,e);
const ctx=vm.createContext({console,document,window,sessionStorage,Node:Element,TextEncoder,URL,URLSearchParams,Date,
 FormData:class{constructor(f){this.data=Object.entries(f.values??{});} [Symbol.iterator](){return this.data[Symbol.iterator]();}},
 Option:class extends Element{constructor(text,value){super('option');this.textContent=text;this.value=value;}},
 CustomEvent:class{constructor(type){this.type=type;}},location:{search:'',assign(){},replace(){}},
 setTimeout:()=>1,clearTimeout(){},setInterval:()=>1,clearInterval(){},fetch:(...args)=>fetchImpl(...args)});
let fetchImpl;const modules=new Map();
async function load(name){
 if(modules.has(name))return modules.get(name);
 let source=fs.readFileSync(path.join('typetrack_ui/static/js',name),'utf8');
 if(name==='main.js')source+='\nexport {results,pipeline,progress,classManagement,passages};';
 const m=new vm.SourceTextModule(source,{context:ctx,identifier:name});modules.set(name,m);
 await m.link(spec=>load(path.basename(spec)));return m;
}
async function use(name){const m=await load(name);if(m.status!=='evaluated')await m.evaluate();return m.namespace;}
const response=(data,status=200,type='application/json')=>({ok:status>=200&&status<300,status,headers:{get:()=>type},json:async()=>data});
const settle=()=>new Promise(resolve=>setImmediate(resolve));
const test=process.argv[2];
if(test==='lists'){
 const calls=[];fetchImpl=async url=>{calls.push(url);const p=new URL(url,'http://test').searchParams;assert.equal(p.get('per_page'),'100');return response(p.get('page')==='1'?{items:[{id:1},{id:2}],page:1,per_page:2,total:3}:{items:[{id:2},{id:3}],page:2,per_page:2,total:3});};
 const api=await use('api.js');assert.equal((await api.listAll('/api/classes')).length,3);assert.equal(calls.length,2);
 fetchImpl=async()=>response({items:[],total:1,page:1,per_page:100});await assert.rejects(()=>api.listAll('/api/classes'),e=>e.code==='incomplete_list');
}else if(test==='security'){
 let posts=0,tokens=0,expired=0;window.addEventListener('tt:session-expired',()=>expired++);
 fetchImpl=async(url,opt)=>{assert.equal(opt.credentials,'same-origin');if(url==='/api/auth/csrf'){tokens++;return response({csrf_token:'fixture-token'});}if(opt.method==='POST'){posts++;return posts===1?response({error:'Expired token',code:'csrf_invalid'},400):response({ok:true});}return response({error:'Login required',code:'authentication_required'},401);};
 const api=await use('api.js');await assert.rejects(()=>api.request('/api/write',{method:'POST',body:{title:'x'}}));assert.equal(posts,1);
 await api.request('/api/write',{method:'POST',body:{title:'x'}});assert.equal(posts,2);assert.equal(tokens,2);
 await assert.rejects(()=>api.request('/api/private'));await assert.rejects(()=>api.csvResponse('/api/report.csv'));assert.equal(expired,2);
 fetchImpl=async()=>{throw new TypeError('Failed to fetch');};await assert.rejects(()=>api.request('/api/private'),/Check your connection/);
}else if(test==='contracts'){
 for(const id of ['result-metrics','result-state','result-errors','pipeline-metrics','pipeline-stages','pipeline-status','refresh-pipeline'])get('#'+id);
 fetchImpl=async url=>response(url.includes('/attempts/')?{id:7,status:'completed',wpm:40,accuracy:90,character_errors:[{expected_char:'a',actual_char:'x',error_count:7}]}:{id:9,origin:'web',status:'completed',stages:[{stage:'Acquire',status:'success',records_in:12,records_out:9,error_count:1,runtime_ms:4,message:'Actual stage detail'}]});
 const main=await use('main.js');await main.results();assert.equal(get('#result-errors').textContent,'ExpectedActualCountax7');await main.pipeline();
 const text=get('#pipeline-stages').textContent;assert.match(text,/In: 12/);assert.match(text,/Out: 9/);assert.match(text,/Errors: 1/);assert.match(text,/4 ms/);assert.match(text,/Actual stage detail/);
}else if(test==='stale'){
 for(const id of ['progress-filter','progress-metrics','previous-page','next-page','history','page-number','chart-wpm','chart-accuracy','chart-errors','global-notice'])get('#'+id);
 get('#progress-filter').values={difficulty:'beginner'};let oldResolve;
 fetchImpl=url=>new URL(url,'http://test').searchParams.get('difficulty')==='beginner'?new Promise(resolve=>oldResolve=resolve):Promise.resolve(response({summary:{best_wpm:20,total_attempts:1},history:[],pagination:{has_next:false}}));
 const main=await use('main.js'),pending=main.progress();await settle();get('#progress-filter').values={difficulty:'advanced'};await get('#progress-filter').emit('submit');assert.match(get('#progress-metrics').textContent,/20/);
 oldResolve(response({summary:{best_wpm:999,total_attempts:1},history:[],pagination:{has_next:true}}));await pending;assert.doesNotMatch(get('#progress-metrics').textContent,/999/);assert.equal(get('#next-page').disabled,true);
}else if(test==='consumers'){
 for(const id of ['owned-class','report-filter','report-prev','report-next','attempts-table','report-page','class-rank-table','class-rank-difficulty','class-code','copy-code','export-report','report-student','members-table','create-class','cancel-edit','passage-form','owned-passages','benchmarks','passage-heading'])get('#'+id);
 get('#class-rank-difficulty').value='beginner';const calls=[];
 const all=[{id:1,class_name:'Class One'},{id:2,class_name:'Class Two'},{id:3,class_name:'Class Three'}];
 fetchImpl=async url=>{calls.push(url);const u=new URL(url,'http://test'),page=Number(u.searchParams.get('page')??1);let items;
  if(u.pathname==='/api/classes')items=all;
  else if(u.pathname.endsWith('/members'))items=[{student_id:1,full_name:'Member One'},{student_id:2,full_name:'Member Two'},{student_id:3,full_name:'Member Three',is_demo:true}];
  else if(u.pathname==='/api/practice-texts')items=u.searchParams.get('mode')==='ranked'?[{id:9,title:'Benchmark',benchmark_key:'cs27-beginner',benchmark_revision:2,is_benchmark:true}]:[{id:1,title:'Passage One'},{id:2,title:'Passage Two'},{id:3,title:'Passage Three'}];
  else if(u.pathname.endsWith('/attempts'))return response({attempts:[],pagination:{has_next:false}});
  else if(u.pathname.endsWith('/leaderboard'))return response({leaderboard:[]});
  else throw new Error('Unexpected request '+url);
  return response({items:items.slice((page-1)*2,page*2),total:items.length,page,per_page:2});
 };
 const main=await use('main.js');await main.classManagement();assert.equal(get('#owned-class').options.length,4);assert.equal(get('#report-student').options.length,4);assert.match(get('#members-table').textContent,/Member Three \[Demo\]/);
 await main.passages();assert.match(get('#owned-passages').textContent,/Passage Three/);assert.match(get('#benchmarks').textContent,/2Read-only/);assert.ok(calls.some(x=>x.includes('page=2')));
}else if(test==='states'){
 get('#metrics');get('#chart');get('#error');const dom=await use('dom.js');dom.metrics('#metrics',[['Unavailable',null,'WPM'],['Measured zero',0,'WPM']]);assert.match(get('#metrics').textContent,/Unavailable—WPMMeasured zero0WPM/);
 dom.report('#error',{code:'authentication_required'});assert.match(get('#error').textContent,/Sign in again/);assert.equal(get('#error').children[0].href,'/login');
 dom.chart('#chart','/api/me/charts/errors.png');const img=get('#chart').children[0];assert.match(img.alt,/Incorrect keystrokes/);await img.emit('error');assert.match(get('#chart').textContent,/Chart unavailable/);
}else if(test==='keyboard'){
 const keyboard=get('#keyboard-model'),colors=[];keyboard.loaded=true;keyboard.model={materials:[{name:'escape',pbrMetallicRoughness:{setBaseColorFactor:v=>colors.push(v),setMetallicFactor(){},setRoughnessFactor(){}}}]};await use('keyboard.js');assert.deepEqual(colors,['#ff4655']);assert.equal(keyboard.listeners.load.length,1);
}else if(test==='typing'||test==='recovery'){
 for(const id of ['typing-input','submit-attempt','cancel-attempt','typing-status','target','character-count','typing-progress','timer','test-difficulty'])get('#'+id);
 const now=Date.now();sessionStorage.setItem('tt.active.7',JSON.stringify({id:7,target_text:'abc',started_at:new Date(now-1000).toISOString(),deadline_at:new Date(now+60000).toISOString(),mode:'practice',difficulty:'beginner'}));
 if(test==='recovery')sessionStorage.setItem('tt.active.7.events',JSON.stringify([{seq:1,t_ms:1,type:'char',char:'a'},{seq:2,t_ms:2,type:'char',char:'b'},{seq:3,t_ms:3,type:'char',char:'c'},{seq:4,t_ms:4,type:'char',char:'x'}]));
 const typing=await use('typing.js');typing.initTyping();
 if(test==='recovery'){
  assert.equal(get('#typing-input').disabled,true);assert.equal(get('#submit-attempt').disabled,true);assert.match(get('#typing-status').textContent,/Saved events are invalid/);
  let writes=0;fetchImpl=async(url,opt)=>{if(url==='/api/auth/csrf')return response({csrf_token:'fixture'});writes++;return response({error:'Offline cancellation',code:'database_unavailable'},503);};
  await get('#cancel-attempt').emit('click');assert.equal(get('#typing-input').disabled,true);assert.equal(get('#submit-attempt').disabled,true);await get('#submit-attempt').emit('click');assert.equal(writes,1);
 }
 else {for(const key of ['a','x','Backspace','b','c','z','Backspace','c'])await get('#typing-input').emit('keydown',{key});await window.emit('pagehide');const events=JSON.parse(sessionStorage.getItem('tt.active.7.events'));assert.equal(events.length,7);assert.deepEqual(events.map(e=>e.seq),[1,2,3,4,5,6,7]);assert.equal(get('#typing-input').value,'abc');assert.equal(events.some(e=>e.char==='z'),false);assert.equal(events.filter(e=>e.type==='backspace').length,2);assert.equal(get('#submit-attempt').disabled,false);}
}else throw new Error('Unknown check: '+test);
console.log('Passed '+test);
