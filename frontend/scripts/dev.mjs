// Vite's Nuxt SSR worker needs local IPC. Use the Bun server in containers
// without Unix sockets so that development still serves the same storefront.
import { createServer } from 'node:net'
import { mkdtempSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import os from 'node:os'

const lan = process.argv.includes('--lan')
const host = lan ? '0.0.0.0' : '127.0.0.1'
const port = process.env.PORT || '3000'
const env = { ...process.env, HOST: host, PORT: port }
function supportsIpc() {
  if (process.platform === 'win32') return true
  const dir = mkdtempSync(join(os.tmpdir(), 'nova-ipc-'))
  return new Promise((resolve) => {
    const check = createServer()
    const finish = (ok) => {
      rmSync(dir, { force: true, recursive: true })
      resolve(ok)
    }
    check.once('error', () => finish(false))
    check.listen(join(dir, 'check.sock'), () => check.close(() => finish(true)))
  })
}
async function run(args) {
  const child = Bun.spawn([process.execPath, ...args], {
    env,
    stdout: 'inherit',
    stderr: 'inherit',
    stdin: 'inherit',
  })
  const stop = () => child.kill()
  process.once('SIGINT', stop)
  process.once('SIGTERM', stop)
  const code = await child.exited
  process.off('SIGINT', stop)
  process.off('SIGTERM', stop)
  if (code) process.exit(code)
}
if (await supportsIpc()) {
  await run(['--bun', 'nuxt', 'dev', '--no-fork', '--host', host, '--port', port])
} else {
  console.warn('Local IPC unavailable. Starting a Bun snapshot. Restart after editing files.')
  env.NUXT_PUBLIC_DEMO_CATALOG ??= 'true'
  await run(['run', 'build'])
  await run(['run', 'start'])
}
