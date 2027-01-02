/* مصحف التهجي: يعمل بلا إنترنت. أول تشغيل متصل يحفظ التطبيق كله (عدا التلاوات، تُحفظ عند سماعها) */
const C="tahajji-v41",A="tahajji-assets",H="tahajji-hash";
const CORE=["./","./index.html","./about.html","./mujam-v9.html","./manifest.webmanifest","./img/title.png","./img/icon-192.png","./tj.json","./recl.json"];
self.addEventListener("install",e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener("activate",e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>![C,A,H].includes(k)).map(k=>caches.delete(k)))).then(()=>self.clients.claim()).then(()=>{warm()}))});
let warming=false;
async function warm(){if(warming)return;warming=true;try{
 const r=await fetch("./offline.json",{cache:"no-store"});if(!r.ok)return;const list=await r.json();
 const a=await caches.open(A),hc=await caches.open(H);let old={};try{const m=await hc.match("./_h");if(m)old=await m.json()}catch(x){}
 const done=Object.assign({},old);let n=0;
 for(const [p,h] of Object.entries(list)){if(p.endsWith(".html"))continue;const u="./"+p;
  if(old[p]===h&&await a.match(u))continue;
  try{const res=await fetch(u,{cache:"no-store"});if(res.ok){await a.put(u,res);done[p]=h;if(++n%25===0)await hc.put("./_h",new Response(JSON.stringify(done)))}}catch(x){}}
 await hc.put("./_h",new Response(JSON.stringify(done)))}finally{warming=false}}
self.addEventListener("message",e=>{if(e.data==="warm")warm()});
self.addEventListener("fetch",e=>{const r=e.request;if(r.method!=="GET"||new URL(r.url).origin!==location.origin)return;
 const url=new URL(r.url),html=r.mode==="navigate"||url.pathname.endsWith(".html")||url.pathname.endsWith("/");
 if(html){e.respondWith(fetch(r).then(res=>{const cp=res.clone();caches.open(C).then(c=>c.put(r,cp));return res}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match("./index.html"))));return}
 if(url.pathname.endsWith("/offline.json"))return;
 e.respondWith(caches.match(r,{ignoreSearch:true}).then(m=>m||fetch(r).then(res=>{if(res.ok){const cp=res.clone();caches.open(A).then(c=>c.put(r,cp))}return res})))});
