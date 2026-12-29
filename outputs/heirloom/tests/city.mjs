import {chromium} from 'playwright-core'
import {existsSync} from 'node:fs'
import assert from 'node:assert/strict'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x && existsSync(x))
const url='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||'8731')+'/'
const browser=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader']})
try{
  for(const [width,height,flat] of [[1440,900,false],[390,844,false],[1280,720,false],[1280,720,true]]){
    const page=await browser.newPage({viewport:{width,height}})
    page.setDefaultTimeout(30000)
    const errors=[]
    page.on('pageerror',e=>{console.log(e.message);errors.push(e.message)})
    page.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,320));errors.push(m.text())}})
    page.on('request',r=>{if(!r.url().startsWith(url))errors.push(r.url())})
    if(flat)await page.addInitScript(()=>{
      const impl=HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext=function(type,...args){
        return type==='webgl2'?null:impl.call(this,type,...args)
      }
    })
    const click=id=>page.locator('#'+id).click()
    const shot=async name=>{
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
      if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+(flat?'-2d':'')+'.png'})
    }
    await page.goto(url)
    await page.locator('.world-link').click()
    await page.locator('#loading').waitFor({state:'hidden'})
    await page.locator('#tagText').waitFor({state:'visible'})
    await page.evaluate(()=>document.fonts.ready)
    assert.equal(await page.locator('#routes option').count(),3052)
    assert.equal(await page.locator('#stopName').innerText(),'Depot GP')
    assert.equal(await page.locator('#insight').innerText(),'Planner IO · Recorded WT')
    assert.equal(await page.locator('#tagText').innerText(),'Ask expert')
    assert.equal((await page.locator('.caption').innerText()).includes('fallback'),flat)
    await shot('city')
    await click('next')
    assert.equal(await page.locator('#stopName').innerText(),'Stop WT')
    assert.equal(new URL(page.url()).search,'?route=661&stop=2')
    await page.reload()
    await page.locator('#loading').waitFor({state:'hidden'})
    assert.equal(await page.locator('#stopName').innerText(),'Stop WT')
    await click('jump')
    assert.match(await page.locator('#insight').innerText(),/Recorded/)
    await page.locator('[data-camera="follow"]').click()
    await click('speed')
    await click('play')
    const current=await page.locator('#scrub').inputValue()
    await page.waitForFunction(i=>document.getElementById('scrub').value!==i,current)
    await click('play')
    await click('night')
    await page.waitForTimeout(1400)
    await shot('night')
    await page.locator('[data-camera="overview"]').click()
    await shot('overview')
    await click('zoomIn');await click('zoomOut');await click('reset')
    await click('sources')
    assert.match(await page.locator('#sourceDetail').innerText(),/Wave 4/)
    await click('closeInfo')
    await page.locator('#scrub').press('End')
    await page.waitForFunction(()=>document.querySelector('#next').disabled)
    assert.equal(await page.locator('#insight').innerText(),'End of recorded route')
    await click('prev')
    await page.locator('#routes').selectOption('0')
    await page.locator('#loading').waitFor({state:'hidden'})
    assert.equal(await page.locator('#stopName').innerText(),'Depot UZ')
    await page.reload()
    await page.locator('#loading').waitFor({state:'hidden'})
    assert.equal(await page.locator('#stopName').innerText(),'Depot UZ')
    assert.deepEqual(errors,[])
    console.log(width,height,flat?'2D fallback':'WebGL2','passed')
    await page.close()
  }
}finally{await browser.close()}
