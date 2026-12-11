export const $=s=>document.querySelector(s);
export const $$=s=>[...document.querySelectorAll(s)];
export const formValues=f=>Object.fromEntries(new FormData(f));
export const unwrap=d=>d?.data??d;
export function object(d,...keys){const x=unwrap(d);for(const k of keys){if(x?.[k] && typeof x[k]==='object'&&!Array.isArray(x[k]))return x[k];}return x??{};}
export function rows(d,...keys){const x=unwrap(d);if(Array.isArray(x))return x;for(const k of [...keys,'items','results']){if(Array.isArray(x?.[k]))return x[k];if(Array.isArray(x?.[k]?.items))return x[k].items;}return [];}
export const pick=(d,...keys)=>keys.map(k=>d?.[k]).find(v=>v!==undefined&&v!==null);
export const show=v=>v===null||v===undefined||v===''?'—':String(v);
export const percent=v=>v==null?'—':`${show(v)}%`;
export function el(tag,value,cls){const e=document.createElement(tag);if(value!=null)e.textContent=String(value);if(cls)e.className=cls;return e;}
export function message(target,text,kind=''){const e=typeof target==='string'?$(target):target;if(!e)return;e.hidden=false;e.textContent=text;e.classList.remove('error','success');if(kind)e.classList.add(kind);}
export function report(target,err){if(err?.name==='AbortError')return;message(target,err?.code==='authentication_required'?'Your session expired. Sign in again to continue.':err?.message||String(err),'error');if(err?.code==='authentication_required'){const node=typeof target==='string'?$(target):target;if(node){const link=el('a',' Sign in');link.href='/login';node.append(link);}}}
export function metrics(target,values){const node=$(target);node.replaceChildren();for(const [label,value,unit] of values){const item=el('article',null,'metric');item.append(el('span',label),el('strong',show(value)),el('small',unit||''));node.append(item);}}
export function table(target,columns,data,empty='No records available.'){const node=typeof target==='string'?$(target):target;node.replaceChildren();if(!data.length){node.append(el('p',empty,'notice'));return;}const t=el('table'),head=el('thead'),hr=el('tr');columns.forEach(([title])=>{const th=el('th',title);th.scope='col';hr.append(th);});head.append(hr);const body=el('tbody');for(const row of data){const tr=el('tr');for(const [,value] of columns){const td=el('td');const cell=typeof value==='function'?value(row):row[value];td.append(cell instanceof Node?cell:document.createTextNode(show(cell)));tr.append(td);}body.append(tr);}t.append(head,body);node.append(t);}
export function options(target,data,label,id=x=>x.id,placeholder='Select…'){const s=typeof target==='string'?$(target):target;const old=s.value;s.replaceChildren(new Option(placeholder,''));for(const row of data)s.append(new Option(label(row),id(row)));if([...s.options].some(x=>x.value===old))s.value=old;}
export function action(label,fn){const b=el('button',label,'outline small');b.type='button';b.addEventListener('click',async()=>{b.disabled=true;try{await fn();}finally{b.disabled=false;}});return b;}
export function submit(form,fn,errorTarget='#form-message'){const f=typeof form==='string'?$(form):form;f.addEventListener('submit',async e=>{e.preventDefault();const btn=f.querySelector('button:not([type=button])');if(btn)btn.disabled=true;try{await fn(formValues(f));}catch(err){report(errorTarget,err);}finally{if(btn)btn.disabled=false;}});}
export function chart(target,url){const node=$(target);node.replaceChildren();const img=el('img');const kind=url.includes('accuracy.png')?'Accuracy (%)':url.includes('errors.png')?'Incorrect keystrokes':'Speed (WPM)';img.alt=`${kind} over time for your latest matching completed attempts. Values are available in attempt history.`;img.addEventListener('error',()=>{if(img.parentNode===node)node.replaceChildren(el('p','Chart unavailable. Refresh the page, or sign in again if your session expired.'));});img.src=url;node.append(img);}
export const classLabel=c=>[c.class_name??c.name,c.section].filter(Boolean).join(' / ');
export const studentName=r=>pick(r,'full_name','student_name','name')??r.student?.full_name??r.user?.full_name;
export const demoName=r=>`${show(studentName(r))}${r.is_demo||r.demo?' [Demo]':''}`;
export const attemptColumns=[['Date',r=>pick(r,'completed_at','submitted_at','created_at','started_at','date')],['Mode','mode'],['Difficulty','difficulty'],['WPM','wpm'],['Accuracy',r=>percent(pick(r,'accuracy','accuracy_percent'))],['Data',r=>r.is_demo?'Demo':'Standard']];
export const rankColumns=[['Rank','rank'],['Student',demoName],['WPM','wpm'],['Accuracy',r=>percent(pick(r,'accuracy','accuracy_percent'))]];
