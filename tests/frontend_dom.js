// TypeTrack CS-27 - Codex, for Jesse. DOM double only; assertions live in Python.
// No browser, filesystem, network, Node.js imports or test runner here.
class Element {
 constructor(tag='div'){this.tagName=tag;this.children=[];this.listeners={};this.dataset={};this.style={};this.scrollTop=0;this.scrollHeight=100;this._value='';this._text='';this.disabled=false;const classes=new Set();this.classList={add:(...xs)=>xs.forEach(x=>classes.add(x)),remove:(...xs)=>xs.forEach(x=>classes.delete(x)),contains:x=>classes.has(x),toggle:x=>{if(classes.has(x)){classes.delete(x);return false;}classes.add(x);return true;}};}
 set textContent(v){this._text=String(v);this.children=[];}get textContent(){return this._text+this.children.map(c=>c.textContent).join('');}
 set value(v){this._value=String(v);}get value(){return this._value;}get options(){return this.children;}
 append(...xs){for(let x of xs){if(typeof x==='string'){const t=new Element();t.textContent=x;x=t;}x.parentNode=this;this.children.push(x);}}
 appendChild(x){this.append(x);return x;}replaceChildren(...xs){this._text='';this.children=[];this.append(...xs);}
 addEventListener(n,fn){(this.listeners[n]??=[]).push(fn);}removeEventListener(n,fn){this.listeners[n]=(this.listeners[n]??[]).filter(x=>x!==fn);}
 async emit(n,e={}){for(const fn of this.listeners[n]??[])await fn({preventDefault(){},...e});}
 querySelector(){return null;}setAttribute(n,v){this[n]=v;}getBoundingClientRect(){return{top:0,bottom:100};}
 setSelectionRange(a,b){this.selectionStart=a;this.selectionEnd=b;}focus(){}scrollIntoView(){}
}
const elements=new Map(),get=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id);};
const document=new Element();document.body=new Element();document.body.dataset={page:'architecture',requiredRole:'public',attemptId:'7'};
document.querySelector=id=>elements.get(id)??null;document.querySelectorAll=()=>[];document.getElementById=id=>elements.get('#'+id)??null;
document.createElement=tag=>new Element(tag);document.createTextNode=text=>{const e=new Element();e.textContent=text;return e;};document.createDocumentFragment=()=>new Element();
const window=new Element(),storage=new Map(),sessionStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,String(v)),removeItem:k=>storage.delete(k)};
window.dispatchEvent=e=>window.emit(e.type,e);
class URLSearchParams{
 constructor(value=''){this.entries=typeof value==='string'?value.replace(/^\?/,'').split('&').filter(Boolean).map(p=>{const [k,v='']=p.split('=');return[decodeURIComponent(k),decodeURIComponent(v.replace(/\+/g,' '))];}):Array.isArray(value)?value:Object.entries(value);}
 get size(){return this.entries.length;}get(name){return this.entries.find(([k])=>k===name)?.[1]??null;}
 toString(){return this.entries.map(([k,v])=>`${encodeURIComponent(k)}=${encodeURIComponent(v)}`).join('&');}
}
class URL{constructor(value){const [pathname,search='']=value.split('?');this.pathname=pathname;this.searchParams=new URLSearchParams(search);}}
class TextEncoder{encode(value){return new Uint8Array([...unescape(encodeURIComponent(value))].map(c=>c.charCodeAt(0)));}}
class FormData{constructor(f){this.data=Object.entries(f.values??{});}[Symbol.iterator](){return this.data[Symbol.iterator]();}}
class Option extends Element{constructor(text,value){super('option');this.textContent=text;this.value=value;}}
class CustomEvent{constructor(type){this.type=type;}}
const Node=Element,location={search:'',assign(){},replace(){}},console={log(){},warn(){},table(){}};
let fetchImpl=async()=>{throw new Error('Unexpected fetch');};const fetch=(...args)=>fetchImpl(...args);
const response=(data,status=200,type='application/json')=>({ok:status>=200&&status<300,status,headers:{get:()=>type},json:async()=>data});
const __mods={};
// Simulated clock for Python frontend tests; real browsers provide Performance.
const performance={get timeOrigin(){return Date.now();},now:()=>0};
