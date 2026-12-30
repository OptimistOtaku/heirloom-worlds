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
    const {study,trials,learning}=await response.json()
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
    await action('trials').click()
    assert.equal(page.url(),url+'#trials')
    assert.equal(await action('trials').getAttribute('aria-pressed'),'true')
    assert.equal(await action('study').getAttribute('aria-pressed'),'false')
    assert.equal(trials.rounds,12)
    assert.deepEqual(new Set(trials.agents.map(a=>a.mode)),new Set(['live','decisions']))
    const runs=arena.locator('.ar-agent')
    assert.equal(await runs.count(),trials.agents.length)
    const controls=arena.locator('.ar-stats tbody tr')
    assert.equal(await controls.count(),trials.controls.length)
    for(const [i,c] of trials.controls.entries()){
      assert.deepEqual(await controls.nth(i).locator('th,td').allTextContents(),[c.name,String(c.before),String(c.after)])
    }
    const audit=await arena.locator('.ar-gate').innerText()
    assert.ok(audit.includes(trials.sdk)&&audit.includes(trials.comparisons.toLocaleString('en-US')))
    const experiment=arena.locator('.ar-learning')
    for(const count of [learning.grades,learning.contrasts,learning.cases]){
      assert.ok((await experiment.innerText()).includes(count.toLocaleString('en-US')))
    }
    const table=experiment.locator('tbody tr')
    assert.equal(await table.count(),learning.test?2:0)
    if(learning.test){
      for(const [i,key] of ['llama','qwen'].entries()){
        const values=['before','after'].map(stage=>learning.test.totals[key+'_'+stage])
        assert.deepEqual(await table.nth(i).locator('td strong').allTextContents(),values.map(v=>v.passed+'/'+v.exams))
        assert.deepEqual(await table.nth(i).locator('td small').allTextContents(),values.map(v=>v.correct+'/'+v.rounds))
      }
      if(learning.guest)assert.ok((await experiment.locator('.ar-errors').innerText()).includes(learning.guest.correct+'/12'))
    }else assert.match(await experiment.innerText(),/evaluation pending/)
    for(const summary of await experiment.locator('summary').all())await summary.click()
    if(learning.test){
      const coverage=learning.test.coverage
      const text=await experiment.innerText()
      assert.ok(text.includes(coverage.newTables+' distinct tables'))
      for(const id of ['llama_after','qwen_after','linear']){
        const row=coverage.results[id]
        assert.ok(text.includes(row.correct+'/'+coverage.newRounds+' correct · '+row.refused+' correct refusals'))
      }
    }
    await check('learning')
    if(process.env.SHOTS)await experiment.screenshot({path:process.env.SHOTS+'/learning-detail-'+width+'.png'})
    for(const summary of await experiment.locator('summary').all())await summary.click()
    await check('arena-trials')
    if(width===1440){
      await page.setViewportSize({width,height:1510})
      await check('trials-full')
      await page.setViewportSize({width,height})
    }
    for(const [i,agent] of trials.agents.entries()){
      const run=runs.nth(i)
      const summary=run.locator('summary')
      const title=await summary.innerText()
      assert.ok(title.includes(agent.name)&&title.includes(agent.mode==='live'?'Live agent':'Decision only'))
      assert.ok(title.includes(agent.correct+' / '+trials.rounds))
      await summary.click()
      const decisions=run.locator('li')
      assert.equal(await decisions.count(),trials.rounds)
      assert.equal(await run.locator('li .ar-win').count(),agent.correct)
      const reasons=await decisions.locator('small').allTextContents()
      assert.deepEqual(reasons,agent.decisions.map(d=>d.reason))
      if(i===0)await check('arena-decisions')
      await summary.click()
    }
    await action('play').click()
    assert.equal(page.url(),url+'#arena')
    assert.equal(await action('play').getAttribute('aria-pressed'),'true')
    assert.equal(await runs.count(),0)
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
      const {race,practice}=await post(action('race'))
      assert.equal(await arena.locator('[data-run]').count(),5)
      for(const [key,run] of Object.entries(practice)){
        const line=arena.locator('[data-run="'+key+'"]')
        assert.ok((await line.innerText()).includes(run.inspected+' of '+size+' inspected'))
      }
      await arena.locator('[data-run="llama_after"] summary').click()
      assert.ok((await arena.locator('[data-run="llama_after"]').innerText()).includes('Inspect 1'))
      if(level==='hard'&&process.env.SHOTS)await arena.locator('.ar-practice').screenshot({path:process.env.SHOTS+'/practice-'+width+'.png'})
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
      assert.equal(next.practice,null)
      assert.equal(await arena.locator('[data-run]').count(),0)
    }
    await page.locator('[data-dream=atlas]').click()
    await page.locator('[data-dream=arena]').click()
    assert.equal(await action('probe').count(),7)
    await page.goto(url+'#trials')
    await arena.locator('.ar-agent').first().waitFor()
    await page.reload()
    await arena.locator('.ar-agent').first().waitFor()
    assert.equal(await action('trials').getAttribute('aria-pressed'),'true')
    assert.deepEqual(errors,[])
    await page.close()
    console.log(width+'×'+height+' Arena, replay and three agents passed')
  }
}finally{
  await browser.close()
}
