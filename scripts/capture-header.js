// Films the profile header (assets/header.gif) from Pahwa Town, the game on aashishpahwa.com,
// with the site's own title styling over it.
//
//   npm install playwright && npx playwright install chromium
//   node scripts/capture-header.js <path to aashish-world/game> frames
//   ffmpeg -framerate 30 -i frames/f%03d.png -vf "fps=12,split[a][b];[a]palettegen=max_colors=200:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" -loop 0 assets/header.gif
const fs=require('fs'),http=require('http'),path=require('path');
const ROOT=path.resolve(process.argv[2]);const OUT=path.resolve(process.argv[3]);const PORT=8124;
const MIME={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp','.woff2':'font/woff2','.mp3':'audio/mpeg','.gif':'image/gif'};
const srv=http.createServer((q,r)=>{let rel=decodeURIComponent(q.url.split('?')[0]);if(rel.endsWith('/'))rel+='index.html';const f=path.normalize(path.join(ROOT,rel));if(!f.startsWith(ROOT))return r.writeHead(403).end();fs.readFile(f,(e,b)=>{if(e)return r.writeHead(404).end();r.writeHead(200,{'Content-Type':MIME[path.extname(f)]||'application/octet-stream'});r.end(b)})});
const HIDE=`#hud,#hud-more,#cta,#hint,#toast,#place,#alt,#action,#map-open,#chat,#chat-open,#noguide,#dpad,#esc-hint,#objective,#talkbar,#minimap,#guide,#leave,#skip-link{display:none!important}`;
const TITLE=`
#gh{position:fixed;inset:0;z-index:99999;pointer-events:none;font-family:Inter,system-ui,sans-serif}
#gh .scrim{position:absolute;inset:0;background:linear-gradient(90deg,rgba(9,18,15,.86) 0%,rgba(9,18,15,.62) 38%,rgba(9,18,15,0) 62%)}
#gh .box{position:absolute;left:44px;top:50%;transform:translateY(-50%)}
#gh .name{font:400 64px/0.95 Anton,Impact,sans-serif;color:#f5f2ea;letter-spacing:.01em;text-shadow:4px 4px 0 #0f1f1a}
#gh .bar{width:64px;height:9px;background:#c9f558;margin:16px 0 14px;box-shadow:3px 3px 0 #0f1f1a}
#gh .line{font-size:17px;color:#f5f2ea;opacity:.92;font-weight:500}
#gh .chips{display:flex;gap:8px;margin-top:16px}
#gh .chip{font:700 11px/1 Inter,sans-serif;letter-spacing:.16em;padding:7px 9px;border:2px solid #0f1f1a;box-shadow:3px 3px 0 #0f1f1a}
#gh .lime{background:#c9f558;color:#0f1f1a}#gh .cream{background:#f5f2ea;color:#0f1f1a}`;
const HTML=`<div class="scrim"></div><div class="box"><div class="name">AASHISH<br>PAHWA</div><div class="bar"></div>
<div class="line">Founder of Koso.ai &amp; Feedough. I speak AI, I teach AI.</div>
<div class="chips"><span class="chip lime">AASHISHPAHWA.COM</span><span class="chip cream">@OKAASHISH</span></div></div>`;
const {chromium}=require('playwright');
srv.listen(PORT,'127.0.0.1',async()=>{
  const b=await chromium.launch();
  const ctx=await b.newContext({viewport:{width:1280,height:440}});const p=await ctx.newPage();
  p.on('pageerror',e=>console.error('[page]',e.message));
  await p.goto(`http://127.0.0.1:${PORT}/index.html`,{waitUntil:'load'});
  await p.waitForFunction(()=>[...document.querySelectorAll('button')].some(b=>/explore on your own/i.test(b.textContent)&&b.offsetParent),null,{timeout:60000});
  await p.waitForTimeout(1000);
  await p.evaluate(()=>[...document.querySelectorAll('button')].find(b=>/explore on your own/i.test(b.textContent)).click());
  await p.waitForTimeout(30000);
  await p.evaluate(()=>{window.PT.emote=function(){return null;};});
  await p.waitForTimeout(4000);
  await p.evaluate(({hide,css,html})=>{
    const s=document.createElement('style');s.textContent=hide+css;document.head.appendChild(s);
    const canvas=document.querySelector('canvas');
    for(const el of document.querySelectorAll('body *')){
      if(el===canvas||el.contains(canvas)||el.closest('#gh'))continue;
      const cs=getComputedStyle(el);if(cs.position==='fixed'||cs.position==='absolute'){if(!el.querySelector('canvas'))el.style.setProperty('display','none','important');}
    }
    const d=document.createElement('div');d.id='gh';d.innerHTML=html;document.body.appendChild(d);
  },{hide:HIDE,css:TITLE,html:HTML});
  await p.evaluate(()=>{const sc=window.PT.game.scene.getScene('Town');const cam=sc.cameras.main;cam.stopFollow();cam.scrollX-=150/cam.zoom;sc.children.list.forEach(o=>{if(o.keys&&o.keys.up)o.setVisible(false);});sc.events.on('postupdate',()=>sc.children.list.forEach(o=>{if(o.keys&&o.keys.up)o.setVisible(false);}));});
  await p.evaluate(()=>document.fonts.ready);
  await p.waitForTimeout(800);
  const z=await p.evaluate(()=>window.PT.game.scene.getScene('Town').cameras.main.zoom);
  // Slow the game's clock to a quarter, so screenshots taken in real time land 4x closer together in game time.
  await p.evaluate(()=>{const K=0.25;const pn=performance.now.bind(performance);const base=pn();
    performance.now=()=>base+(pn()-base)*K;const raf=window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame=cb=>raf(t=>cb(base+(t-base)*K));});
  await p.waitForTimeout(1500);
  fs.mkdirSync(OUT,{recursive:true});
  await p.screenshot({path:path.join(OUT,'still.png')});
  const t0=Date.now();let n=0;
  while(Date.now()-t0<26000){await p.screenshot({path:path.join(OUT,'f'+String(n).padStart(3,'0')+'.png')});n++;}
  console.log(JSON.stringify({zoom:z,frames:n,fps:n/((Date.now()-t0)/1000)}));
  await b.close();srv.close();
});
