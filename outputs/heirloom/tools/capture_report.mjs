import {chromium} from 'playwright-core'
import {pathToFileURL} from 'node:url'
import path from 'node:path'
import {strict as assert} from 'node:assert'
const browser=await chromium.launch({executablePath:process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
try{
  const page=await browser.newPage({viewport:{width:1340,height:1200}})
  await page.route('https://**/*',r=>r.abort())
  await page.goto(pathToFileURL(path.resolve('../Handover-evidence.html')).href)
  assert.equal(await page.locator('#trace tbody tr').count(),15)
  assert.equal(await page.locator('#eval tbody tr').count(),5)
  assert.match(await page.locator('.result').innerText(),/46\.4%/)
  for(const id of ['trace','eval']){
    await page.getByRole('link',{name:id==='trace'?'Trace':'Evaluations',exact:true}).click()
    await page.locator('#'+id).screenshot({path:path.join(process.env.SHOTS,id+'.png')})
  }
  for(const width of [390,768,1280]){
    await page.setViewportSize({width,height:850})
    assert(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth))
  }
  console.log('Passed report navigation, evidence counts, 3 viewport widths')
}finally{await browser.close()}
