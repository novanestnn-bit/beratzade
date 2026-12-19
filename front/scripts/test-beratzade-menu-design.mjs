import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const base = process.env.BASE_URL || 'http://127.0.0.1:14200';
assert.ok(['localhost', '127.0.0.1'].includes(new URL(base).hostname), 'Test is restricted to localhost');

const tenant = {
  id: 19,
  name: 'Beratzade Kebap & Kahvaltı Salonu',
  public_slug: 'beratzade-test-fixture',
  currency_code: 'TRY',
  logo_filename: null,
  header_background_filename: null,
  phone: '+905354041484',
  whatsapp: '+905354041484',
};
const landingTenant = {
  ...tenant,
  id: 89,
  public_slug: 'beratzade-kebap-kahvalti-salonu',
};
const product = (id, name, category, image_url = null) => ({
  id,
  source: 'product',
  name,
  price_cents: 100,
  price_formatted: '1.00',
  description: 'Synthetic menu UI fixture.',
  category,
  subcategory: null,
  image_url,
  available: true,
});
const products = [
  product(1, 'Menemen', 'Kahvaltı'),
  product(2, 'Tost', 'Kahvaltı'),
  product(3, 'Adana Kebap Servis', 'Kebaplar ve Izgaralar'),
];
const categories = [
  { id: 'kahvalti', name: 'Kahvaltı', products: products.slice(0, 2), subcategories: [] },
  { id: 'kebaplar-ve-izgaralar', name: 'Kebaplar ve Izgaralar', products: [products[2]], subcategories: [] },
];
const fullMenu = {
  tenant_id: tenant.id,
  tenant_name: tenant.name,
  currency: 'TRY',
  categories,
  category_tree: categories,
};
let currentMenu = fullMenu;

const browser = await puppeteer.launch({
  executablePath: process.env.PUPPETEER_EXECUTABLE_PATH,
  headless: true,
  args: ['--no-sandbox'],
});
const writes = [];
const runtimeErrors = [];
let delayedInitialResponses = 0;
let landingTenantListRequests = 0;
try {
  const page = await browser.newPage();
  await page.setRequestInterception(true);
  page.on('pageerror', error => runtimeErrors.push(error.message));
  page.on('request', async request => {
    const url = new URL(request.url());
    const pathname = url.pathname.replace(/^\/api(?=\/)/, '');
    if (!['GET', 'HEAD', 'OPTIONS'].includes(request.method())) {
      writes.push(`${request.method()} ${url.pathname}`);
      return request.abort('blockedbyclient');
    }
    if (pathname === '/users/me') {
      return request.respond({ status: 200, contentType: 'application/json', body: 'null' });
    }
    if (pathname === '/public/tenants/beratzade-test-fixture') {
      if (delayedInitialResponses < 2) {
        delayedInitialResponses += 1;
        await new Promise(resolve => setTimeout(resolve, 350));
      }
      return request.respond({ status: 200, contentType: 'application/json', body: JSON.stringify(tenant) });
    }
    if (pathname === '/public/tenants') {
      landingTenantListRequests += 1;
      return request.respond({ status: 200, contentType: 'application/json', body: JSON.stringify([landingTenant]) });
    }
    if (pathname === `/public/tenants/${landingTenant.public_slug}`) {
      await new Promise(resolve => setTimeout(resolve, 350));
      return request.respond({ status: 200, contentType: 'application/json', body: JSON.stringify(landingTenant) });
    }
    if (pathname === `/public/tenants/${landingTenant.id}/menu`) {
      await new Promise(resolve => setTimeout(resolve, 350));
      return request.respond({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ ...fullMenu, tenant_id: landingTenant.id, tenant_name: landingTenant.name }),
      });
    }
    if (pathname === `/public/tenants/${tenant.id}/menu`) {
      if (delayedInitialResponses < 2) {
        delayedInitialResponses += 1;
        await new Promise(resolve => setTimeout(resolve, 350));
      }
      return request.respond({ status: 200, contentType: 'application/json', body: JSON.stringify(currentMenu) });
    }
    return request.continue();
  });

  await page.setViewport({ width: 390, height: 844 });
  const initialNavigation = page.goto(`${base}/public-menu/${tenant.public_slug}?lang=tr`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-testid="beratzade-startup-menu"]');
  await page.waitForSelector('[data-testid="beratzade-contact-fab"]');
  assert.deepEqual(
    await page.$$eval('[data-testid="beratzade-contact-fab"] a', links => links.map(link => [link.dataset.contact, link.getAttribute('href')])),
    [
      ['instagram', 'https://www.instagram.com/beratzade_kebap_kahvalt?jplx=b2o1ZHN5YmtuMGts'],
      ['phone', 'tel:+905354041484'],
      ['whatsapp', 'https://wa.me/905354041484'],
      ['google-review', 'https://g.page/r/Cbij12waSLZJEBM/review'],
    ],
    'Public menu must show working fixed Instagram, phone, WhatsApp, and Google review links',
  );
  const contactFabBounds = await page.$eval('[data-testid="beratzade-contact-fab"]', element => element.getBoundingClientRect().toJSON());
  assert.ok(contactFabBounds.right <= 390 && contactFabBounds.bottom <= 844, 'Contact shortcuts must fit within the phone viewport');
  assert.equal(await page.$$eval('.beratzade-choice-card', cards => cards.length), 2, 'Static menu choices must appear during a delayed API response');
  assert.equal(await page.$('.public-menu-product'), null, 'Loading view must not show stale product prices');
  assert.equal(await page.$('#beratzade-menu-title'), null, 'Main menu must not show the slogan hero');
  await page.click('.beratzade-choice-card[data-section="kahvalti"]');
  await page.waitForSelector('[data-testid="beratzade-startup-groups"]');
  assert.equal(await page.$$eval('[data-testid="beratzade-startup-groups"] .beratzade-group-card', cards => cards.length), 8, 'Breakfast groups must open before the delayed menu API responds');
  assert.equal(await page.$('.public-menu-product'), null, 'Startup category view must not show stale product prices');
  await initialNavigation;
  await page.waitForFunction(() => !document.querySelector('[data-testid="beratzade-startup-menu"]'));
  await page.waitForSelector('.beratzade-menu-home-link');
  assert.equal(await page.$$eval('.beratzade-group-card', cards => cards.length), 8);
  await page.click('.beratzade-menu-home-link');
  await page.waitForSelector('.beratzade-choice-card');
  assert.equal(await page.$('#beratzade-menu-title'), null, 'Main menu must not show the slogan hero');
  assert.equal(await page.$('.beratzade-choice-count'), null, 'Main menu must not show product counts');
  for (const width of [320, 375, 390, 430, 768, 1024, 1440]) {
    await page.setViewport({ width, height: 844 });
    const layout = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      cards: [...document.querySelectorAll('.beratzade-choice-card')].map(card => card.getBoundingClientRect().toJSON()),
      intro: document.querySelector('.beratzade-landing-intro')?.getBoundingClientRect().toJSON() ?? null,
      content: document.querySelector('.public-menu-content.is-beratzade-landing')?.getBoundingClientRect().toJSON() ?? null,
    }));
    assert.ok(layout.scrollWidth <= width, `Menu must not overflow at ${width}px`);
    assert.equal(layout.cards.length, 2);
    if (width <= 699) {
      assert.ok(layout.cards.every(card => card.width >= width - 40), `Phone menu cards must use the available width at ${width}px`);
      assert.ok(layout.cards[1].top > layout.cards[0].top, `Phone menu cards must stack at ${width}px`);
      assert.ok(layout.intro?.height > 0, `Phone main menu must include the editorial intro at ${width}px`);
      assert.ok(Math.abs(layout.cards[0].height - layout.cards[1].height) < 2, `Phone menu sections must share the available height at ${width}px`);
      assert.ok(layout.content?.height >= 760, `Phone menu must fill the visible page below its header at ${width}px`);
    } else if (width >= 850) {
      assert.ok(Math.abs(layout.cards[1].top - layout.cards[0].top) < 2, `Desktop menu cards must share a row at ${width}px`);
    }
  }
  await page.setViewport({ width: 390, height: 844 });
  assert.deepEqual(
    await page.$$eval('.beratzade-choice-card', cards => cards.map(card => card.dataset.section)),
    ['kahvalti', 'kebap-sulu-yemekler'],
  );
  assert.ok((await page.evaluate(() => document.documentElement.scrollWidth)) <= 391, 'Main menu must fit a phone viewport');

  await page.click('.beratzade-choice-card[data-section="kahvalti"]');
  await page.waitForSelector('.beratzade-group-card');
  assert.equal(await page.$$eval('.beratzade-group-card', cards => cards.length), 8);
  assert.equal(await page.$$eval('.beratzade-section-quick-nav', navs => navs.length), 1, 'Section landing must show one quick navigation bar');
  assert.ok(await page.$('.beratzade-group-card[data-group="icecek-cesitleri"]'), 'Breakfast must include the drinks group');
  await page.click('.beratzade-group-card[data-group="serpme-kahvalti"]');
  await page.waitForSelector('[data-testid="menu-quick-categories"] button');
  assert.deepEqual(
    await page.$$eval('[data-testid="menu-quick-categories"] button', buttons => buttons.slice(0, 3).map(button => button.textContent.trim())),
    ['Ana Menüye Dön', 'Kahvaltı', 'Kebap & Sulu Yemekler'],
    'Breakfast groups must keep main menu first and expose both main sections',
  );
  await page.click('[data-testid="menu-quick-categories"] button:nth-child(3)');
  await page.waitForFunction(() => new URL(location.href).searchParams.get('section') === 'kebap-sulu-yemekler');
  await page.waitForSelector('.beratzade-group-card');
  assert.equal(await page.$$eval('.beratzade-group-card', cards => cards.length), 9, 'Section shortcut must switch to grill groups');
  const dailyMealsImage = await page.$eval('.beratzade-group-card[data-group="gunluk-sulu-yemekler"] img', image => image.src);
  assert.equal(new URL(dailyMealsImage).pathname, '/menu-images/beratzade/gunluk-sulu-yemekler.jpg');
  assert.equal(await page.evaluate(async src => (await fetch(src)).ok, dailyMealsImage), true, 'Daily meals category photo must be reachable');
  assert.equal(await page.$$eval('.beratzade-section-quick-nav', navs => navs.length), 1, 'Grill section landing must not duplicate its quick navigation bar');
  assert.deepEqual(
    await page.$$eval('[data-testid="menu-quick-categories"] button', buttons => buttons.slice(0, 3).map(button => button.textContent.trim())),
    ['Ana Menüye Dön', 'Kahvaltı', 'Kebap & Sulu Yemekler'],
    'Grill groups must keep main menu first and expose both main sections',
  );
  await page.click('[data-testid="menu-quick-categories"] button:nth-child(2)');
  await page.waitForFunction(() => new URL(location.href).searchParams.get('section') === 'kahvalti');
  await page.waitForFunction(() => document.querySelectorAll('.beratzade-group-card').length === 8);
  assert.equal(await page.$$eval('.beratzade-group-card', cards => cards.length), 8, 'Section shortcut must switch back to breakfast groups');
  assert.match(new URL(page.url()).searchParams.get('section'), /kahvalti/);

  await page.click('.beratzade-menu-home-link');
  await page.waitForSelector('.beratzade-choice-card');
  await page.click('.beratzade-choice-card[data-section="kebap-sulu-yemekler"]');
  await page.waitForSelector('.beratzade-group-card');
  assert.equal(await page.$$eval('.beratzade-group-card', cards => cards.length), 9);
  assert.ok(await page.$('.beratzade-group-card[data-group="icecek-cesitleri"]'), 'Kebab and daily meals must include the drinks group');

  await page.click('.beratzade-group-card[data-group="izgara-kebap"]');
  await page.waitForSelector('.public-menu-product[data-product-key="product:3"]');
  const rendered = await page.$eval('.public-menu-product[data-product-key="product:3"]', card => card.innerText);
  assert.match(rendered, /Adana Kebap Porsiyon/);
  assert.doesNotMatch(rendered, /Servis/);
  assert.match(rendered, /₺1,00/);
  await page.click('.public-menu-product-card');
  await page.waitForSelector('.public-menu-detail[data-product-key="product:3"]');
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => !document.querySelector('.public-menu-detail'));

  currentMenu = { ...fullMenu, categories: [], category_tree: [] };
  await page.goto(`${base}/public-menu/${tenant.public_slug}?lang=tr`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-testid="beratzade-empty-menu"]');
  assert.match(
    await page.$eval('[data-testid="beratzade-empty-menu"]', element => element.innerText),
    /Menümüz hazırlanıyor\./,
  );
  assert.equal(await page.$('.beratzade-choice-card'), null, 'Empty catalog must not show category navigation');
  assert.equal(await page.$('.beratzade-group-card'), null, 'Empty catalog must not show category groups');
  assert.equal(await page.$('.public-menu-product'), null, 'Empty catalog must not show product cards');

  const homepageNavigation = page.goto(`${base}/beratzade`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('.hero h1');
  assert.match(await page.$eval('.nav-cta', element => element.href), /public-menu\/beratzade-kebap-kahvalti-salonu/);
  await homepageNavigation;
  assert.equal(landingTenantListRequests, 0, 'Beratzade homepage must resolve its known tenant directly, not fetch the full tenant list');
  const optimizedImages = await page.evaluate(() => performance.getEntriesByType('resource')
    .map(entry => new URL(entry.name).pathname)
    .filter(path => path.includes('-768.webp')));
  assert.ok(optimizedImages.includes('/menu-categories/kebaplar-ve-izgaralar-768.webp'), 'Phone homepage must choose the smaller hero image');

  assert.deepEqual(writes, [], 'No API write requests may be made');
  assert.deepEqual(runtimeErrors, [], 'Browser must have no runtime errors');
  console.log(JSON.stringify({
    result: 'passed',
    data: 'synthetic browser-only fixture; not an API integration test',
    viewport: '390x844',
    responsiveWidths: [320, 375, 390, 430, 768, 1024, 1440],
    delayedApiStartup: 'breakfast groups open before the menu API responds; no stale prices shown',
    homepageTenantLookup: 'direct slug; no public tenant-list request',
    mobileHeroVariant: optimizedImages.includes('/menu-categories/kebaplar-ve-izgaralar-768.webp'),
    entryCards: 2,
    breakfastGroups: 8,
    grillGroups: 9,
    emptyCatalog: 'preparing message; no categories or products shown',
    orderWrites: 0,
    runtimeErrors: 0,
  }));
} finally {
  await browser.close();
}
