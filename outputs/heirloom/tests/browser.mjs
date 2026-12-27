import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {existsSync} from 'node:fs'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x && existsSync(x))
const browser=await chromium.launch({executablePath,headless:true})
try{
  for(const [width,height] of [[1440,900],[390,844],[1280,720]]){
    const page=await browser.newPage({viewport:{width,height},acceptDownloads:false})
    const errors=[]
    page.setDefaultTimeout(6000)
    page.on('pageerror',err=>{console.log(err.message);errors.push(err.message)})
    page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())})
    page.on('request',r=>{if(!r.url().startsWith('http://127.0.0.1:8731/'))errors.push(r.url())})
    const click=id=>page.locator('[data-act="'+id+'"]:visible').last().click()
    async function shot(name){
      if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+'.png',fullPage:true})
    }
    await page.goto('http://127.0.0.1:8731/')
    await page.locator('h1').waitFor()
    await page.evaluate(()=>document.fonts.ready)
    await shot('world')
    assert.equal(await page.locator('h1').textContent(),'Why skip the closest stop?')
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await click('play')
    await page.waitForFunction(()=>+document.getElementById('slider').value>0)
    await click('play')
    await click('speed');await click('in');await click('fit')
    await click('view-baseline')
    assert.match(await page.locator('#route').innerText(),/Nearest/)
    await click('rewind');await click('sources');await click('close')
    await click('next');await click('curve')
    await page.locator('#weight').focus()
    await page.keyboard.press('Home')
    assert.match(await page.locator('#weightScore').textContent(), /961 matches/)
    await click('close')
    await click('next')
    assert.match(await page.locator('h1').textContent(),/breaks/)
    await click('next');await click('transfer')
    await page.locator('[data-act="results"]').waitFor()
    await shot('results')
    assert.match(await page.locator('#lab').innerText(),/431 \/ 587/)
    await click('failure');await click('view-baseline')
    await click('results');await click('gallery');await click('case-0')
    await click('traces');await click('close')
    await click('reset')
    assert.deepEqual(errors,[])
    await page.close()
    console.log('Passed replay, learning, transfer and trace review at '+width+'x'+height)
  }
}finally{await browser.close()}
