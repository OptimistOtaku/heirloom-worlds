import {chromium} from 'playwright-core'
import {readFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {join} from 'node:path'
const root=process.env.SHOTS
const base='http://127.0.0.1:'+(process.env.HEIRLOOM_PORT||8731)
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--enable-gpu','--enable-unsafe-swiftshader']})
try{
 for(const width of [1440,390]){
  const page=await browser.newPage({viewport:{width,height:width===390?844:810}})
  const errors=[]
  page.setDefaultTimeout(12000)
  page.on('pageerror',e=>errors.push(e.message))
  await page.route('**/*',r=>r.request().url().startsWith(base+'/')?r.continue():r.abort())
  await page.goto(base+'/handoff.html')
  await page.evaluate(()=>document.fonts.ready)
  const click=name=>page.getByRole('button',{name}).click()
  const wait=value=>page.waitForFunction(s=>document.querySelector('#title').textContent===s,value)
  let seq=0
  async function frames(n){
   await page.mouse.move(2,2)
   if(width===390)return
   const start=Date.now()
   for(let i=0;i<n;i++){
    await page.waitForTimeout(Math.max(0,start+125*i-Date.now()))
    await page.screenshot({path:join(root,'h'+(seq++)+'.jpg'),quality:92})
   }
  }
  await wait('Why go to B first?')
  await frames(16)
  await click('Finish both sooner')
  await wait('Ready to transfer.')
  const ready=page.waitForEvent('download')
  await page.locator('#file').click()
  const download=await ready
  const source=await readFile(await download.path(),'utf8')
  assert.equal(source,await readFile('data/finish_skill.json','utf8'))
  await download.delete()
  await frames(22)
  await click('Load into fresh agent')
  await wait('Start at B.')
  assert.match(await page.locator('#caption').innerText(),/99.5 s/)
  await frames(40)
  await page.check('#priority')
  await wait('Ask dispatch first.')
  await frames(18)
  await page.uncheck('#priority')
  await wait('Start at B.')
  await click('Revoke rule')
  await wait('Ready to transfer.')
  assert.match(await page.locator('#caption').innerText(),/108.0 s/)
  await click('Start over')
  await click('Nearest first')
  await wait('Ready to transfer.')
  await click('Load into fresh agent')
  await wait('Start at A.')
  assert.deepEqual(errors,[])
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  console.log(width,'OK',seq,'frames, package verified:',source!==null)
  await page.close()
 }
}finally{await browser.close()}
