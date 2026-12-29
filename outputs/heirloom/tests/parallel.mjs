import {chromium} from 'playwright-core'
import {existsSync} from 'node:fs'
import assert from 'node:assert/strict'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x && existsSync(x))
const origin='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||'8731')
const browser=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader']})
try{
  for(const [width,height,flat] of [[1440,900,false],[1280,720,false],[390,844,false],[1280,720,true]]){
    const page=await browser.newPage({viewport:{width,height}})
    page.setDefaultTimeout(30000)
    const errors=[], api=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    page.on('response',r=>{
      if(new URL(r.url()).origin===origin && new URL(r.url()).pathname.startsWith('/api/'))
        api.push({url:r.url(),method:r.request().method(),status:r.status()})
    })
    await page.route('**/*',route=>{
      const requestUrl=route.request().url()
      if(new URL(requestUrl).origin===origin || /^(data|blob):/.test(requestUrl))return route.continue()
      errors.push('External request: '+requestUrl)
      return route.abort()
    })
    if(flat)await page.addInitScript(()=>{
      const impl=HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext=function(type,...args){
        return type==='webgl2'?null:impl.call(this,type,...args)
      }
    })
    const click=id=>page.locator('#'+id).click()
    const codes=async()=>Promise.all(['original','successor','recorded'].map(id=>page.locator('#'+id).innerText()))
    const waitCodes=predicate=>page.waitForFunction(predicate,undefined,{timeout:30000})
    const shot=async name=>{
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'horizontal overflow')
      for(const id of ['original','successor','recorded']){
        const clipped=await page.locator('#'+id).evaluate(el=>el.scrollWidth>el.clientWidth+1)
        assert.ok(!clipped,id+' is clipped')
      }
      if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+(flat?'-2d':'')+'.png'})
    }
    await page.goto(origin+'/world.html')
    await click('archivePair')
    await page.waitForURL('**/parallel.html*')
    await page.locator('#loading').waitFor({state:'hidden'})
    await page.locator('#twins').waitFor({state:'visible'})
    await page.evaluate(()=>document.fonts.ready)
    let [original,successor,recorded]=await codes()
    for(const code of [original,successor,recorded])assert.match(code,/^[A-Z]{2}$/)
    assert.equal(original,successor)
    assert.notEqual(original,recorded)
    assert.equal(await page.locator('#counter').isDisabled(),true)
    assert.equal(await page.locator('#revoke').isDisabled(),true)
    assert.equal((await page.locator('#caption').innerText()).includes('fallback'),flat)
    const first=page.url()
    await shot('parallel-initial')

    let previous=api.length
    await click('inherit')
    await waitCodes(()=>{
      const text=id=>document.getElementById(id).textContent.trim()
      return text('successor')===text('recorded') && text('successor')!==text('original')
    })
    assert.ok(api.slice(previous).some(r=>r.method==='POST' && r.status>=200 && r.status<300),'inherit must use a successful local API request')
    assert.equal(await page.locator('#skill').isDisabled(),true)
    const freeze=async()=>{
      await page.locator('#scrub').press('End')
      await page.waitForFunction(()=>document.querySelector('#scrub').value==='1000')
      await page.locator('#scrub').evaluate(el=>el.blur())
      await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
    }
    await freeze()
    await shot('parallel-inherited')
    await click('counter')
    await waitCodes(()=>{
      const text=id=>document.getElementById(id).textContent.trim()
      return /^[A-Z]{2}$/.test(text('original')) && text('original')===text('recorded') && text('successor')!==text('recorded')
    })
    ;[original,successor,recorded]=await codes()
    assert.equal(original,recorded)
    assert.notEqual(successor,recorded)
    assert.notEqual(page.url(),first)
    assert.match(await page.locator('#status').innerText(),/All 52 cues/)
    await freeze()
    await shot('parallel-counter')
    await click('evidence')
    assert.match(await page.locator('#pairText').innerText(),/No recorded cue/)
    await page.locator('#cueDetails summary').click()
    assert.equal(await page.locator('#cueRows tr').count(),52)
    assert.equal(await page.locator('#cueRows .diff').count(),0)
    await page.locator('#cueRows tr').nth(40).evaluate(el=>el.scrollIntoView({block:'center'}))
    assert.equal(await page.locator('#close').evaluate(button=>{
      const box=button.getBoundingClientRect()
      return button.contains(document.elementFromPoint(box.x+box.width/2,box.y+box.height/2))
    }),true)
    assert.equal(await page.locator('#firstStop').evaluate(cell=>{
      const box=cell.getBoundingClientRect()
      return cell.contains(document.elementFromPoint(box.x+box.width/2,box.y+box.height/2))
    }),true)
    await shot('parallel-cues')
    await click('close')
    previous=api.length
    await click('revoke')
    await waitCodes(()=>{
      const text=id=>document.getElementById(id).textContent.trim()
      return text('original')===text('recorded') && text('successor')===text('recorded') && /430,179/.test(text('status'))
    })
    assert.ok(api.slice(previous).some(r=>r.method==='POST' && r.status>=200 && r.status<300),'revoke must use a successful local API request')

    const scrub=page.locator('#scrub')
    assert.equal(await scrub.getAttribute('min'),'0')
    assert.equal(await scrub.getAttribute('max'),'1000')
    await scrub.focus()
    await scrub.press('End')
    assert.equal(await scrub.inputValue(),'1000')
    await scrub.press('Home')
    assert.equal(await scrub.inputValue(),'0')
    await scrub.press('ArrowRight')
    assert.ok(Number(await scrub.inputValue())>0,'keyboard should advance the timeline')
    await scrub.press('Home')
    await click('play')
    await page.waitForFunction(()=>Number(document.querySelector('#scrub').value)>0)
    await click('play')
    await click('night')
    await click('reset')
    await click('evidence')
    await page.locator('#details').waitFor({state:'visible'})
    await shot('parallel-evidence')
    await click('close')
    await page.locator('#details').waitFor({state:'hidden'})
    await shot('parallel-final')
    if(width===1440){
      for(const skill of [1,2,3]){
        await page.locator('#skill').selectOption(String(skill))
        await page.locator('#loading').waitFor({state:'hidden'})
        const baseUrl=page.url()
        assert.equal(new URL(baseUrl).searchParams.get('skill'),String(skill))
        await click('inherit')
        await page.locator('#counter').waitFor()
        await page.waitForFunction(()=>!document.querySelector('#counter').disabled)
        await freeze()
        await shot('skill-'+skill)
        await click('counter')
        await page.locator('#loading').waitFor({state:'hidden'})
        assert.match(await page.locator('#status').innerText(),skill===2?/51 of 52/:/All 52/)
        await click('evidence')
        assert.equal(await page.locator('#cueRows .diff').count(),skill===2?1:0)
        await click('close')
        await click('counter')
        await page.locator('#loading').waitFor({state:'hidden'})
        assert.equal(page.url(),baseUrl)
        await click('revoke')
        await page.locator('#loading').waitFor({state:'hidden'})
      }
      await click('next')
      await page.locator('#loading').waitFor({state:'hidden'})
      const next=page.url()
      await page.reload()
      await page.locator('#loading').waitFor({state:'hidden'})
      assert.equal(page.url(),next)
      assert.equal(await page.locator('#revoke').isDisabled(),true)
      await click('prev')
      await page.locator('#loading').waitFor({state:'hidden'})
      assert.notEqual(page.url(),next)
    }
    assert.deepEqual(errors,[])
    console.log(width,height,flat?'2D fallback':'WebGL2','passed')
    await page.close()
  }
}finally{await browser.close()}
