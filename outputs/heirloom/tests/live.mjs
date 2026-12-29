import {chromium} from 'playwright-core'
import {existsSync} from 'node:fs'
import assert from 'node:assert/strict'
import {compileCity} from '../web/replay.js'
import {frame,liveLeg,placePins} from '../web/live-geometry.js'

const executablePath=[process.env.CHROME_PATH,'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(x=>x && existsSync(x))
const origin='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||'8731')
const browser=await chromium.launch({executablePath,headless:true,args:['--enable-unsafe-swiftshader']})
try{
  for(const [width,height,flat] of [[537,615,false],[1280,720,false],[390,844,false],[1440,900,false],[1280,720,true]]){
    const page=await browser.newPage({viewport:{width,height},reducedMotion:flat?'reduce':'no-preference'})
    const errors=[]
    const replyFor=action=>page.waitForResponse(r=>{
      if(new URL(r.url()).pathname!=='/api/dispatch')return false
      return action?r.request().method()==='POST'&&r.request().postDataJSON().action===action:r.request().method()==='GET'
    }).then(r=>r.json())
    page.setDefaultTimeout(18000)
    page.on('pageerror',e=>errors.push(e.message))
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    page.on('response',async res=>{
      const url=new URL(res.url())
      if(url.pathname.startsWith('/api/')&&!['/api/dispatch','/api/world','/api/dispatch/study'].includes(url.pathname))
        errors.push('Unexpected API '+url.pathname)
      if(url.pathname==='/api/dispatch'){
        assert.equal(res.status(),200)
      }
    })
    await page.route('**/*',route=>{
      const url=route.request().url()
      if(new URL(url).origin===origin||/^(data|blob):/.test(url))return route.continue()
      errors.push('External request '+url)
      return route.abort()
    })
    if(flat)await page.addInitScript(()=>{
      const impl=HTMLCanvasElement.prototype.getContext
      HTMLCanvasElement.prototype.getContext=function(type,...args){
        return type==='webgl2'?null:impl.call(this,type,...args)
      }
    })
    const click=id=>page.locator('#'+id).click()
    const wait=fn=>page.waitForFunction(fn)
    const shot=async name=>{
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'horizontal overflow')
      if(name!=='lab')assert.ok(await page.evaluate(()=>['run','foot','liveMap'].every(id=>{
        const rect=document.getElementById(id).getBoundingClientRect()
        return rect.top>=0 && rect.bottom<=innerHeight+1
      })),name+' has controls outside the viewport at '+width)
      if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+'/'+name+'-'+width+(flat?'-2d':'')+'.png'})
    }
    await page.goto(origin+'/')
    if(width===390)await shot('lab')
    const opened=replyFor()
    await page.locator('.live-link').click()
    const shift=await opened
    await wait(()=>document.querySelector('#notice')?.hidden)
    await page.evaluate(()=>document.fonts.ready)
    assert.equal(await page.locator('#route option').count(),16)
    assert.equal(await page.locator('#stage canvas').count(),flat?1:2)
    assert.match(await page.locator('#left').innerText(),/AH/)
    assert.ok(await page.evaluate(()=>document.querySelector('#foot').getBoundingClientRect().bottom<=innerHeight+1))
    await shot('start')
    // Hit an actual marker on the canvas, not the equivalent keyboard control.
    const city=compileCity({number:shift.route-1,rows:shift.rows})
    const l=shift.lanes[0]
    const leg=liveLeg(new Map(city.stops.map(s=>[s.code,s])),{...l,alternatives:l.choices.slice(1).map(c=>c.code)})
    const rect=await page.locator('#liveMap').boundingBox()
    const view=frame([leg],rect.width,rect.height,{yaw:flat?0:.66,pitch:flat?Math.PI/2:.92,factor:1,dx:0,dz:0})
    const pin=placePins(leg,view).find(p=>p.code===l.target)
    await page.mouse.click(rect.x+pin.x,rect.y+pin.y)
    await page.waitForSelector('#skip')
    await shot('why')
    await click('skip')
    await wait(()=>document.querySelector('#hold').dataset.held==='true')
    assert.doesNotMatch(await page.locator('#left').innerText(),/AH/)
    await shot('hold')
    await click('hold')
    await wait(()=>document.querySelector('#hold').dataset.held==='false')
    await click('pair')
    await wait(()=>document.querySelector('#right').textContent.includes('KM'))
    await shot('pair')
    await click('revoke')
    await wait(()=>document.querySelector('#right').textContent.includes('AH'))
    await click('inherit')
    await wait(()=>document.querySelector('#right').textContent.includes('KM'))
    const stepped=replyFor('step')
    await click('step')
    await wait(()=>document.querySelector('progress').value===1)
    const [a,b]=(await stepped).lanes
    assert.deepEqual(a.visited,['UD','AH'])
    assert.deepEqual(b.visited,['UD','KM'])
    await click('night')
    await shot('split')
    await click('night')
    await click('pair')
    await wait(()=>document.querySelector('#right').hidden)
    await page.selectOption('#route','1383')
    await wait(()=>document.querySelector('progress').max===18)
    await click('coach')
    await shot('coach')
    await click('missing')
    await page.fill('#note','<b>Which fact?</b>')
    await click('save')
    await click('book')
    assert.equal(await page.locator('#notes b').count(),0)
    assert.match(await page.locator('#notes').innerText(),/Which fact/)
    await click('close')
    await click('coach')
    await page.locator('[data-cue=travel]').click()
    await page.waitForSelector('#learn')
    await page.waitForSelector('#bounds .matrix')
    assert.equal(await page.locator('#bounds .more').count(),4)
    await page.locator('#bounds [data-route="1835"]').click()
    assert.match(await page.locator('#bounds .case').innerText(),/more travel/)
    assert.ok(await page.evaluate(()=>document.querySelector('#learn').getBoundingClientRect().bottom <
      document.querySelector('#sheet').getBoundingClientRect().bottom))
    await shot('forecast')
    const taught=replyFor('teach')
    await click('learn')
    await wait(()=>document.body.classList.contains('paired'))
    const [control,successor]=(await taught).lanes
    assert.notEqual(control.target,successor.target)
    await click('run')
    await wait(()=>document.querySelector('progress').value>=2)
    await click('run')
    assert.equal(await page.locator('#run').getAttribute('aria-pressed'),'false')
    await shot('coached')
    const finished=replyFor('finish')
    await click('finish')
    await page.waitForSelector('.diagrams')
    assert.equal(await page.locator('.diagrams figure').count(),2)
    for(const lane of (await finished).lanes){
      assert.equal(new Set(lane.visited).size,19)
      assert.equal(lane.target,null)
    }
    await shot('complete')
    await click('close')
    await click('run')
    await wait(()=>document.querySelector('progress').value===0)
    assert.equal(await page.locator('#notes').count(),0)
    await click('zoomIn')
    await click('reset')
    if(flat||width===390){
      await click('pair')
      await wait(()=>document.querySelector('#right').hidden)
      await page.selectOption('#route','1894')
      await wait(()=>document.querySelector('progress').max===53)
      await click('book')
      await click('askMode')
      await click('run')
      await wait(()=>document.querySelector('#phase').textContent.includes('Close call'))
      assert.equal(await page.locator('#run').getAttribute('aria-pressed'),'false')
      await shot('question')
      await page.locator('[data-tip="1"]').click()
      const redirect=replyFor('send')
      await click('send')
      const directed=(await redirect).lanes[0]
      assert.equal(directed.history.at(-1).effect,'operator')
      await wait(()=>document.querySelector('progress').value===2)
    }
    assert.deepEqual(errors,[])
    await page.close()
    console.log(width,height,flat?'2D':'WebGL2','interactive pin, hold, autonomous fork, revoke, interview and finish passed')
  }
}finally{await browser.close()}
