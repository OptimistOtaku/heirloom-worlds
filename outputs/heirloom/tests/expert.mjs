import {chromium} from 'playwright-core'
import {existsSync} from 'node:fs'
import assert from 'node:assert/strict'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p=>p&&existsSync(p))
const origin='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||'8731')
const browser=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader']})
try{
  for(const [width,height,flat] of [[1280,720,false],[537,615,false],[390,844,false],[1440,900,false],[390,844,true]]){
    const page=await browser.newPage({viewport:{width,height},reducedMotion:'reduce'})
    const errors=[]
    page.setDefaultTimeout(35000)
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    await page.route('**/*',req=>{
      const url=req.request().url()
      if(new URL(url).origin===origin||/^(data|blob):/.test(url))return req.continue()
      errors.push('External request '+url)
      return req.abort()
    })
    if(flat)await page.addInitScript(()=>{
      const ctx=HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext=function(type,...args){
        return type==='webgl2'?null:ctx.call(this,type,...args)
      }
    })
    const shot=async name=>{
      if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/expert-'+name+'-'+width+(flat?'-flat':'')+'.png'})
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+' overflow')
    }
    const click=selector=>page.locator(selector).click()
    const reply=action=>page.waitForResponse(r=>new URL(r.url()).pathname==='/api/expert'&&
      (action?r.request().method()==='POST'&&r.request().postDataJSON().action===action:r.request().method()==='GET')).then(r=>r.json())
    const ready=()=>page.waitForFunction(()=>document.querySelector('#screen')?.dataset.stage&&
      !document.querySelector('#panel').inert&&document.querySelector('#loading').hidden)
    const start=async selector=>{
      const pending=reply()
      if(selector)await click(selector)
      else await page.goto(origin+'/expert.html')
      const state=await pending
      await ready()
      return state
    }
    await page.goto(origin+'/expert.html?study=proxy')
    await page.waitForSelector('#why')
    await page.evaluate(()=>document.fonts.ready)
    await shot('study')
    if(width>=1280)assert.ok(await page.locator('#why').evaluate(el=>el.getBoundingClientRect().bottom<=innerHeight+1))
    assert.equal(await page.locator('[data-cost]').count(),6)
    for(const t of await page.locator('[data-cost]').all()){
      await t.click()
      assert.equal(await t.getAttribute('aria-pressed'),'true')
      assert.ok((await page.locator('#origin').innerText()).includes((await t.getAttribute('data-cost')).padStart(4,'0')))
    }
    await click('#why')
    assert.match(await page.locator('#detail').innerText(),/30 offline comparisons/)
    await shot('explanation')
    await click('#close')
    let run=await start('#studyLink')
    const answer=async selector=>{
      const pending=reply('answer')
      await click(selector)
      const state=await pending
      assert.equal(state.revision,run.revision+1)
      run=state
      await page.waitForFunction(s=>document.querySelector('#screen')?.dataset.stage===s,run.stage)
      await ready()
    }
    const vote=async()=>{
      const [a,b]=run.case.facts.map(f=>f.travel)
      const side=a<b?'A':'B'
      await answer(a===b?'#either':run.revision?'#pick'+side:'[data-pin="'+side+'"]')
    }
    await page.evaluate(()=>document.fonts.ready)
    await shot('teach')
    assert.equal(run.stage,'teach')
    await click('#guide')
    await click('#close')
    await answer('#missing')
    assert.equal(run.reason,'missing')
    assert.equal(await page.locator('#approve').count(),0)
    await shot('blocked')
    await click('#again')
    run=await start('#discard')
    while(run.stage==='teach')await vote()
    assert.equal(run.stage,'exam')
    await shot('blind')
    const seal=run.seal
    assert.equal(seal.length,12)
    while(run.stage==='exam'){
      for(const k of ['lesson','id','program','score','results','trials','prediction'])assert.equal(run[k],undefined)
      assert.equal(await page.locator('#approve,[data-check]').count(),0)
      assert.equal(run.seal,seal)
      await vote()
    }
    assert.equal(run.stage,'review')
    assert.equal(run.score.learned,6)
    assert.equal(run.seal,seal)
    await shot('review')
    await click('[data-check="1"]')
    await click('#hide')
    assert.match(await page.locator('#mapNote').innerText(),/abstains/)
    await shot('defer')
    await click('#revoke')
    assert.match(await page.locator('#mapNote').innerText(),/restored/)
    await click('#full')
    await click('[data-trip="1383"]')
    assert.ok(await page.locator('#approve').isDisabled())
    await click('#consent')
    const pending=reply('approve')
    await click('#approve')
    const shift=await pending
    assert.equal(shift.route,1383)
    assert.equal(shift.lanes[1].rule,'discovered/'+run.id)
    assert.deepEqual(shift.lanes[0].visited,shift.lanes[1].visited)
    assert.equal(shift.lanes[0].visited.length,1)
    await page.waitForSelector('#revoke')
    assert.equal(await page.evaluate(()=>sessionStorage.getItem('heirloom.handoff')),null)
    await shot('inherited')
    await click('#revoke')
    await page.waitForSelector('#inherit')
    assert.equal(await page.locator('#right b').innerText(),await page.locator('#left b').innerText())
    assert.deepEqual(errors,[])
    await page.close()
    console.log(width,height,flat?'2D':'3D','expert flow passed')
    if(process.env.QUICK)break
  }
}finally{await browser.close()}
