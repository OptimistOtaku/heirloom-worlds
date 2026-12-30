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
      if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/discovery-'+name+'-'+width+(flat?'-flat':'')+'.png'})
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+' overflow')
    }
    const click=selector=>page.locator(selector).click()
    const reply=action=>page.waitForResponse(r=>new URL(r.url()).pathname==='/api/discover'&&
      (action?r.request().method()==='POST'&&r.request().postDataJSON().action===action:r.request().method()==='GET')).then(r=>r.json())
    const ready=()=>page.waitForFunction(()=>document.querySelector('#screen')?.dataset.stage&&
      !document.querySelector('#panel').inert&&document.querySelector('#loading').hidden)
    const start=async selector=>{
      const pending=reply()
      if(selector)await click(selector)
      else await page.goto(origin+'/discover.html')
      const state=await pending
      await ready()
      return state
    }
    let s=await start()
    await page.evaluate(()=>document.fonts.ready)
    assert.equal(s.mode,'archive')
    assert.equal(s.stage,'review')
    assert.equal(s.evidence.learned,316)
    assert.equal(s.evidence.base,331)
    assert.equal(s.evidence.all,452)
    assert.equal(await page.locator('[data-check]').count(),s.results.length)
    assert.equal(await page.locator('[data-trip]').count(),6)
    assert.match(await page.locator('#match').innerText(),/13 × 4.3 = 67.6/)
    assert.ok(await page.locator('#evidence').evaluate(el=>el.scrollWidth<=el.clientWidth+1))
    await shot('archive')
    await click('#evidence')
    const detail=await page.locator('#sheet').innerText()
    for(const n of [s.evidence.learned,s.evidence.base,s.evidence.best12])assert.ok(detail.includes(String(n)))
    await shot('evidence')
    await click('#close')
    await click('[data-check="2"]')
    assert.equal(await page.locator('[data-check="2"]').getAttribute('aria-pressed'),'true')
    assert.ok((await page.locator('#mapNote').innerText()).includes(s.results[2].choice))
    await click('#origin')
    assert.equal(await page.locator('#sheet tr[data-fact="twoHop"] td').count(),2)
    await click('#close')
    await click('[data-trip="3"]')
    const handoff=reply('approve')
    await click('#approve')
    const run=await handoff
    assert.equal(run.route,s.trials[3].route)
    assert.ok(run.lanes[1].rule)
    assert.deepEqual(run.lanes[0].visited,run.lanes[1].visited)
    assert.equal(run.lanes[1].visited.length,1)
    await page.waitForSelector('#revoke')
    assert.equal(await page.evaluate(()=>sessionStorage.getItem('heirloom.handoff')),null)
    await shot('inherited')
    await click('#revoke')
    await page.waitForSelector('#inherit')
    assert.equal(await page.locator('#right b').innerText(),await page.locator('#left b').innerText())
    await shot('revoked')

    s=await start()
    s=await start('#teach')
    assert.equal(s.mode,'teach')
    assert.equal(s.stage,'teach')
    await shot('teach')
    assert.ok(await page.evaluate(()=>document.querySelector('#missing').getBoundingClientRect().bottom<=innerHeight+1),'controls clipped at '+width)
    const answer=async selector=>{
      const pending=reply('answer')
      await click(selector)
      const next=await pending
      assert.equal(next.revision,s.revision+1)
      await page.waitForFunction(stage=>document.querySelector('#screen').dataset.stage===stage,next.stage)
      await ready()
      s=next
    }
    await answer('#missing')
    assert.equal(s.stage,'blocked')
    assert.equal(await page.locator('#approve').count(),0)
    await shot('blocked')
    s=await start('#again')
    const pick=async()=>{
      const [a,b]=s.case.facts.map(f=>f.twoHop)
      assert.deepEqual(await page.locator('#screen tr[data-fact="twoHop"] td').allTextContents(),[a+'s',b+'s'])
      if(a===b)return answer('#either')
      const letter=a<b?'A':'B'
      await answer(s.revision?'#pick'+letter:'[data-pin="'+letter+'"]')
    }
    while(s.stage==='teach')await pick()
    assert.equal(s.stage,'exam')
    await shot('challenge')
    while(s.stage==='exam'){
      for(const key of ['lesson','results','prediction','program','trials'])assert.equal(s[key],undefined,key)
      assert.equal(await page.locator('[data-check],#approve').count(),0)
      await pick()
    }
    assert.equal(s.stage,'review')
    assert.equal(s.results.length,3)
    assert.ok(s.results.every(r=>r.agree))
    assert.equal(await page.locator('#screen h1').innerText(),s.lesson)
    assert.equal(await page.locator('[data-trip]').count(),6)
    await page.waitForSelector('#approve')
    await shot('review')
    await click('[data-check="1"]')
    assert.equal(await page.locator('[data-check="1"]').getAttribute('aria-pressed'),'true')
    assert.deepEqual(errors,[])
    await page.close()
    console.log(width,height,flat?'flat':'3D','passed')
    if(process.env.QUICK)break
  }
}finally{await browser.close()}
