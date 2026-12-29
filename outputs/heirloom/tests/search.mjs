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
    const control=id=>page.locator('[data-search="'+id+'"]')
    const click=id=>control(id).click()
    async function shot(name){
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
        document.getElementById('dream').scrollWidth<=document.getElementById('dream').clientWidth+1))
      if(process.env.SHOTS){
        await page.evaluate(()=>{document.getElementById('dream').scrollTop=0;window.scrollTo(0,0)})
        await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+'.png',fullPage:true})
      }
    }
    await page.goto(url+'#search')
    await control('budget-5').waitFor()
    await page.evaluate(()=>document.fonts.ready)
    await shot('search')
    const payload=await (await page.request.get(url+'api/search')).json()
    assert.equal(payload.totals.missing,9895)
    assert.equal(payload.totals.proposal,345080)
    assert.ok(payload.cases.every(c=>!('actual' in c||'missing' in c||'inputs' in c||'kind' in c)))
    assert.equal((await (await page.request.get(url+'api/search/receipt')).json()).comparisons,860358)
    assert.equal(await control('pick').isDisabled(),true)
    await page.locator('.search-reliability summary').click()
    assert.equal(await page.locator('.search-calibration .selected').count(),1)
    assert.equal(await page.locator('.search-calibration [role=listitem]').count(),10)
    await shot('reliability')
    await click('budget-0')
    assert.equal(await page.locator('.search-side .search-focus').count(),0)
    assert.doesNotMatch(await page.locator('.search-list').innerText(),/Ask/)
    await click('budget-5')
    if(payload.full_queue){
      await click('queue')
      await control('nextpage').waitFor()
      assert.match(await page.locator('.search-page').innerText(),/21,898/)
      await shot('queue')
      await click('nextpage')
      await page.locator('.search-page').filter({hasText:'11–20'}).waitFor()
      await click('prevpage')
      await page.locator('.search-page').filter({hasText:'1–10'}).waitFor()
      await click('budget-10')
      await page.locator('.search-page').filter({hasText:'43,127'}).waitFor()
      await click('defer')
      await page.locator('.search-reveal').waitFor()
      await click('examples')
    }
    await click('case-0')
    assert.equal(await page.locator('a[href*="world.html?decision"]').count(),0)
    await page.locator('#search-stop').selectOption({index:1})
    await click('pick')
    await page.locator('.search-reveal').waitFor()
    assert.match(await page.locator('.search-reveal').innerText(),/matched/)
    const replay=page.getByRole('link',{name:/Replay this decision/})
    const first=payload.cases[0]
    assert.equal(await replay.getAttribute('href'),'/world.html?decision='+(first.id+1))
    const [world]=await Promise.all([page.waitForEvent('popup'),replay.click()])
    try{
      await world.locator('#loading').waitFor({state:'hidden'})
      await world.locator('#stopName').filter({hasText:first.current}).waitFor({timeout:15000})
      assert.equal(new URL(world.url()).searchParams.get('stop'),String(first.step))
      assert.equal(await world.locator('#insight').innerText(),'Planner matched '+first.proposal)
      await world.locator('#sources').click()
      assert.match(await world.locator('#decision').innerText(),/5% review target/)
    }finally{await world.close()}
    assert.equal(await page.locator('.search-reveal').count(),1)
    await shot('choice')
    await click('next')
    await click('defer')
    await page.locator('.search-reveal').waitFor()
    assert.match(await page.locator('.search-reveal').innerText(),/deferred/i)
    assert.equal(await replay.count(),1)
    await page.locator('#search-work > details summary').click()
    assert.equal(await page.locator('#search-work tbody tr').count(),5)
    if(payload.accepted_trace){
      assert.equal(await page.locator('#search-work details code').innerText(),payload.accepted_trace)
    }
    await shot('comparison')
    await page.locator('[data-dream="atlas"]').click()
    await page.locator('[data-dream="search"]').click()
    assert.equal(await page.locator('.search-reveal').count(),1)
    await nav('reset')
    await nav('dream')
    await page.locator('[data-dream="search"]').click()
    await control('pick').waitFor()
    assert.equal(await page.locator('.search-reveal').count(),0)
    assert.equal(outgoing.length,0)
    assert.deepEqual(errors,[])
    await page.close()
    console.log('Verified adaptive search, deferral, review and reset at '+width+'x'+height)
  }
}finally{await browser.close()}
