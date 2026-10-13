const assert = require('node:assert/strict')
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright')
;(async () => {
  const browser = await chromium.launch({ headless: true })
  const page = await browser.newPage({ viewport: { width: 1400, height: 1200 } })
  const errors = [], writes = []
  page.on('pageerror', error => errors.push(error.message))
  const legacy = { id: 900, title: '旧配置超过三个', difficulty: 'EASY', tags: [], status: 1, description: '', sampleInput: '', sampleOutput: '', answerSql: 'SELECT 1;', testcases: ['SELECT 1;', 'SELECT 2;', 'SELECT 3;', 'SELECT 4;'] }
  await page.addInitScript(() => { localStorage.setItem('token', 'fixture'); localStorage.setItem('user', JSON.stringify({ id: 901, role: 'TEACHER' })); localStorage.setItem('theme-mode', 'light') })
  await page.route('**/api/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (!path.startsWith('/api/')) return route.continue()
    let data = []
    if (path === '/api/auth/me') data = { userId: 901, username: 'fixture', realName: '教师验收', role: 'TEACHER', status: 'ACTIVE' }
    else if (path === '/api/problem/admin/page') data = { items: [legacy], total: 1, page: 1, pageSize: 20 }
    else if (path === '/api/problem/admin/900') data = legacy
    else if (path === '/api/problem/admin' && route.request().method() === 'POST') { writes.push(route.request().postDataJSON()); data = { id: 902 } }
    await route.fulfill({ json: data })
  })
  await page.goto((process.env.THREE_CASE_FRONTEND_URL || 'http://127.0.0.1:8088') + '/teacher/problems')
  const dialog = page.getByRole('dialog')
  const create = async () => {
    await page.getByRole('button', { name: '新增题目', exact: true }).click()
    await dialog.getByPlaceholder('请输入题目标题').fill('边界配置验收')
    await dialog.getByPlaceholder('标准答案 SQL，判题以其结果集为准').fill('SELECT 1;')
  }
  await create()
  assert.equal(await dialog.locator('.testcase-item').count(), 3)
  assert.equal(await dialog.getByRole('button', { name: '+ 添加边界测试集', exact: true }).isDisabled(), true)
  await dialog.getByRole('button', { name: '保存', exact: true }).click()
  await page.getByText('请填写每个测试集的建表与造数据 SQL，草稿可移除暂未设计的边界测试集', { exact: true }).waitFor()
  assert.equal(writes.length, 0)
  await dialog.getByRole('button', { name: '移除', exact: true }).last().click()
  await dialog.getByRole('button', { name: '保存', exact: true }).click()
  await page.getByText('上线题目必须配置基础测试集和两个边界测试集，共 3 个', { exact: true }).last().waitFor()
  assert.equal(writes.length, 0)
  await dialog.getByRole('button', { name: '移除', exact: true }).last().click()
  await dialog.locator('.testcase-item textarea').fill('CREATE TABLE t (id INT);')
  await dialog.getByRole('button', { name: '保存', exact: true }).click()
  await page.getByText('上线题目必须配置基础测试集和两个边界测试集，共 3 个', { exact: true }).last().waitFor()
  assert.equal(writes.length, 0)
  await dialog.locator('.el-switch__core').click()
  await dialog.getByRole('button', { name: '保存', exact: true }).click()
  await dialog.waitFor({ state: 'hidden' })
  assert.equal(writes.length, 1)
  assert.equal(writes[0].status, 0)
  assert.equal(writes[0].testcases.length, 1)
  await create()
  for (let index = 0; index < 3; index++) await dialog.locator('.testcase-item textarea').nth(index).fill(`CREATE TABLE t (id INT); INSERT INTO t VALUES (${index});`)
  await dialog.getByRole('button', { name: '保存', exact: true }).click()
  await dialog.waitFor({ state: 'hidden' })
  assert.equal(writes.length, 2)
  assert.equal(writes[1].status, 1)
  assert.equal(writes[1].testcases.length, 3)
  await page.getByRole('button', { name: '编辑', exact: true }).click()
  await dialog.waitFor()
  assert.equal(await dialog.locator('.testcase-item').count(), 4)
  await dialog.getByRole('button', { name: '保存', exact: true }).click()
  await page.getByText('题目须配置 1 至 3 个测试集，上线时必须有 3 个', { exact: true }).waitFor()
  assert.equal(writes.length, 2)
  assert.deepEqual(errors, [])
  const report = { passed: true, scope: 'Docker-built teacher UI with API fixtures', checks: ['new defaults three', 'no add beyond three', 'empty dataset blocked', 'publish one or two blocked', 'draft one allowed', 'publish three allowed', 'legacy four blocked'], errors }
  require('node:fs').writeFileSync('outputs/testcases/teacher-frontend-verification.json', JSON.stringify(report, null, 2) + '\n')
  console.log(JSON.stringify(report, null, 2))
  await browser.close()
})().catch(error => { console.error(error); process.exit(1) })
