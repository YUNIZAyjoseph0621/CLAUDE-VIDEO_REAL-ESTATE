// node infographics/render.js : writes PNG cards and a PDF to infographics/output
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{
  const out=path.join(__dirname,'output');fs.mkdirSync(out,{recursive:true});
  const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});
  await p.goto('file://'+path.join(__dirname,'cards.html'));await p.evaluate(()=>document.fonts.ready);
  // report anything that spills out of its card
  console.log(await p.evaluate(()=>[...document.querySelectorAll('.card')].flatMap((c,i)=>{const e=c.querySelector('.ex')||c;return [c,e].filter(x=>x.scrollHeight>x.clientHeight+1||x.scrollWidth>x.clientWidth+1).map(x=>`overflow card ${i}: ${x.scrollHeight}/${x.clientHeight}`)})));
  const s=await p.$$('.card');
  for(let i=0;i<s.length;i++)await s[i].screenshot({path:path.join(out,`${String(i).padStart(2,'0')}-${i?'rule':'cover'}.png`)});
  await p.pdf({path:path.join(out,'10-sales-rules.pdf'),width:'1080px',height:'1350px',printBackground:true});
  await b.close();
})();
