const { chromium } = require('C:\\Users\\kophy\\AppData\\Roaming\\npm\\node_modules\\@playwright\\cli\\node_modules\\playwright');

async function testReportScreen() {
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  const page = await browser.newPage();

  // Collect console errors
  const errors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') errors.push(msg.text());
  });

  await page.goto('http://localhost:5173/#demo-report');
  await page.waitForTimeout(3000);
  await page.screenshot({ path: 'test-report-screen.png', fullPage: false });

  // Check the heading text
  const heading = await page.textContent('h1');
  console.log('H1 text:', heading);

  // Check for the report screen test id
  const reportScreen = await page.locator('[data-testid="screen-report"]').count();
  console.log('Report screen found:', reportScreen > 0 ? 'YES' : 'NO');

  // Check for the idea text display
  const pageText = await page.locator('[data-testid="screen-report"]').first().textContent();
  const hasIdeaText = pageText && pageText.includes('AI-сервис');
  console.log('Idea text displayed:', hasIdeaText ? 'YES' : 'NO');

  // Check for the button
  const buttons = await page.locator('button').allTextContents();
  console.log('Buttons:', JSON.stringify(buttons));
  const hasNewAnalysisBtn = buttons.some(b => b.includes('Новый анализ'));
  console.log('Has "Новый анализ" button:', hasNewAnalysisBtn ? 'YES' : 'NO');

  // Check button position (should be on the right)
  const btnLocator = page.locator('button', { hasText: 'Новый анализ' });
  const btnCount = await btnLocator.count();
  if (btnCount > 0) {
    const btnBox = await btnLocator.first().boundingBox();
    const headerBox = await page.locator('[data-testid="screen-report"] > div').first().boundingBox();
    if (btnBox && headerBox) {
      const isOnRight = btnBox.x > headerBox.x + headerBox.width / 2;
      console.log('Button on right side:', isOnRight ? 'YES' : 'NO');
    }
  }

  // Test clicking "Новый анализ" button - should return to step 1
  if (btnCount > 0) {
    await btnLocator.first().click();
    await page.waitForTimeout(1000);
    const newUrl = page.url();
    console.log('URL after click:', newUrl);
    await page.screenshot({ path: 'test-after-new-analysis.png', fullPage: false });
    // Check if we're back on step 1 (input screen)
    const inputScreen = await page.locator('textarea').count();
    console.log('Back to input screen (textarea found):', inputScreen > 0 ? 'YES' : 'NO');
  }

  console.log('Console errors:', errors.length > 0 ? JSON.stringify(errors) : 'NONE');

  await browser.close();
  console.log('TEST COMPLETE');
}

testReportScreen().catch(e => {
  console.error('ERROR:', e.message);
  process.exit(1);
});
