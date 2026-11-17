/* Capture real task-② pages and exercise navigation in Chromium.
 * Dependencies: playwright (use an installed Chromium channel or executable).
 * Start page_audit.py serve first. Generated evidence contains no cookies.
 */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require('playwright');

const repo = path.resolve(__dirname, '../..');
const out = path.join(repo, 'doc/page-navigation');
const work = process.env.PAGE_AUDIT_WORK_DIR;
const origin = 'http://127.0.0.1:8765';
const pages = JSON.parse(fs.readFileSync(path.join(work, 'pages.json'), 'utf8'));
const paths = Object.fromEntries(pages.map(([id, , url]) => [id, url]));

(async () => {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.PAGE_AUDIT_BROWSER
      ? { executablePath: process.env.PAGE_AUDIT_BROWSER }
      : { channel: 'chrome' }) });
  const context = await browser.newContext({ viewport: { width: 1440, height: 960 },
    locale: 'zh-CN', colorScheme: 'light', reducedMotion: 'reduce' });
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  const requests = [], errors = [], externalFailures = [], explicitAssetProbes = [];
  page.on('response', r => {
    if (r.url().startsWith(origin)) requests.push({ url: r.url().slice(origin.length),
      status: r.status(), type: r.request().resourceType() });
  });
  page.on('pageerror', e => errors.push(e.message));
  page.on('requestfailed', request => {
    if (!request.url().startsWith(origin)) externalFailures.push({
      url: request.url(), error: request.failure()?.errorText });
  });
  const shots = [], transitions = [];
  fs.mkdirSync(path.join(out, 'screenshots'), { recursive: true });
  try {
    // Chrome's automatic favicon request is not always surfaced as a page event.
    const favicon = await context.request.get(origin + '/favicon.ico');
    explicitAssetProbes.push({ path: '/favicon.ico', status: favicon.status(),
      checked_at: new Date().toISOString(), method: 'explicit HTTP GET' });
    for (const [id, label, url] of pages) {
      const response = await page.goto(origin + url, { waitUntil: 'networkidle' });
      assert.equal(response.status(), 200, url);
      await page.evaluate(() => document.fonts.ready);
      const mainCss = await page.locator('link[rel="stylesheet"]').evaluateAll(
        els => els.map(e => e.getAttribute('href')));
      assert(mainCss.some(x => x.includes('/static/blog/dist/')), 'Vite CSS missing');
      const expectedCards = { home: 6, category: 2, tag: 1, author: 6, search: 1 };
      let cards = null;
      if (id in expectedCards) {
        cards = await page.locator('article h2 a').count();
        assert.equal(cards, expectedCards[id], `Unexpected article count on ${id}`);
        assert((await page.locator('article h2').first().innerText()).includes('从用户故事写出可验收的需求'));
      }
      if (['article', 'archives'].includes(id)) {
        assert((await page.locator('body').innerText()).includes('从用户故事写出可验收的需求'),
          `Theme content missing on ${id}`);
      }
      const file = `screenshots/${id}.png`;
      await page.screenshot({ path: path.join(out, file), fullPage: true });
      shots.push({ id, page: label, path: url, status: response.status(),
        title: await page.title(), screenshot: file, viewport: '1440 × 960',
        article_cards: cards, stylesheets: mainCss });
    }

    async function link(from, to, selector, label) {
      await page.goto(origin + paths[from], { waitUntil: 'networkidle' });
      const source = page.url();
      const target = page.locator(selector || `a[href="${paths[to]}"]:visible`).first();
      const href = await target.getAttribute('href');
      await target.click();
      await page.waitForURL(origin + paths[to]);
      await page.waitForLoadState('networkidle');
      transitions.push({ from, to, label, source: source.slice(origin.length),
        href, destination: page.url().slice(origin.length), method: 'browser click', passed: true });
    }
    await link('home', 'category', null, '桌面导航分类');
    await link('home', 'tag', null, '文章标签 / 侧栏标签');
    await link('home', 'article', 'article h2 a:visible', '文章标题');
    await link('category', 'article', 'article h2 a:visible', '分类列表标题');
    await link('tag', 'article', 'article h2 a:visible', '标签列表标题');
    await link('home', 'archives', 'header a[href="/archives.html"]:visible', '导航归档');
    await link('archives', 'article', null, '归档中的文章标题');
    await link('article', 'category', null, '详情分类');
    await link('article', 'tag', null, '详情标签');
    await link('article', 'home', 'header a[href="/"]:visible', '站点标志返回首页');
    await link('home', 'login', null, '侧栏登录入口');
    await link('login', 'register', null, '创建账号');
    await link('register', 'login', null, '已有账号登录');
    await link('login', 'forget', null, '找回密码');
    await link('login', 'home', 'a[href="/"]:visible', '返回首页');

    await page.goto(origin, { waitUntil: 'networkidle' });
    await page.locator('#header-search-input').fill('需求');
    await page.locator('#header-search-input').press('Enter');
    await page.waitForURL(url => url.pathname.startsWith('/search') && url.searchParams.get('q') === '需求');
    await page.waitForLoadState('networkidle');
    assert((await page.locator('article h2').first().innerText()).includes('从用户故事写出可验收的需求'));
    transitions.push({ from: 'home', to: 'search', label: '搜索框输入需求并回车',
      destination: decodeURI(page.url().slice(origin.length)), method: 'GET form submit', passed: true });
    const searchLink = page.locator(`a[href="${paths.article}"]:visible`).first();
    await searchLink.click();
    await page.waitForURL(origin + paths.article);
    transitions.push({ from: 'search', to: 'article', label: '搜索结果标题',
      destination: paths.article, method: 'browser click', passed: true });

    const mobile = await context.newPage();
    await mobile.setViewportSize({ width: 390, height: 844 });
    await mobile.goto(origin, { waitUntil: 'networkidle' });
    await mobile.locator('button[aria-controls="mobile-nav"]').click();
    await mobile.locator('#mobile-nav').waitFor({ state: 'visible' });
    await mobile.screenshot({ path: path.join(out, 'screenshots/mobile-menu.png'), fullPage: true });
    await mobile.locator(`#mobile-nav a[href="${paths.category}"]`).first().click();
    await mobile.waitForURL(origin + paths.category);
    transitions.push({ from: 'home', to: 'category', label: '移动端展开菜单后点击分类',
      destination: paths.category, viewport: '390 × 844', method: 'browser click', passed: true });
    shots.push({ id: 'mobile-menu', page: '移动端首页菜单', path: '/',
      screenshot: 'screenshots/mobile-menu.png', viewport: '390 × 844' });
    await mobile.close();
  } finally {
    const failedResources = requests.filter(r => r.status >= 400);
    const evidence = { origin, browser: browser.version(),
      captured_at: new Date().toISOString(), screenshots: shots, transitions,
      failed_local_resources: failedResources, browser_errors: [...new Set(errors)],
      external_request_failures: [...new Map(externalFailures.map(r => [r.url, r])).values()],
      explicit_asset_probes: explicitAssetProbes,
      local_requests: [...new Map(requests.map(r => [r.url, r])).values()] };
    fs.writeFileSync(path.join(out, 'browser-evidence.json'), JSON.stringify(evidence, null, 2) + '\n');
    await browser.close();
    console.log(JSON.stringify({ screenshots: shots.length, transitions: transitions.length,
      failedResources, errors: evidence.browser_errors }, null, 2));
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
