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
      if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+(flat?'-flat':'')+'.png'})
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+' overflow')
    }
    const click=selector=>page.locator(selector).click()
    const reply=action=>page.waitForResponse(r=>new URL(r.url()).pathname==='/api/interview'&&
      (action?r.request().method()==='POST'&&r.request().postDataJSON().action===action:r.request().method()==='GET')).then(r=>r.json())
    const ready=()=>page.waitForFunction(()=>document.querySelector('#screen')?.dataset.stage&&
      !document.querySelector('#panel').inert&&document.querySelector('#loading').hidden)
    let pending=reply()
    await page.goto(origin+'/interview.html')
    let s=await pending
    await ready()
    await page.evaluate(()=>document.fonts.ready)
    await shot('teach')
    assert.equal(s.possible,12)
    assert.ok(await page.evaluate(()=>document.querySelector('#missing').getBoundingClientRect().bottom<=innerHeight+1),'controls clipped at '+width)
    const answer=async (wrong=false,pin=false)=>{
      const pair=s.case.facts
      const pick=Number(pair[0].travel>pair[1].travel)^Number(wrong)
      const letter='AB'[pick]
      const wait=reply('answer')
      await click(pin?'[data-pin="'+letter+'"]':'#pick'+letter)
      const next=await wait
      await page.waitForFunction(stage=>document.querySelector('#screen').dataset.stage===stage,next.stage)
      await ready()
      assert.equal(next.revision,s.revision+1)
      s=next
    }
    if(width===1280||flat){
      await click('#guide')
      await click('#close')
      await click('#missing')
      await page.fill('#note','<b>Where do I check the parcel count?</b>')
      await click('#askLocal')
      await page.waitForSelector('#context')
      console.log('Follow-up shown',await page.locator('#detail .eyebrow').innerText())
      await page.selectOption('#intent','source')
      await page.fill('#context','<i>Package manifest</i>')
      await shot('follow-up')
      await click('#block')
      await page.waitForSelector('[data-stage=blocked]')
      assert.equal(await page.locator('#blocked b,#blocked i,#approve').count(),0)
      assert.match(await page.locator('#blocked').innerText(),/Package manifest/)
      await shot('missing')
      pending=reply()
      await click('#again')
      s=await pending
      await ready()
      while(s.stage==='teach')await answer()
      while(s.stage==='exam')await answer(s.tested===0)
      assert.equal(s.stage,'blocked')
      assert.equal(await page.locator('#approve').count(),0)
      await shot('refusal')
      pending=reply()
      await click('#restart')
      s=await pending
      await ready()
    }
    while(s.stage==='teach')await answer(false,!s.revision)
    assert.equal(s.stage,'exam')
    await shot('challenge')
    while(s.stage==='exam'){
      assert.equal(s.lesson,undefined)
      assert.equal(s.results,undefined)
      await answer()
    }
    assert.equal(s.stage,'review')
    assert.equal(s.lesson,'Shorter drive')
    assert.equal(await page.locator('[data-trip]').count(),6)
    await shot('review')
    await click('[data-check="2"]')
    await click('[data-trip="3"]')
    const handoff=reply('approve')
    await click('#approve')
    const run=await handoff
    assert.equal(run.route,1383)
    assert.equal(run.lanes[1].rule,'trial/travel')
    assert.deepEqual(run.lanes.map(l=>l.visited),[['NV'],['NV']])
    await page.waitForSelector('#revoke')
    assert.equal(await page.evaluate(()=>sessionStorage.getItem('heirloom.handoff')),null)
    await shot('inherited')
    if(width===1280||flat){
      const result=page.waitForResponse(r=>r.url().endsWith('/api/dispatch')&&r.request().method()==='POST')
      await click('#finish')
      const {lanes}=await (await result).json()
      assert.deepEqual(lanes.map(l=>Math.round(l.travel*10)/10),[s.trials[3].before,s.trials[3].after])
      await page.waitForSelector('.diagrams')
      await shot('finished')
    }else{
      await click('#revoke')
      await page.waitForSelector('#inherit')
      assert.equal(await page.locator('#right b').innerText(),await page.locator('#left b').innerText())
    }
    assert.deepEqual(errors,[])
    await page.close()
    console.log(width,height,flat?'flat':'3D','passed')
    if(process.env.QUICK)break
  }
}finally{await browser.close()}
