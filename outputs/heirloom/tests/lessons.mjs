import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {existsSync} from 'node:fs'
import {execFileSync} from 'node:child_process'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x && existsSync(x))
const url='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||'8731')+'/'
const endpoint=url+'api/lessons'
const browser=await chromium.launch({executablePath,headless:true})
try{
  for(const [width,height] of [[1440,900],[390,844],[1280,720]]){
    const page=await browser.newPage({viewport:{width,height},acceptDownloads:true})
    page.setDefaultTimeout(30000)
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())})
    page.on('request',r=>{
      if(!r.url().startsWith(url)||r.method()==='POST'&&r.url()!==endpoint)errors.push(r.url())
    })
    const control=id=>page.locator('[data-lesson="'+id+'"]')
    const choice=id=>page.locator('[data-choice="'+id+'"]')
    const title=page.locator('[data-lesson-heading]')
    async function fresh(trial){
      const [file]=await Promise.all([page.waitForEvent('download'),control('packet').click()])
      assert.equal(file.suggestedFilename(),'heirloom-lesson.json')
      try{
        const proof=JSON.parse(execFileSync(process.env.PYTHON||'python',
          ['-I','-S','-B','tools/replay_lesson.py',await file.path()],{encoding:'utf8'}))
        assert.equal(proof.version,trial.packet.version)
        assert.deepEqual(proof.by_route,trial.by_route)
        assert.equal(proof.switches_sha256,trial.switches_sha256)
        assert.equal(proof.revoked_sha256,trial.baseline_sha256)
        assert.deepEqual(proof.totals,{...trial.totals,restored:430179,revoked:trial.totals.base})
      }finally{await file.delete()}
    }
    async function post(button,phase){
      const [response]=await Promise.all([
        page.waitForResponse(r=>r.url()===endpoint&&r.request().method()==='POST'),
        button.click()
      ])
      assert.equal(response.status(),200)
      const {active}=await response.json()
      await page.locator('#lesson-work button:enabled').first().waitFor()
      assert.equal(active?.phase,phase)
      assert.doesNotMatch(await page.locator('.lesson-spread').innerText(),/undefined|NaN/)
      return active
    }
    async function shot(name){
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
        document.getElementById('dream').scrollWidth<=document.getElementById('dream').clientWidth+1),name)
      if(process.env.SHOTS){
        await page.evaluate(()=>{document.getElementById('dream').scrollTop=0;window.scrollTo(0,0)})
        await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+'.png',fullPage:true})
      }
    }
    const [initial]=await Promise.all([page.waitForResponse(r=>r.url()===endpoint),page.goto(url+'#lessons')])
    const {cards,report,receipt}=await initial.json()
    await choice('archive').waitFor()
    await page.evaluate(()=>document.fonts.ready)
    assert.equal(page.url(),url+'#lessons')
    assert.ok(cards.every(c=>!('actual' in c)))
    assert.ok(await page.locator('.lesson-pick').first().isDisabled())
    await control('next').click()
    await control('previous').click()
    assert.ok((await title.innerText()).includes(cards[0].current))
    await shot('lesson')
    await page.locator('.lesson-archive summary').click()
    const archive=await page.locator('.lesson-archive').innerText()
    assert.ok(archive.includes(receipt.comparisons.toLocaleString('en-US')))
    assert.ok(archive.includes(report.totals.inherited.toLocaleString('en-US')))
    assert.ok(archive.includes('-86')&&archive.includes('+33'))
    await page.locator('.lesson-archive summary').click()
    await post(control('bank'),undefined)
    await post(control('previous'),undefined)
    assert.equal(await page.locator('#lesson-page').inputValue(),'1066')
    await post(control('next'),undefined)
    assert.equal(await page.locator('#lesson-page').inputValue(),'1')
    await post(control('gallery'),undefined)
    const {lesson,source}=await post(choice('archive'),'validated')
    assert.equal(source,'archive')
    assert.ok(lesson.passed)
    assert.ok((await page.locator('.lesson-spread').innerText()).includes(lesson.scope))
    await shot('validation')
    const guarded=await post(control('protect'),'protected')
    assert.equal(guarded.protection.outcome,'refuse')
    assert.equal(guarded.protection.totals.changed,0)
    await shot('protected')
    await post(control('revise'),undefined)
    await post(choice('archive'),'validated')
    const {trial}=await post(control('inherit'),'inherited')
    assert.equal(trial.totals.decisions,430179)
    assert.equal(trial.totals.inherited-trial.totals.base,trial.totals.gains-trial.totals.losses)
    await shot('inherited')
    const selected=page.locator('#lesson-selected')
    for(const [i,item] of trial.examples.entries()){
      await control('example').nth(i).click()
      assert.equal(await selected.innerText(),item.alternative)
      const target=new URL(await page.locator('#lesson-rehearsal').getAttribute('href'),url)
      assert.equal(target.searchParams.get('version'),trial.packet.version)
      assert.equal(Number(target.searchParams.get('decision')),item.row+1)
      if(width===1440 && i===0){
        const [twin]=await Promise.all([page.waitForEvent('popup'),page.locator('#lesson-rehearsal').click()])
        try{
          await twin.locator('#original').filter({hasText:item.base}).waitFor()
          assert.equal(await twin.locator('#successor').innerText(),item.base)
          assert.equal(await twin.locator('#recorded').innerText(),item.actual)
          assert.ok(await twin.locator('#revoke').isDisabled())
        }finally{await twin.close()}
      }
    }
    await fresh(trial)
    const {trial:after}=await post(control('revoke'),'revoked')
    assert.ok(after.restored)
    assert.equal(after.totals.restored,430179)
    assert.equal(after.totals.revoked,trial.totals.base)
    assert.equal(await selected.innerText(),after.examples[0].base)
    await shot('revoked')
    await post(control('clear'),undefined)
    const second=await post(choice('archive'),'validated')
    assert.equal(second.lesson.version,'a4901405fbdb016c')
    const gain=await post(control('inherit'),'inherited')
    assert.equal(gain.trial.totals.inherited-gain.trial.totals.base,33)
    if(width===1440)await fresh(gain.trial)
    await shot('lesson-gain')
    await post(control('revoke'),'revoked')
    await post(control('revise'),undefined)
    await post(choice('defer'),'deferred')
    await post(control('clear'),undefined)
    await control('next').click()
    await post(choice('archive'),'blocked')
    assert.equal(await control('inherit').count(),0)
    await shot('lesson-blocked')
    await post(control('discard'),'discarded')
    await post(control('clear'),undefined)
    const consent=page.locator('#lesson-consent')
    await consent.check()
    assert.ok(await page.locator('.lesson-pick').first().isEnabled())
    await consent.uncheck()
    assert.ok(await page.locator('.lesson-pick').first().isDisabled())
    await page.locator('[data-dream="atlas"]').click()
    await page.locator('[data-dream="lessons"]').click()
    await choice('archive').waitFor()
    assert.deepEqual(errors,[])
    await page.close()
    console.log(width+'×'+height+' lesson transfer and revocation passed')
  }
}finally{
  await browser.close()
}
