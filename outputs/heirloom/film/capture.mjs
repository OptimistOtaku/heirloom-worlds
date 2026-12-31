import {chromium} from 'playwright-core'
import {existsSync} from 'node:fs'
import {join, isAbsolute} from 'node:path'
import assert from 'node:assert/strict'

const folder = process.env.SHOTS
assert.ok(folder && isAbsolute(folder) && existsSync(folder), 'Set SHOTS to a private evidence directory')
const origin = 'http://127.0.0.1:' + (process.env.HEIRLOOM_PORT || '8731')
const executablePath = [
  process.env.CHROME_PATH, 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', '/usr/bin/chromium'
].find(file => file && existsSync(file))
const browser = await chromium.launch({executablePath, args:['--enable-unsafe-swiftshader','--disable-background-networking']})
try {
  const page = await browser.newPage({viewport:{width:1280,height:720}, reducedMotion:'reduce', serviceWorkers:'block'})
  const errors = []
  page.on('pageerror',error => errors.push(error.message))
  await page.route('**/*',route => {
    const url = new URL(route.request().url())
    if (url.origin === origin || ['blob:', 'data:'].includes(url.protocol)) return route.continue()
    errors.push('Blocked external origin ' + url.origin)
    return route.abort()
  })
  async function shot(name) {
    await page.mouse.move(0,0)
    await page.evaluate(async () => {
      await document.fonts.ready
      await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
    })
    assert.deepEqual(errors, [])
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
    await page.screenshot({path:join(folder,name+'.png')})
    console.log(name)
  }
  async function pair(name, right) {
    await page.waitForFunction(code => document.querySelector('#notice').hidden &&
      document.querySelector('#left').textContent.includes('AH') &&
      document.querySelector('#right').textContent.includes(code), right)
    assert.equal(await page.locator('#route').inputValue(),'1415')
    assert.equal(await page.locator('#stage canvas').count(),2)
    await shot(name)
  }
  await page.goto(origin+'/live.html?route=1415&pair=1')
  await pair('pair','KM')
  await page.click('#revoke')
  await pair('revoked','AH')
  await page.click('#inherit')
  await pair('restored','KM')
  const step = page.waitForResponse(response => new URL(response.url()).pathname === '/api/dispatch' &&
    response.request().method() === 'POST' && response.request().postDataJSON().action === 'step')
  await page.click('#step')
  const result = await (await step).json()
  assert.deepEqual(result.lanes.map(lane => lane.visited), [['UD','AH'],['UD','KM']])
  await page.waitForFunction(() => document.querySelector('progress').value === 1)
  await shot('step')
  await page.goto(origin+'/expert.html')
  await page.waitForFunction(() => document.querySelector('#screen').dataset.stage === 'teach' &&
    !document.querySelector('#panel').inert && document.querySelector('#loading').hidden)
  await shot('teach')
  await page.goto(origin+'/expert.html?study=proxy')
  await page.click('[data-cost="1415"]')
  await page.waitForFunction(() => document.querySelector('#origin').textContent.includes('1415'))
  await shot('veto')
} finally {
  await browser.close()
}
