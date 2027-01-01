import {chromium} from 'playwright-core'
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {createWriteStream} from 'node:fs'
import {resolve,extname} from 'node:path'
import {once} from 'node:events'
const env=process.env, dir=resolve(env.SHOTS), W=+(env.WIDTH||1920), H=W*9/16
const browser=await chromium.launch({executablePath:env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--enable-gpu','--ignore-gpu-blocklist','--enable-unsafe-swiftshader','--disable-background-networking','--disable-renderer-backgrounding','--disable-background-timer-throttling']})
try{
const page=await browser.newPage({viewport:{width:W,height:H},serviceWorkers:'block'})
page.on('console',c=>console.log(c.text().slice(0,160)))
page.on('pageerror',e=>console.log(e.message))
const site='http://127.0.0.1:9877'
await page.route('**/*',async r=>{
 const u=new URL(r.request().url())
 if(u.origin!==site)return r.abort()
 if(u.pathname==='/')return r.fulfill({contentType:'text/html',body:'<!doctype html><body style="margin:0;background:#063f36"></body>'})
 const key=u.pathname.slice(1), parts=key.split('/')
 if(!/^(film|web|shots)\/[a-zA-Z0-9_.\/-]+$/.test(key)||parts.includes('..'))return r.abort()
 try{
 const file=parts[0]==='shots'?resolve(dir,parts.at(-1)):resolve(key)
 const contentType={'.js':'text/javascript','.png':'image/png','.jpg':'image/jpeg','.woff2':'font/woff2'}[extname(file)]
 if(!contentType)throw Error('type')
 await r.fulfill({contentType,body:await readFile(file)})
 }catch{console.log('missing',key);await r.abort()}
})
await page.goto(site)
await page.evaluate(async edition=>{
 const gl=document.createElement('canvas').getContext('webgl2')
 console.log('GPU',gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL))
 console.log('encoder',JSON.stringify(await VideoEncoder.isConfigSupported({codec:'avc1.64002a',width:innerWidth,height:innerHeight,bitrate:8000000,framerate:24,avc:{format:'annexb'}})))
 if(location.hash)return
 const {create}=await import(edition==='launch'?'/film/premiere.js':'/film/direct.js')
 window.draw=await create(innerWidth,innerHeight,edition)
},env.EDITION)
if(!env.RENDER){
 for(const t of (env.STILLS||'2,7,11,17,24,29,34,39,46,53,59,67,72,75,80,86,94,103,110,116,123').split(',').map(Number)){
 const b64=await page.evaluate(t=>draw(t).toDataURL('image/jpeg',.94).split(',')[1],t)
 await writeFile(resolve(dir,'f'+t+'.jpg'),Buffer.from(b64,'base64'))
 }
}
if(env.RENDER){
 const [begin,end]=env.RENDER.split(',').map(Number)
 const stream=createWriteStream(resolve(dir,(env.CUT||'take')+begin+'.h264'),{flags:'w'})
 await page.exposeFunction('writeChunk',async b=>{if(!stream.write(Buffer.from(b,'base64')))await once(stream,'drain')})
 await page.evaluate(async([start,end,fps])=>{
 let error=null,wait=Promise.resolve(),frames=0
 const encoder=new VideoEncoder({error:e=>{error=e},output:chunk=>{
 const data=new Uint8Array(chunk.byteLength);chunk.copyTo(data)
 let s='';for(let o=0;o<data.length;o+=16384)s+=String.fromCharCode(...data.subarray(o,o+16384))
 const b=btoa(s); wait=wait.then(()=>writeChunk(b));frames++
 }})
 encoder.configure({codec:'avc1.64002a',width:innerWidth,height:innerHeight,bitrate:10000000,framerate:fps,avc:{format:'annexb'},latencyMode:'realtime'})
 for(let i=start*fps;i<end*fps;i++){
 const canvas=draw(i/fps)
 const frame=new VideoFrame(canvas,{timestamp:Math.round(i*1e6/fps),duration:Math.round(1e6/fps)})
 encoder.encode(frame,{keyFrame:i%(fps*2)===0});frame.close()
 while(encoder.encodeQueueSize>5&&!error)await new Promise(ok=>setTimeout(ok,2))
 if(error)throw error
 if(i%fps===0){await wait;console.log('time',i/fps,new Date().toISOString())}
 }
 await encoder.flush();await wait;encoder.close()
 if(error||frames!==(end-start)*fps)throw Error('Incomplete render')
 },[begin,end,+(env.FPS||24)])
 stream.end();await once(stream,'finish')
}
}finally{await browser.close()}
