import {chromium} from 'playwright-core'
import {existsSync} from 'node:fs'
import {join} from 'node:path'
const out=process.env.SHOTS
const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe','/usr/bin/chromium'].find(p=>p&&existsSync(p))
const url='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||8731)
const b=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader']})
try{
  const page=await b.newPage({viewport:{width:1250,height:875},deviceScaleFactor:1.5,reducedMotion:'reduce'})
  await page.route('**/*',r=>r.request().url().startsWith(url+'/')?r.continue():r.abort())
  await page.goto(url+'/expert.html?study=proxy')
  await page.waitForSelector('#why')
  await page.evaluate(()=>document.fonts.ready)
  for(const route of [1383,1415,1835,927]){
    await page.locator('[data-cost="'+route+'"]').click()
    await page.mouse.move(15,30)
    await page.evaluate(()=>new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true)))))
    const {x,y,width,height}=await page.locator('#world').boundingBox()
    await page.screenshot({clip:{x:x+5,y:y+72,width:width-10,height:height-144},path:join(out,'city-'+route+'.png')})
    if(route===1415)await page.screenshot({path:join(out,'veto.png')})
  }
}finally{await b.close()}
