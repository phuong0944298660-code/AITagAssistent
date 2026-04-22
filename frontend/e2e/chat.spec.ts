import { test, expect, type Page } from '@playwright/test';

const FRONTEND_URL = 'http://localhost:5173';

async function waitForService(url: string, maxWaitMs = 30000) {
  const start = Date.now();
  while (Date.now() - start < maxWaitMs) {
    try {
      const res = await fetch(url);
      if (res.status < 500) return true;
    } catch {}
    await new Promise(r => setTimeout(r, 1000));
  }
  throw new Error(`Service not ready: ${url}`);
}

async function sendMessage(page: Page, text: string) {
  const input = page.locator('.chat-input');
  await input.fill(text);
  await page.locator('.send-btn').click();
}

async function waitForAiResponse(page: Page, timeout = 60000) {
  // Wait for loading to appear then disappear
  await page.locator('.loading-row').waitFor({ state: 'visible', timeout: 5000 }).catch(() => {});
  await page.locator('.loading-row').waitFor({ state: 'hidden', timeout });
  // Ensure at least one assistant message exists
  await page.locator('.message-row.assistant').last().waitFor({ timeout: 5000 });
}

test.beforeAll(async () => {
  await waitForService(FRONTEND_URL);
});

test.beforeEach(async ({ page }) => {
  await page.goto(FRONTEND_URL);
  await page.waitForSelector('.chat-input', { state: 'visible' });
});

test.describe('DMP Tag Assistant - Browser Automation Tests', () => {

  test('01 - Page loads with welcome message and suggestions', async ({ page }) => {
    const welcome = page.locator('.message-row.assistant').first();
    await expect(welcome).toContainText('DMP 标签问答助手');
    await expect(welcome).toContainText('查询标签资产信息');

    // Check suggestion buttons in welcome message
    const suggestions = page.locator('.sq-btn');
    await expect(suggestions).toHaveCount(3);
    await expect(suggestions.nth(0)).toContainText('业务口径');

    await page.screenshot({ path: 'e2e-screenshots/01-welcome.png', fullPage: true });
  });

  test('02 - Tag QA: ask about a tag and get text response', async ({ page }) => {
    await sendMessage(page, '什么是投诉工单数量标签');
    await waitForAiResponse(page);

    const lastAi = page.locator('.message-row.assistant').last();
    await expect(lastAi.locator('.text-content')).toBeVisible();

    const content = await lastAi.locator('.text-content').textContent();
    expect(content?.length).toBeGreaterThan(5);

    // Should have suggestion buttons
    await expect(lastAi.locator('.sq-btn').first()).toBeVisible();

    await page.screenshot({ path: 'e2e-screenshots/02-tag-qa.png', fullPage: true });
  });

  test('03 - Tag recommendation with clarification flow', async ({ page }) => {
    // Step 1: ask for recommendation
    await sendMessage(page, '帮我推荐标签');
    await waitForAiResponse(page);

    let lastAi = page.locator('.message-row.assistant').last();
    const clarifyContent = await lastAi.locator('.text-content').textContent();

    // Should be a clarification asking for audience and/or goal
    const isClarify = clarifyContent?.includes('客群') || clarifyContent?.includes('营销目标') || clarifyContent?.includes('确认');
    expect(isClarify).toBe(true);

    await page.screenshot({ path: 'e2e-screenshots/03a-clarify.png', fullPage: true });

    // Step 2: answer with audience
    await sendMessage(page, '后付费');
    await waitForAiResponse(page);

    lastAi = page.locator('.message-row.assistant').last();
    const responseContent = await lastAi.locator('.text-content').textContent();

    // After providing audience, should get recommendation or another clarify for goal
    const hasResult = responseContent && (
      responseContent.includes('推荐') ||
      responseContent.includes('标签') ||
      responseContent.includes('目标')
    );
    expect(hasResult).toBe(true);

    await page.screenshot({ path: 'e2e-screenshots/03b-recommend.png', fullPage: true });
  });

  test('04 - Case query: search for marketing cases', async ({ page }) => {
    await sendMessage(page, '查询5G推广的案例');
    await waitForAiResponse(page);

    const lastAi = page.locator('.message-row.assistant').last();

    // Either case cards or text response (if no cases found)
    const caseCards = lastAi.locator('.case-card');
    const textContent = lastAi.locator('.text-content');

    const caseCount = await caseCards.count();
    const hasText = await textContent.isVisible().catch(() => false);

    if (caseCount > 0) {
      await expect(caseCards.first().locator('.case-name')).toBeVisible();
    } else if (hasText) {
      const txt = await textContent.textContent();
      expect(txt?.length).toBeGreaterThan(5);
    }

    await page.screenshot({ path: 'e2e-screenshots/04-case-query.png', fullPage: true });
  });

  test('05 - Tag list: browse tags by audience', async ({ page }) => {
    await sendMessage(page, '后付费有哪些投诉标签');
    await waitForAiResponse(page);

    const lastAi = page.locator('.message-row.assistant').last();

    // Check for tag list panel
    const tagPanel = lastAi.locator('.tag-list-panel');
    const tagButtons = lastAi.locator('.tag-btn');

    const btnCount = await tagButtons.count();
    if (btnCount > 0) {
      await expect(tagButtons.first()).toBeVisible();
      await tagButtons.first().click();
      // After clicking a tag, should show detail or send message
      await page.waitForTimeout(1000);
    } else {
      // Fallback: at least text response
      await expect(lastAi.locator('.text-content')).toBeVisible();
    }

    await page.screenshot({ path: 'e2e-screenshots/05-tag-list.png', fullPage: true });
  });

  test('06 - New session clears chat history', async ({ page }) => {
    // First send a message
    await sendMessage(page, '你好');
    await waitForAiResponse(page);

    const msgCountBefore = await page.locator('.message-row').count();
    expect(msgCountBefore).toBeGreaterThan(1);

    // Click new chat
    await page.locator('.new-chat-btn').click();
    await page.waitForTimeout(500);

    // Should reset to welcome message only
    const msgCountAfter = await page.locator('.message-row').count();
    expect(msgCountAfter).toBe(1);

    const welcome = page.locator('.message-row.assistant').first();
    await expect(welcome).toContainText('DMP 标签问答助手');

    await page.screenshot({ path: 'e2e-screenshots/06-new-session.png', fullPage: true });
  });

  test('07 - Suggested question click works', async ({ page }) => {
    // Use suggestion from welcome message
    const firstSuggest = page.locator('.sq-btn').first();
    const suggestText = await firstSuggest.textContent();
    await firstSuggest.click();

    // User message should appear
    const userMsg = page.locator('.message-row.user').last();
    await expect(userMsg).toContainText(suggestText || '');

    await waitForAiResponse(page);
    const lastAi = page.locator('.message-row.assistant').last();
    await expect(lastAi.locator('.text-content')).toBeVisible();

    await page.screenshot({ path: 'e2e-screenshots/07-suggest-click.png', fullPage: true });
  });

});
