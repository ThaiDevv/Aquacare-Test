// Real X11 browser-window recording, including Chromium's address bar.
import {chromium} from '/home/thaidevvv/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright/index.mjs';
import fs from 'node:fs';
import path from 'node:path';
import {spawn, spawnSync} from 'node:child_process';
const root=process.cwd();
const out=path.join(root,'docs/testing/oop08/RUN-20261216-VISUAL');
fs.mkdirSync(out,{recursive:true});
const env={...process.env,DISPLAY:':92'};
const processes=[];
const start=(cmd,args,opts={})=>{let p=spawn(cmd,args,{env,stdio:'ignore',...opts});processes.push(p);return p;};
const delay=ms=>new Promise(r=>setTimeout(r,ms)); // Dwell for legible video frames, not UI assertions.
const now=()=>new Date().toISOString();
const records=process.argv.includes('--config-only')?JSON.parse(fs.readFileSync(path.join(out,'observations.json'))).filter(x=>x.case==='02'):[];
const event=(data)=>{records.push({at:now(),...data});fs.writeFileSync(path.join(out,'observations.json'),JSON.stringify(records,null,2));console.log(data);};
async function ready(url){for(let i=0;i<100;i++){try{if((await fetch(url)).ok)return;}catch{}await delay(100);}throw Error('server not ready');}
let browser,recorder,term;
try{
start(path.join(root,'.qa-oop14/capture-tools/root/usr/bin/Xvfb'),[':92','-screen','0','1600x1000x24','-nolisten','tcp']);
await delay(500);
const web=path.join(root,'.qa-oop14/run.doVkOw/web');
const startVite=(value,name)=>{const log=fs.openSync(path.join(out,name+'.log'),'w');return start('npm',['run','dev','--','--host','127.0.0.1','--port','5173','--strictPort'],{cwd:web,env:{...env,VITE_KONG_BASE_URL:value},detached:true,stdio:['ignore',log,log]});};
let vite=startVite('http://localhost:8000','02-vite');await ready('http://127.0.0.1:5173');
browser=await chromium.launch({headless:false,executablePath:'/home/thaidevvv/.cache/ms-playwright/chromium-1248/chrome-linux64/chrome',env,args:['--ozone-platform=x11','--window-position=0,0','--window-size=1600,1000','--no-default-browser-check','--disable-infobars']});
const context=await browser.newContext({viewport:null});
const page=await context.newPage();
const cdp=await context.newCDPSession(page);
const {windowId}=await cdp.send('Browser.getWindowForTarget');
const bounds=async(left,top,width,height)=>cdp.send('Browser.setWindowBounds',{windowId,bounds:{windowState:'normal',left,top,width,height}});
await bounds(0,0,1600,1000);
if(!process.argv.includes('--config-only')){
recorder=start('/usr/bin/ffmpeg',['-y','-f','x11grab','-framerate','15','-video_size','1600x1000','-i',':92.0','-c:v','libopenh264','-b:v','2500k','-pix_fmt','yuv420p',path.join(out,'02-navigation.mp4')],{stdio:['pipe','ignore',fs.openSync(path.join(out,'02-recorder.log'),'w')]});
await delay(600);
const routes={'/':'Cổng Người nuôi','/farmer':'Cổng Người nuôi','/admin':'Cổng Quản trị','/warehouse':'Cổng Kho','/installation':'Cổng KTV lắp đặt','/maintenance':'Cổng KTV bảo trì','/support':'Cổng CSKH','/qa-not-found':'Không tìm thấy trang'};
for(const [route,title] of Object.entries(routes)){
 for(const operation of route==='/'||route==='/qa-not-found'?['direct']:['direct','reload']){
  const started=now();
  if(operation==='direct')await page.goto('http://127.0.0.1:5173'+route);else await page.reload();
  await page.getByRole('heading',{level:1,name:title,exact:true}).waitFor();
  const actual=await page.locator('h1').innerText();
  event({case:'02',route,operation,started,url:page.url(),h1:actual,passed:actual===title});
  await delay(1700);
 }
}
if(recorder.exitCode!==null)throw Error('Recorder exited; see 02-recorder.log');
recorder.stdin.write('q');await new Promise(r=>recorder.on('exit',r));recorder=null;
}
process.kill(-vite.pid,'SIGTERM');await new Promise(r=>vite.on('exit',r));
await bounds(0,240,1600,760);
for(const [name,value,expected] of [['missing','','Thiếu biến môi trường VITE_KONG_BASE_URL'],['invalid','not-a-url','VITE_KONG_BASE_URL không phải địa chỉ URL hợp lệ.'],['restored','http://localhost:8000','Cổng Người nuôi']]){
 const script=path.join(root,'.qa-oop14','capture-'+name+'.sh');
 fs.writeFileSync(script,`#!/bin/bash\ncd '${web}'\nexport VITE_KONG_BASE_URL='${value}'\nnpm run dev -- --host 127.0.0.1 --port 5173 --strictPort --clearScreen false &\nvite_pid=$!\nsleep 0.4\nprintf '\\nTC-OOP8-04: ${name}\\n'\nprintf 'VITE_KONG_BASE_URL=<%s>\\n' "$VITE_KONG_BASE_URL"\ndate --iso-8601=seconds\nwait "$vite_pid"\n`);
 term=start(path.join(root,'.qa-oop14/capture-tools/root/usr/bin/xterm'),['-geometry','155x10+0+0','-fa','DejaVu Sans Mono','-fs','11','-bg','white','-fg','black','-title','TC-OOP8-04 — Vite configuration','-e','bash',script],{detached:true});
 await ready('http://127.0.0.1:5173');
 const started=now();await page.goto('http://127.0.0.1:5173/');
 await page.getByText(expected,{exact:false}).first().waitFor();
 const text=await page.locator('body').innerText();
 await delay(700);
 const result=spawnSync('/usr/bin/import',['-display',':92','-window','root',path.join(out,'04-'+name+'.png')],{env,encoding:'utf8'});
 if(result.status!==0)throw Error(result.stderr);
 event({case:'04',variant:name,started,url:page.url(),configuration:value,body:text,passed:text.includes(expected),screenshot:'04-'+name+'.png'});
 process.kill(-term.pid,'SIGTERM');await new Promise(r=>term.on('exit',r));term=null;
 await delay(300);
}
event({platform:'Chromium headed on isolated Xvfb display :92; full display recording includes browser chrome; screenshots show real xterm process and application together',userAgent:await page.evaluate(()=>navigator.userAgent)});
}finally{
 if(recorder){recorder.stdin.write('q');await delay(1000);}
 if(browser)await browser.close();
 for(const p of processes.reverse())if(p.exitCode===null){try{if(p.spawnargs[0].endsWith('xterm')||p.spawnargs[0]==='npm')process.kill(-p.pid,'SIGTERM');else p.kill();}catch{}}
}
