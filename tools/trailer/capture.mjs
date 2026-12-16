// Plays an input log through the client on :5199 in headless Chrome, one sim frame per screenshot.
// usage: node capture.mjs <log> <outdir> <lastFrame> [stage 0-1]
import {spawn} from 'node:child_process'
import {mkdirSync, writeFileSync} from 'node:fs'

const [log, out, last, stage = '0.75'] = process.argv.slice(2)
const LAST = Number(last)
mkdirSync(out, {recursive: true})
const PORT = 9337
const profile = `${out}/../profile`

const chrome = spawn('google-chrome-stable', [
  '--headless=new', '--mute-audio', '--use-angle=gl', '--enable-gpu', '--ignore-gpu-blocklist',
  `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, '--window-size=398,224',
  'about:blank',
], {stdio: 'ignore'})
process.on('exit', () => chrome.kill())

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
let page
for (let i = 0; i < 50 && !page; i++) {
  await sleep(200)
  try {
    page = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === 'page')
  } catch {}
}
const ws = new WebSocket(page.webSocketDebuggerUrl)
await new Promise((r) => ws.addEventListener('open', r))
let id = 0
const pending = new Map()
ws.addEventListener('message', (e) => {
  const m = JSON.parse(e.data)
  if (m.id && pending.has(m.id)) {
    const {res, rej} = pending.get(m.id)
    pending.delete(m.id)
    m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result)
  }
})
const send = (method, params = {}) =>
  new Promise((res, rej) => {
    pending.set(++id, {res, rej})
    ws.send(JSON.stringify({id, method, params}))
  })
const evaluate = async (expression) =>
  (await send('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true})).result.value

await send('Page.enable')
await send('Runtime.enable')
await send('Emulation.setDeviceMetricsOverride', {width: 398, height: 224, deviceScaleFactor: 1, mobile: false})
// The page's clock only moves when __step is called; Math.random picks from STAGES: 0.75 is dusk, 0.25 hall.
await send('Page.addScriptToEvaluateOnNewDocument', {source: `(() => {
  let fake = 0, queue = []
  performance.now = () => fake
  window.requestAnimationFrame = (cb) => (queue.push(cb), queue.length)
  window.cancelAnimationFrame = () => {}
  window.__step = () => { fake += 1000 / 60; const q = queue; queue = []; for (const cb of q) cb(fake); return q.length }
  Math.random = () => ${Number(stage)}
})()`})
await send('Page.navigate', {url: 'http://localhost:5199/'})

const until = async (expr, what) => {
  for (let i = 0; i < 300; i++) {
    if (await evaluate(expr)) return
    await sleep(100)
  }
  throw new Error(`timed out waiting for ${what}`)
}
await until(`!!document.querySelector('.start')`, 'the title')
for (const type of ['keyDown', 'keyUp']) {
  await send('Input.dispatchKeyEvent', {type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13})
}
await until(`!!document.querySelector('input[type=file]')`, 'the menu')
const {root} = await send('DOM.getDocument')
const {nodeId} = await send('DOM.querySelector', {nodeId: root.nodeId, selector: 'input[type=file]'})
await send('DOM.setFileInputFiles', {nodeId, files: [log]})
await until(`!!window.universus`, 'the match')
// At one screen pixel per game row the scanlines would darken the whole picture.
await evaluate(`document.head.insertAdjacentHTML('beforeend', '<style>.hint,.stage::after{display:none!important}</style>')`)
// Let the stage and sheets settle on screen before frame 0.
for (let i = 0; i < 3; i++) await sleep(300)

const frameOf = () => evaluate('window.universus().frame')
console.log('frame before', await frameOf())
for (let f = 0; f <= LAST; f++) {
  if (f > 0) await evaluate('window.__step()')
  const {data} = await send('Page.captureScreenshot', {format: 'png'})
  writeFileSync(`${out}/${String(f).padStart(5, '0')}.png`, Buffer.from(data, 'base64'))
  if (f % 300 === 0) console.log('frame', f, 'sim', await frameOf())
}
console.log('done, sim at', await frameOf())
process.exit(0)
