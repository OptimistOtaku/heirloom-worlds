import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {existsSync} from 'node:fs'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x&&existsSync(x))
const url='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||'8731')+'/'
const endpoint=url+'api/arena'

function winner(probes){
  const count=mask=>mask.toString(2).split('1').length-1
  return probes.filter(p=>p.groups.every(g=>g.gains>=g.losses)&&p.net>0)
    .sort((a,b)=>b.net-a.net||count(a.mask)-count(b.mask)||a.mask-b.mask)[0]?.mask??0
}

const browser=await chromium.launch({executablePath,headless:true})
try{
  for(const [width,height] of [[1440,900],[390,844],[1280,720]]){
    const page=await browser.newPage({viewport:{width,height}})
    page.setDefaultTimeout(30000)
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    page.on('request',r=>{
      if(!r.url().startsWith(url)||r.method()==='POST'&&r.url()!==endpoint)errors.push(r.url())
    })
    const arena=page.locator('#arena-work')
    const action=id=>arena.locator('[data-arena="'+id+'"]')
    const row=mask=>arena.locator('[data-mask="'+mask+'"]')
    async function post(button){
      const [response]=await Promise.all([
        page.waitForResponse(r=>r.url()===endpoint&&r.request().method()==='POST'),
        button.click()
      ])
      assert.equal(response.status(),200)
      const next=await response.json()
      await page.locator('#arena-work[aria-busy=false] button:enabled').first().waitFor()
      return next
    }
    async function check(name){
      assert.doesNotMatch(await arena.innerText(),/undefined|NaN|\[object Object\]/)
      assert.ok(await page.evaluate(()=>{
        const dream=document.querySelector('#dream')
        return document.documentElement.scrollWidth<=innerWidth&&dream.scrollWidth<=dream.clientWidth+1
      }),name+' overflow')
      if(process.env.SHOTS){
        await page.evaluate(()=>{document.querySelector('#dream').scrollTop=0;window.scrollTo(0,0)})
        await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+'.png',fullPage:true})
      }
    }
    const [response]=await Promise.all([page.waitForResponse(r=>r.url()===endpoint),page.goto(url+'#arena')])
    assert.equal(response.status(),200)
    const {study}=await response.json()
    await action('play').waitFor()
    await page.evaluate(()=>document.fonts.ready)
    assert.equal(page.url(),url+'#arena')
    await arena.locator('.ar-receipt summary').click()
    const receipt=await arena.locator('.ar-receipt').innerText()
    assert.match(receipt,/288 episodes/)
    assert.match(receipt,/96 \/ 96/)
    assert.equal(receipt.match(/0 \/ 96/g)?.length,2)
    await arena.locator('.ar-receipt summary').click()
    await check('arena')
    await action('study').click()
    for(const [index,skill] of study.rules.entries()){
      await arena.locator('[data-index="'+index+'"]').click()
      assert.ok((await arena.innerText()).toLowerCase().includes(skill.version))
      const records=await arena.locator('.ar-record').allInnerTexts()
      assert.ok(records[0].includes(skill.pair.gain.actual))
      assert.ok(records[1].includes(skill.pair.loss.actual))
      assert.ok((await arena.innerText()).includes(skill.screen.reason))
      await check('arena-skill-'+index)
    }
    assert.ok((await arena.innerText()).includes(study.refusal.reason))
    await arena.locator('.ar-breakdown summary').click()
    assert.equal(await arena.locator('.ar-breakdown tbody tr').count(),5)
    assert.match(await arena.locator('.ar-breakdown').innerText(),/129.*43/)
    await check('attribution')
    await action('play').click()
    for(const [level,size,seed] of [['easy',1,1],['medium',3,2],['hard',7,1]]){
      await arena.locator('[name=level]').selectOption(level)
      await arena.locator('[name=seed]').fill(String(seed))
      let {state}=await post(arena.locator('[data-start]'))
      assert.equal(state.offers.length,size)
      assert.equal(state.seed,seed)
      assert.equal(state.level,level)
      assert.equal(state.result,null)
      assert.equal(await action('race').count(),0)
      for(const {mask} of state.offers){
        assert.ok(await action('submit').isDisabled())
        state=(await post(row(mask))).state
        assert.equal(await row(mask).getAttribute('aria-pressed'),'true')
        assert.equal(await action('probe').count(),state.budget)
      }
      const best=winner(state.probes)
      await row(0).click()
      await row(best).click()
      await check('arena-'+level)
      const {state:{result}}=await post(action('submit'))
      assert.equal(result.optimal,best)
      assert.equal(result.passed,true)
      assert.equal(result.chosen,best)
      assert.equal(await action('submit').count(),0)
      const {race}=await post(action('race'))
      assert.deepEqual(race.filter(a=>a.passed).map(a=>a.agent),['apprentice'])
      assert.equal(await arena.locator('.ar-trio article').count(),3)
      await check('race-'+level)
      if(width===1440&&level==='hard'){
        await page.setViewportSize({width,height:1500})
        await arena.locator('.ar-receipt summary').click()
        await check('race-audit')
        await page.setViewportSize({width,height})
      }
      const next=await post(action('next'))
      assert.equal(next.state.seed,seed+1)
      assert.equal(next.state.probes.length,0)
      assert.equal(next.race,null)
    }
    await page.locator('[data-dream=atlas]').click()
    await page.locator('[data-dream=arena]').click()
    assert.equal(await action('probe').count(),7)
    assert.deepEqual(errors,[])
    await page.close()
    console.log(width+'×'+height+' Arena, replay and three agents passed')
  }
}finally{
  await browser.close()
}
