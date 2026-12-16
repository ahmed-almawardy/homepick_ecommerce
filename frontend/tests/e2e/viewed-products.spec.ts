import { expect, test } from '@playwright/test'

const slug = 'nova-stainless-gas-cooker-5-burner'
const cardSelector = `.product-card:has(.product-card-media[href$="/${slug}"])`

test('only opened products are marked on return, across variants, pages and reloads', async ({ page }) => {
  await page.goto('/en')
  const card = page.locator(cardSelector)
  await card.locator('.product-card-media').hover()
  await expect(page.locator('.seen-before')).toHaveCount(0)
  await card.locator('.save-btn').click()
  await card.locator('.product-card-media').click()
  await expect(page.locator('.market-main-image')).toBeVisible()
  await expect(page.locator('.seen-before')).toHaveCount(0)
  await page.locator('.market-variant-option').nth(1).click()
  await expect(page).toHaveURL(/variant=/)
  await expect(page.locator('.seen-before')).toHaveCount(0)
  await page.goBack()
  await expect(card.locator('.seen-before')).toHaveText('Seen before')
  await expect(page.locator('.seen-before')).toHaveCount(1)
  await page.reload()
  await expect(card.locator('.seen-before')).toBeVisible()
  await page.goto('/en/saved')
  await expect(card.locator('.seen-before')).toBeVisible()
  await page.goto('/en/products/' + slug)
  await expect(page.locator('.market-media-stage .seen-before')).toHaveText('Seen before')
})

test('a second tab updates the Arabic catalog and leaves photo controls accessible', async ({ page, context }) => {
  await page.setViewportSize({ width: 360, height: 760 })
  await page.goto('/ar/products')
  const card = page.locator(cardSelector)
  await card.locator('.product-name').scrollIntoViewIfNeeded()
  await expect(card.locator('.seen-before')).toHaveCount(0)
  const other = await context.newPage()
  await other.goto('/en/products/' + slug)
  const label = card.locator('.seen-before')
  await expect(label).toHaveText('شاهدته من قبل')
  const badge = (await label.boundingBox())!
  const photo = (await card.locator('.product-card-media').boundingBox())!
  expect(badge.x - photo.x).toBeLessThan(16)
  expect(badge.y - photo.y).toBeLessThan(16)
  for (const selector of ['.save-btn', '.product-badge']) {
    const button = (await card.locator(selector).boundingBox())!
    expect(badge.x + badge.width <= button.x || badge.y + badge.height <= button.y).toBeTruthy()
  }
  await card.locator('.save-btn').click()
  await expect(card.locator('.save-btn')).toHaveAttribute('aria-pressed', 'true')
  await other.evaluate(() => localStorage.clear())
  await expect(label).toHaveCount(0)
})
