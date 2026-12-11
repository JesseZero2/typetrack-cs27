// TypeTrack CS-27 - Codex, for Jesse: display only; never changes stored/API scores.
export const unavailable='—';
export const finite=v=>typeof v==='number'&&Number.isFinite(v);
const numberFormats=new Map();
export function decimal(value,digits=2){
 if(!finite(value))return unavailable;
 if(!numberFormats.has(digits))numberFormats.set(digits,new Intl.NumberFormat('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits,useGrouping:false}));
 const text=numberFormats.get(digits).format(value);
 return Number(text)===0?text.replace(/^-/,''):text;
}
export const wpm=v=>decimal(v,1);
export const accuracy=v=>decimal(v,2);
export const percent=v=>finite(v)?`${accuracy(v)}%`:unavailable;
export const variance=v=>decimal(v,2);
export const count=v=>Number.isSafeInteger(v)?String(v===0?0:v):unavailable;
export function change(value){const text=wpm(value);return text===unavailable?text:(Number(text)>0?'+':'')+text;}
const manila=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Manila',year:'numeric',month:'short',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
export function dateTime(value){
 // Public backend serializers normalize UTC, including SQLite's naive UTC values.
 // Reject timezone-less input here instead of guessing the browser's local zone.
 if(typeof value!=='string')return unavailable;
 const parts=/^(\d{4})-(\d{2})-(\d{2})T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.exec(value);
 if(!parts)return unavailable;
 const calendar=new Date(`${parts[1]}-${parts[2]}-${parts[3]}T00:00:00Z`),date=new Date(value);
 if(!Number.isFinite(date.getTime())||calendar.getUTCFullYear()!==Number(parts[1])||calendar.getUTCMonth()+1!==Number(parts[2])||calendar.getUTCDate()!==Number(parts[3]))return unavailable;
 return `${manila.format(date)} PHT (UTC+08:00)`;
}
export function eligibility(row){
 if(row.mode==='practice')return 'Not ranked (practice)';
 if(row.mode!=='ranked'||typeof row.rank_eligible!=='boolean')return unavailable;
 const label=row.rank_eligible?'Eligible':'Ineligible';
 // No reason is currently stored by the scorer; preserve a reason if provided later.
 const reason=row.eligibility_reason??row.rank_ineligible_reason;
 return !row.rank_eligible&&typeof reason==='string'&&reason.trim()?`${label}: ${reason}`:label;
}
export function character(value){
 // Current replay stores printable ASCII substitutions only, never gap sentinels.
 if(value===null||value===undefined)return 'Unavailable';
 if(value==='')return 'Empty value (not a recorded gap)';
 const names={' ':'Space (U+0020)','\t':'Tab (U+0009)','\n':'Newline (U+000A)','\r':'Carriage return (U+000D)'};
 if(Object.hasOwn(names,value))return names[value];
 return String(value).replace(/[\p{Cc}\p{Cf}\p{Zl}\p{Zp}\p{Zs}]/gu,c=>c===' '?c:`[U+${c.codePointAt(0).toString(16).toUpperCase().padStart(4,'0')}]`);
}
