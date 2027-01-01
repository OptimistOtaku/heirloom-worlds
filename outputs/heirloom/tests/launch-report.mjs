import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe'})
try{
 for(const width of [1280,390]){
  const page=await browser.newPage({viewport:{width,height:920}})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.route('https://**/*',r=>r.abort())
  await page.goto(pathToFileURL(resolve('../Heirloom-Launch-Evidence.html')).href)
  const txt=k=>page.locator('#'+k).innerText()
  const click=(k,v)=>page.locator('#'+k+' [data-v="'+v+'"]').click()
  assert.equal(await txt('accuracy'),'93.26%')
  assert.equal(await txt('coverage'),'70.29%')
  assert.equal(await txt('overall'),'80.54%')
  if(process.env.SHOTS)await page.screenshot({path:join(process.env.SHOTS,'report-'+width+'.png')})
  for(const [s,n] of [['later',1492],['earlier_or_same',1560],['all',3052]]){
   await click('slice',s)
   if(s==='later')assert.equal(await txt('accuracy'),'93.57%')
   for(const r of ['0.09','0.20','0.30','0.40','full']){
    await click('risk',r)
    if(r==='full')assert.equal(await txt('accuracy'),await txt('overall'))
   }
   await click('risk','0.30')
   for(const m of ['guarded','raw']){
    await click('mode',m)
    const rows=await page.locator('tbody tr').all()
    assert.equal(rows.length,m==='guarded'?3:2)
    for(const row of rows){
      const cells=await row.locator('td').allTextContents()
      assert.equal(cells.slice(2).reduce((a,b)=>a+Number(b.replaceAll(',','')),0),n)
    }
   }
  }
  assert.deepEqual(errors,[])
  assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth))
  console.log('verified',width)
  await page.close()
 }
}finally{await browser.close()}
