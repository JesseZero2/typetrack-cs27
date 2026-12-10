let csrfToken;
export class ApiError extends Error {
  constructor(message,status,code){super(message);this.status=status;this.code=code;}
}
export async function refreshCsrf(){
  const data=await request('/api/auth/csrf');
  csrfToken=data?.csrf_token ?? data?.data?.csrf_token;
  if(!csrfToken) throw new Error('CSRF token missing from API response. Check API contract.');
  return csrfToken;
}
export async function request(path,{method='GET',body,signal}={}){
  const write=!['GET','HEAD'].includes(method);
  const headers={Accept:'application/json'};
  if(write){headers['X-CSRFToken']=csrfToken || await refreshCsrf();headers['Content-Type']='application/json';}
  const res=await fetch(path,{method,headers,credentials:'same-origin',signal,...(body===undefined?{}:{body:JSON.stringify(body)})});
  if(res.status===204)return null;
  const isJson=res.headers.get('content-type')?.includes('json');
  const data=isJson?await res.json():null;
  if(!res.ok){let msg=data?.error?.message??data?.message??data?.error??`Request failed (HTTP ${res.status})`;if(typeof msg!=='string')msg=`Request failed (HTTP ${res.status})`;throw new ApiError(msg,res.status,data?.code??data?.error?.code);}
  if(!isJson)throw new ApiError('Expected JSON response. Verify API route.',res.status);
  return data;
}
export async function logout(){await request('/api/auth/logout',{method:'POST',body:{}});csrfToken=undefined;}
export const q=(path,params={})=>{const query=new URLSearchParams(Object.entries(params).filter(([,v])=>v!==''&&v!=null));return path+(query.size?'?'+query:'');};
export const pathId=v=>encodeURIComponent(String(v));
