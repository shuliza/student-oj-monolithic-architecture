const assert = require('node:assert/strict')
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright')

;(async () => {
  const browser = await chromium.launch({ headless: true })
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
  const errors = []
  page.on('pageerror', error => { errors.push(error.message); console.error('PAGE ERROR', error.message) })
  const problem = { id: 1, title: '三测试集交互验收', difficulty: 'EASY', tags: [], status: 'TODO', passRate: 0, submissions: 1, description: '查询所有记录。', sampleInput: '基本样例', sampleOutput: 'id' }
  const cases = [
    { ordinal: 1, label: '基础测试集', status: 'ACCEPTED', runtimeMs: 1, match: true, message: '基础通过', columns: ['id'], rows: [{ id: 1 }], expectedColumns: ['id'], expectedRows: [{ id: 1 }] },
    { ordinal: 2, label: '空值边界', status: 'WRONG_ANSWER', runtimeMs: 2, match: false, message: '结果不一致', columns: ['id', 'name'], rows: [{ id: 2, name: '' }], expectedColumns: ['id', 'name'], expectedRows: [{ id: 2, name: null }] },
    { ordinal: 3, label: '空表边界', status: 'RUNTIME_ERROR', runtimeMs: 3, match: false, message: "Unknown column 'missing'", columns: [], rows: [], expectedColumns: ['id'], expectedRows: [] }
  ]
  let submission = { id: 901, problemId: 1, problemTitle: problem.title, userId: 901, userName: '验收账号', status: 'WRONG_ANSWER', score: 33, runtimeMs: 6, submittedAt: '2026-10-08 16:00:00', message: '1 / 3 通过', caseResults: cases }
  let runCount = 0, submitCount = 0, historyDetailCount = 0
  await page.addInitScript(() => {
    localStorage.setItem('token', 'fixture-token')
    localStorage.setItem('user', JSON.stringify({ id: 901, username: 'fixture', realName: '验收账号', role: 'STUDENT', status: 'ACTIVE' }))
    localStorage.setItem('theme-mode', 'light')
  })
  await page.route('**/api/**', async route => {
    const url = new URL(route.request().url())
    const path = url.pathname
    if (!path.startsWith('/api/')) return route.continue()
    let data
    if (path === '/api/auth/me') data = { userId: 901, username: 'fixture', realName: '验收账号', role: 'STUDENT', status: 'ACTIVE' }
    else if (path === '/api/problem/window') data = { items: [problem], total: 1, offset: 0, hasPrevious: false, hasNext: false }
    else if (path === '/api/problem/1') data = problem
    else if (path === '/api/submission/mine') { const { caseResults, ...lean } = submission; data = [lean] }
    else if (path === '/api/submission/901') { historyDetailCount++; data = submission }
    else if (path === '/api/submission/judge') { submitCount++; data = submission }
    else if (path === '/api/submission/run') { runCount++; data = { status: 'ACCEPTED', runtimeMs: 1, message: '基础通过', match: true, columns: ['id'], rows: [{ id: 1 }] } }
    else if (path.endsWith('/unread-count')) data = { count: 0 }
    else data = []
    await route.fulfill({ json: data })
  })
  await page.goto((process.env.THREE_CASE_FRONTEND_URL || 'http://127.0.0.1:8088') + '/student/editor/1')
  console.log('Loaded', page.url())
  await page.locator('.submit-button').waitFor({ timeout: 10000 }).catch(async error => {
    console.log(await page.locator('body').innerText())
    console.log('Errors', errors)
    await page.screenshot({ path: '/tmp/oj-three-case-error.png' })
    throw error
  })
  await page.waitForFunction(() => !document.querySelector('.submit-button').disabled)
  await page.locator('.submit-button').click()
  await page.locator('.dataset-tabs').waitFor()
  assert.equal(await page.locator('.dataset-tab').count(), 3)
  assert.match(await page.locator('.dataset-tab.active').innerText(), /边界测试集 1/)
  assert.match(await page.locator('.output-card').first().innerText(), /NULL/)
  assert.match(await page.locator('.output-card').last().innerText(), /""/)
  await page.locator('.dataset-tab').nth(0).click()
  assert.match(await page.locator('.dataset-panel').innerText(), /基础通过/)
  await page.locator('.dataset-tab').nth(2).click()
  assert.match(await page.locator('.dataset-panel').innerText(), /Unknown column/)
  assert.match(await page.locator('.output-card').first().innerText(), /空结果集（0 行）/)
  assert.match(await page.locator('.output-card').last().innerText(), /执行未完成/)
  await page.locator('.vertical-workspace-divider').focus()
  for (let index = 0; index < 10; index++) await page.keyboard.press('ArrowUp')
  await page.screenshot({ path: 'outputs/testcases/frontend-light.png', fullPage: true })
  await page.locator('.theme-toggle').click()
  await page.screenshot({ path: 'outputs/testcases/frontend-dark.png', fullPage: true })
  await page.locator('.run-button').click()
  await page.locator('.run-result-table').waitFor()
  assert.equal(await page.locator('.dataset-tabs').count(), 0)
  assert.equal(runCount, 1)
  // Defensively reject case detail disclosure on success, even if a server
  // accidentally sends the previous failed case list along with ACCEPTED.
  submission = { ...submission, status: 'ACCEPTED', score: 100 }
  await page.locator('.submit-button').click()
  await page.locator('.submission-success').waitFor()
  assert.equal(await page.locator('.dataset-tabs').count(), 0)
  assert.equal(await page.locator('.dataset-comparison').count(), 0)
  submission = { ...submission, status: 'WRONG_ANSWER', score: 33 }
  await page.getByRole('button', { name: '提交记录', exact: true }).click()
  await page.getByRole('button', { name: '查看结果', exact: true }).click()
  await page.locator('.dataset-tabs').waitFor()
  assert.equal(historyDetailCount, 1)
  assert.equal(submitCount, 2)
  submission = { ...submission, status: 'TESTCASE_CONFIGURATION_ERROR', caseResults: [], message: '测试集配置不足，联系教师' }
  await page.locator('.submit-button').click()
  await page.locator('.result-body.configuration-error').waitFor()
  assert.match(await page.locator('.result-body').innerText(), /测试集配置异常/)
  assert.equal(await page.locator('.dataset-tabs').count(), 0)
  assert.deepEqual(errors, [])
  const report = { passed: true, scope: 'Docker-built UI with API fixtures', checks: ['three selectable cases', 'first failure selected', 'NULL vs empty string', 'execution error and empty results', 'light and dark theme screenshots', 'basic run only', 'success hides case details', 'on-demand history detail'], errors }
  require('node:fs').writeFileSync('outputs/testcases/frontend-verification.json', JSON.stringify(report, null, 2) + '\n')
  console.log(JSON.stringify(report, null, 2))
  await browser.close()
})().catch(error => { console.error(error); process.exit(1) })
