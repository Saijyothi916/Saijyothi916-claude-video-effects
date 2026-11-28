const {chromium}=require('playwright');
const N=Math.round(44.5*30), W=4;
(async()=>{const b=await chromium.launch({args:['--allow-file-access-from-files']});
await Promise.all([...Array(W).keys()].map(async w=>{const p=await b.newPage({viewport:{width:1080,height:1920}});
 await p.goto('file://'+process.cwd()+'/build/reel.html');await p.evaluate(()=>Promise.all([...document.fonts].map(f=>f.load())).catch(()=>0));await p.evaluate(()=>document.fonts.ready);
 for(let f=w;f<N;f+=W){await p.evaluate(t=>render(t),f/30);await p.evaluate(async()=>{const ims=[...document.querySelectorAll('image')];if(!ims.length)return;await Promise.all(ims.map(im=>{const i=new Image();i.src=im.getAttribute('href');return i.decode().catch(()=>0)}));await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));});await p.screenshot({path:`frames/${String(f).padStart(5,'0')}.jpg`,type:'jpeg',quality:94});}
}));await b.close();console.log('done')})();
