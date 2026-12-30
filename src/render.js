// node src/render.js            -> build/part*.mp4 (1080x1920, 30 fps), four pages in parallel
// PARTS=1,3 node src/render.js  -> only those 15 s parts (0-3)
// node src/render.js 2.5 9 ...  -> build/still_<t>.png for quick checks
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),{spawn}=require('child_process');
const root=path.join(__dirname,'..'),J=f=>JSON.parse(fs.readFileSync(path.join(root,f)));
const FPS=30,TOTAL=1800,JOBS=4,times=process.argv.slice(2).map(Number);
(async()=>{
  const b=await chromium.launch();
  const open=async()=>{const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>{console.error(e);process.exit(1)});
    await p.goto('file://'+path.join(root,'src/video.html'));await p.evaluate(([c,g])=>init(c,g),[J('build/cues.json'),J('config.json')]);return p};
  if(times.length){const p=await open();for(const t of times){await p.evaluate(t=>seek(t),t);await p.screenshot({path:path.join(root,`build/still_${t}.png`)})}}
  else await Promise.all((process.env.PARTS||'0,1,2,3').split(',').map(Number).map(async j=>{
    const p=await open(),n=TOTAL/JOBS;
    const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-framerate',FPS,'-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',path.join(root,`build/part${j}.mp4`)],{stdio:['pipe','inherit','inherit']});
    const done=new Promise((r,x)=>ff.on('close',c=>c?x(new Error('ffmpeg '+c)):r()));
    for(let f=j*n;f<(j+1)*n;f++){await p.evaluate(t=>seek(t),f/FPS);const s=await p.screenshot({type:'jpeg',quality:95});if(!ff.stdin.write(s))await new Promise(r=>ff.stdin.once('drain',r))}
    ff.stdin.end();await done;
  }));
  await b.close();
})();
