import { chromium } from "playwright";

function required(name) {
  const value = process.env[name];
  if (!value) throw new Error(`${name} is required.`);
  return value;
}

async function assertNoHorizontalOverflow(page, label) {
  const dimensions = await page.evaluate(() => ({
    body: document.body.scrollWidth,
    document: document.documentElement.scrollWidth,
    viewport: window.innerWidth,
  }));
  if (Math.max(dimensions.body, dimensions.document) > dimensions.viewport) {
    throw new Error(`${label} has horizontal overflow: ${JSON.stringify(dimensions)}`);
  }
  return dimensions;
}

async function signIn(page, frontend, email, password) {
  await page.goto(`${frontend}/access`, { waitUntil: "networkidle" });
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: "Sign in securely" }).click();
  await page.waitForURL(`${frontend}/app`, { waitUntil: "networkidle" });
  await page.getByRole("heading", { name: "Variant evidence, structured for review." }).waitFor();
}

async function main() {
  const frontend = required("LOCUS_SHELL_FRONTEND_URL").replace(/\/$/, "");
  const email = required("LOCUS_SHELL_TEST_EMAIL");
  const password = required("LOCUS_SHELL_TEST_PASSWORD");
  const screenshotPath = required("LOCUS_SHELL_SCREENSHOT_PATH");
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE }
      : {}),
  });

  try {
    const desktopContext = await browser.newContext({ viewport: { width: 1280, height: 720 } });
    const desktopPage = await desktopContext.newPage();
    await signIn(desktopPage, frontend, email, password);
    const desktop = await assertNoHorizontalOverflow(desktopPage, "desktop workspace");
    const desktopNavigation = (await desktopPage.locator('nav[aria-label="Workspace navigation"] button').allTextContents()).map((label) => label.trim());
    if (desktopNavigation.join("|") !== "Overview|Cases|Evidence|Releases|Workspace") {
      throw new Error(`Desktop navigation mismatch: ${JSON.stringify(desktopNavigation)}`);
    }
    await desktopContext.close();

    const mobileContext = await browser.newContext({ viewport: { width: 375, height: 812 }, isMobile: true });
    const mobilePage = await mobileContext.newPage();
    await signIn(mobilePage, frontend, email, password);
    const beforeOpen = await assertNoHorizontalOverflow(mobilePage, "mobile workspace before drawer opens");
    const trigger = mobilePage.getByRole("button", { name: "Open workspace navigation" });
    await trigger.waitFor();
    if (!(await trigger.isVisible())) throw new Error("Mobile navigation trigger is not visible at 375px.");
    await trigger.click();
    const drawer = mobilePage.locator('[role="dialog"]');
    await drawer.waitFor();
    await mobilePage.waitForTimeout(550);
    const drawerBox = await drawer.boundingBox();
    if (!drawerBox || drawerBox.x < 0 || drawerBox.x + drawerBox.width > 376) {
      throw new Error(`Mobile drawer exceeds viewport: ${JSON.stringify(drawerBox)}`);
    }
    const mobileNavigation = mobilePage.locator('nav[aria-label="Mobile workspace navigation"]');
    await mobileNavigation.waitFor();
    const mobileNavigationLabels = (await mobileNavigation.locator("button").allTextContents()).map((label) => label.trim());
    if (mobileNavigationLabels.join("|") !== "Overview|Cases|Evidence|Releases|Workspace") {
      throw new Error(`Mobile navigation mismatch: ${JSON.stringify(mobileNavigationLabels)}`);
    }
    await mobilePage.screenshot({ path: screenshotPath, fullPage: false });
    await mobileNavigation.getByRole("button", { name: "Cases" }).click();
    await mobilePage.waitForURL(`${frontend}/cases`, { waitUntil: "networkidle" });
    await mobilePage.waitForTimeout(350);
    const afterNavigation = await assertNoHorizontalOverflow(mobilePage, "mobile cases workspace");
    const drawerCountAfterNavigation = await mobilePage.locator('[role="dialog"]').count();
    if (drawerCountAfterNavigation !== 0) throw new Error("Mobile navigation drawer did not close after navigation.");
    await mobileContext.close();

    console.log(JSON.stringify({
      status: "passed",
      desktop,
      mobileBeforeOpen: beforeOpen,
      mobileAfterNavigation: afterNavigation,
      drawer: { x: drawerBox.x, width: drawerBox.width },
      mobileNavigationLabels,
    }));
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(JSON.stringify({ status: "failed", message: error instanceof Error ? error.message : String(error) }));
  process.exit(1);
});
