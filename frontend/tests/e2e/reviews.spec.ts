import { expect, test } from '@playwright/test'

const product = '/products/nova-forma-espresso-machine'
test('guest reviews are read-only, filterable and reflect the current option', async ({ page }) => {
  await page.goto('/en' + product)
  await expect(page.locator('.review-feed .customer-review')).toHaveCount(5)
  await expect(page.locator('.product-review-line')).toContainText('4.6')
  await expect(page.locator('.review-form,.write-review')).toHaveCount(0)
  await page.locator('.review-filters button').last().click()
  await expect(page.locator('.customer-review')).toHaveCount(2)
  await expect(page.locator('.customer-review').first()).toContainText('Burnt orange')
  await page.locator('.market-variant-option').nth(2).click()
  await expect(page.locator('.customer-review')).toHaveCount(1)
  await expect(page.locator('.customer-review')).toContainText('Vanilla cream')
  await expect(page.locator('.option-score')).toContainText('5.0')
  await page.locator('.review-filters button').first().click()
  await expect(page.locator('.customer-review')).toHaveCount(5)
})
test('each share button copies the right variant without changing the selection', async ({
  page,
  context,
}) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await page.goto('/en' + product + '?source=private')
  await expect(page.locator('.variant-frame .share-icon')).toHaveCount(3)
  await page.locator('.variant-frame .share-icon').nth(1).click()
  await expect(page.locator('.share-dialog')).toContainText('Sage green')
  await page.locator('.copy-link').click()
  await expect(page.locator('.copy-link')).toHaveText('Link copied')
  const url = await page.evaluate(() => navigator.clipboard.readText())
  expect(url).toBe(new URL('/en' + product + '?variant=demo-NH-COFFEE-9-2', page.url()).href)
  await page.keyboard.press('Escape')
  await expect(page.locator('.market-variant-option.selected')).toContainText('Burnt orange')
  await page.goto(url)
  await expect(page.locator('.market-variant-option.selected')).toContainText('Sage green')
  await expect(page.locator('.market-main-image')).toHaveAttribute('src', /espresso-sage/)
})
test('Arabic and base product sharing work on narrow screens', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 })
  await page.goto('/ar' + product)
  await page.locator('.variant-frame .share-icon').last().click()
  await expect(page.locator('.share-dialog input')).toHaveValue(
    /\/ar\/products\/.+\?variant=demo-NH-COFFEE-9-3$/,
  )
  await page.keyboard.press('Escape')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  await page.goto('/en/products/nova-inverter-air-conditioner-1-5hp')
  await expect(page.locator('.customer-review')).toHaveCount(2)
  await page.locator('.product-review-line .share-icon').click()
  await expect(page.locator('.share-dialog input')).toHaveValue(/nova-inverter-air-conditioner-1-5hp$/)
})
