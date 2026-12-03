const {chromium}=require('playwright');const fs=require('fs');
const [,, mode, outdir, ...ts]=process.argv;
const B=process.env.B;
(async()=>{
 const html=fs.readFileSync(B+'/build/scene.html','utf8').replace('CUTDIR',B+'/cut');
 fs.writeFileSync(B+'/build/scene_run.html',html);
 const br=await chromium.launch({args:['--allow-file-access-from-files']});
 const pg=await br.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 pg.on('console',m=>console.log('console:',m.text()));pg.on('pageerror',e=>console.log('ERR',e.message));
 await pg.goto('file://'+B+'/build/scene_run.html');
 await pg.waitForFunction('window.READY===true',{timeout:30000});
 const shot=async(t,f)=>{await pg.evaluate(t=>setT(t),t);await pg.evaluate(()=>{const i=document.getElementById('person');return i.decode?i.decode().catch(()=>{}):0});await pg.screenshot({path:f,type:'jpeg',quality:92})};
 if(mode==='stills'){for(const t of ts){await shot(+t,`${outdir}/s_${t}.jpg`)}}
 else{const N=Math.round(17*90);for(let i=+(process.env.START||0);i<N;i++){await shot(i/90,`${outdir}/${String(i+1).padStart(4,'0')}.jpg`);if(i%180==0)console.log('frame',i)}}
 await br.close();
})();
