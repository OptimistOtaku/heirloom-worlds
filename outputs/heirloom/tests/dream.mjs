import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {existsSync} from 'node:fs'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x && existsSync(x))
const url='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||'8731')+'/'
const browser=await chromium.launch({executablePath,headless:true})
try{
  for(const [width,height] of [[1440,900],[390,844],[1280,720]]){
    const page=await browser.newPage({viewport:{width,height},acceptDownloads:false})
    page.setDefaultTimeout(10000)
    const errors=[], outgoing=[]
    page.on('request',r=>{if(r.method()==='POST')outgoing.push(r.url())})
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())})
    page.on('request',r=>{if(!r.url().startsWith(url))errors.push(r.url())})
    const nav=id=>page.locator('nav [data-act="'+id+'"]').click()
    const control=id=>page.locator('[data-dream="'+id+'"]')
    const click=id=>control(id).click()
    async function shot(name){
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
        document.getElementById('dream').scrollWidth<=document.getElementById('dream').clientWidth+1))
      if(process.env.SHOTS){
        await page.evaluate(()=>{document.getElementById('dream').scrollTop=0;window.scrollTo(0,0)})
        await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+'.png',fullPage:true})
      }
    }
    async function matches(n){
      await page.locator('#dream-matches').filter({hasText:n}).waitFor()
    }
    await page.goto(width===1440?url+'#dream':url)
    if(width!==1440){
      await page.locator('h1').waitFor()
      await nav('dream')
    }
    await control('skills').waitFor()
    await page.evaluate(()=>document.fonts.ready)
    assert.equal(page.url(),url+'#dream')
    await shot('dream')
    assert.match(await page.locator('#dream').innerText(),/101,964/)
    assert.equal(await page.locator('.dream-row').count(),6)
    await click('review')
    assert.equal(await control('review').getAttribute('aria-pressed'),'true')
    await click('defer')
    assert.equal(await control('review').getAttribute('aria-pressed'),'false')
    await click('blind')
    await shot('blind')
    for(let i=0;i<6;i++){
      assert.equal(await page.locator('.rv-option').count(),2)
      assert.deepEqual((await page.locator('.rv-option .eyebrow').allTextContents()).map(t=>t.trim()),['Possible order','Possible order'])
      assert.equal(await page.locator('.rv-reveal').count(),0)
      if(i===0)await click('pick-pass')
      else await page.locator('.rv-option button').first().click()
      await page.locator('.rv-reveal').waitFor()
      if(i===0){
        assert.match(await page.locator('.rv-reveal').innerText(),/Neither proposal matched/)
        await shot('review')
      }
      await click('advance')
    }
    assert.equal(outgoing.length,0)
    assert.match(await page.locator('.rv-final').innerText(),/deferred 1/)
    await click('inherit-local-review')
    await control('revoke-local-review').waitFor()
    assert.match(await page.locator('.rv-final').innerText(),/342,451/)
    await click('revoke-local-review')
    await control('inherit-local-review').waitFor()
    await click('again')
    await click('atlas')
    await click('categories')
    assert.equal(await page.locator('.dream-row').count(),10)
    await click('row-1')
    assert.match(await page.locator('#dream-detail').innerText(),/outside the shortlist/)
    await click('patterns');await click('row-0');await click('try')
    await matches('328,215')
    assert.equal((await (await page.request.get(url+'api/dream/skill')).json()).skills.length,2)
    assert.equal((await (await page.request.get(url+'api/dream/receipt')).json()).comparisons,1290537)
    await click('inherit-local');await matches('342,451')
    await click('inherit-boundary');await matches('344,933')
    await click('replay-local');await click('gain')
    await shot('inherit')
    await click('loss');await click('next');await click('previous')
    assert.match(await page.locator('#dream-detail').innerText(),/misses the recorded stop/)
    await click('revoke-local');await matches('330,697')
    assert.match(await page.locator('#dream-detail').innerText(),/matches the recorded stop/)
    await click('inherit-all');await matches('344,933')
    await click('revoke-all');await matches('328,215')
    assert.match(await page.locator('#dream').innerText(),/50,450/)
    await shot('revoked')
    await click('atlas');await nav('step0')
    await page.locator('#stage').waitFor()
    assert.equal(page.url(),url)
    await nav('reset');await nav('dream')
    await control('review').waitFor()
    assert.equal(await control('defer').getAttribute('aria-pressed'),'false')
    await click('skills');await matches('328,215')
    assert.deepEqual(errors,[])
    await page.close()
    console.log('Verified Dream Engine, evidence, inheritance and revocation at '+width+'x'+height)
  }
}finally{await browser.close()}
