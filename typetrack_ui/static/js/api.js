let csrfToken;
// Integration fixes: Codex, for Jesse. Never replay a write automatically.
export class ApiError extends Error {
  constructor(message,status,code){super(message);this.status=status;this.code=code;}
}
export async function refreshCsrf(){
  const data=await request('/api/auth/csrf');
  csrfToken=data?.csrf_token ?? data?.data?.csrf_token;
  if(!csrfToken) throw new Error('CSRF token missing from API response. Check API contract.');
  return csrfToken;
}
// A superseded read must not change global session UI for the current selection.
export async function request(path,{method='GET',body,signal,notifyAuth=()=>true}={}){
  const write=!['GET','HEAD'].includes(method);
  const headers={Accept:'application/json'};
  if(write){headers['X-CSRFToken']=csrfToken || await refreshCsrf();headers['Content-Type']='application/json';}
  let res;
  try{res=await fetch(path,{method,headers,credentials:'same-origin',signal,...(body===undefined?{}:{body:JSON.stringify(body)})});}
  catch(e){if(e.name==='AbortError')throw e;throw new ApiError('Unable to reach TypeTrack. Check your connection and try again.',0,'network_unavailable');}
  if(res.status===204)return null;
  const isJson=res.headers.get('content-type')?.includes('json');
  const data=isJson?await res.json():null;
  if(!res.ok){let msg=data?.error?.message??data?.message??data?.error??`Request failed (HTTP ${res.status})`;if(typeof msg!=='string')msg=`Request failed (HTTP ${res.status})`;const code=data?.code??data?.error?.code;if(code==='csrf_invalid'){csrfToken=undefined;msg='Security token expired. Your action was not retried. Please try again.';}if(res.status===401&&code==='authentication_required'&&notifyAuth()){csrfToken=undefined;window.dispatchEvent(new CustomEvent('tt:session-expired'));}throw new ApiError(msg,res.status,code);}
  if(!isJson)throw new ApiError('Expected JSON response. Verify API route.',res.status);
  return data;
}
export async function logout(){await request('/api/auth/logout',{method:'POST',body:{}});csrfToken=undefined;}
export const q=(path,params={})=>{const query=new URLSearchParams(Object.entries(params).filter(([,v])=>v!==''&&v!=null));return path+(query.size?'?'+query:'');};
export const pathId=v=>encodeURIComponent(String(v));

export async function listAll(path,params={}, {signal,notifyAuth}={}){
  const collected=[],seen=new Set();
  for(let page=1;page<=10000;page++){
    const response=await request(q(path,{...params,page,per_page:100}),{signal,notifyAuth});
    const data=response?.data??response;
    if(!Array.isArray(data?.items))throw new ApiError('Invalid list response.',200,'invalid_list');
    for(const row of data.items){const id=row.student_id??row.id;if(id==null||!seen.has(id)){collected.push(row);if(id!=null)seen.add(id);}}
    const total=Number(data.total),size=Number(data.per_page??100);
    if(!data.items.length&&Number.isSafeInteger(total)&&total>collected.length)throw new ApiError('The list changed while loading. Please refresh.',200,'incomplete_list');
    if(Number.isSafeInteger(total)&&total>=0&&page*size>=total)return collected;
    if(!Number.isSafeInteger(total)&&data.items.length<size)return collected;
    if(!data.items.length)throw new ApiError('The list changed while loading. Please refresh.',200,'incomplete_list');
  }
  throw new ApiError('This list is too large to load at once.',200,'list_limit');
}

export async function csvResponse(path,{notifyAuth=()=>true}={}){
  let response;
  try{response=await fetch(path,{credentials:'same-origin',headers:{Accept:'text/csv'}});}
  catch{throw new ApiError('Unable to download the report. Check your connection.',0,'network_unavailable');}
  if(!response.ok){const data=response.headers.get('content-type')?.includes('json')?await response.json():{};if(response.status===401&&data.code==='authentication_required'&&notifyAuth())window.dispatchEvent(new CustomEvent('tt:session-expired'));throw new ApiError(data.error??`CSV unavailable (HTTP ${response.status}).`,response.status,data.code);}
  if(!response.headers.get('content-type')?.includes('csv'))throw new ApiError('Expected a CSV report.',response.status,'invalid_report');
  return response;
}
