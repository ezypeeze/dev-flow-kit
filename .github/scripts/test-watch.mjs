// The children skill's watch script (G167), run by CI with a fake `claude` that gives the next states on every call.
import { execFileSync } from 'node:child_process'
import { chmodSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
const watch = new URL('../../plugins/dev-flow/skills/children/scripts/watch.sh', import.meta.url).pathname
const cases = [
  ['a stop is news', ['a=working', 'b=working'], [{ a: 'working', b: 'working' }, { a: 'blocked', b: 'working' }], 'a=blocked b=working'],
  ['an answered session going on is not', ['a=blocked'], [{ a: 'blocked' }, { a: 'working' }, { a: 'working' }, { a: 'done' }], 'a=done'],
  ['a second question is news again', ['a=blocked'], [{ a: 'working' }, { a: 'blocked' }], 'a=blocked'],
  ['working but idle twice is news', ['a=working'], [{ a: 'working/idle' }, { a: 'working/busy' }, { a: 'working/idle' }, { a: 'working/idle' }, { a: 'done' }], 'a=idle'],
  ['idle already seen is not', ['a=idle'], [{ a: 'working/idle' }, { a: 'working/idle' }, { a: 'blocked' }], 'a=blocked'],
  ['a removed session is gone', ['a=working'], [{}], 'a=gone'],
  ['a failed call is tried again', ['a=working'], [null, { a: 'failed' }], 'a=failed'],
]
for (const [name, args, rounds, want] of cases) {
  const dir = mkdtempSync(join(tmpdir(), 'watch-'))
  rounds.forEach((r, i) => writeFileSync(join(dir, `${i}`), r ? JSON.stringify([{ name: 'interactive' }, ...Object.entries(r).map(([id, s]) => ({ id, state: s.split('/')[0], status: s.split('/')[1] }))]) : 'no answer'))
  writeFileSync(join(dir, 'claude'), `#!/bin/sh\nn=$(cat "${dir}/n" 2>/dev/null || echo 0); echo $((n + 1)) > "${dir}/n"; cat "${dir}/$n"\n`)
  chmodSync(join(dir, 'claude'), 0o755)
  const got = execFileSync('bash', [watch, ...args], { env: { ...process.env, PATH: `${dir}:${process.env.PATH}`, WATCH_EVERY: '0' }, timeout: 20000 }).toString().trim().split('\n').join(' ')
  rmSync(dir, { recursive: true })
  if (got !== want) { console.error(`watch: ${name}: expected "${want}", got "${got}"`); process.exitCode = 1 }
}
