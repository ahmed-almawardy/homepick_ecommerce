import { expect, test } from '@playwright/test'
const path = '/products/nova-forma-espresso-machine'
test('each row pages independently and links to a different product', async ({ page }) => {
  await page.goto('/en' + path)
  const top = page.locator('[data-row="related"]')
  const bottom = page.locator('[data-row="alsoViewed"]')
  await expect(top.locator('h2')).toHaveText("Related to items you've viewed")
  await expect(bottom.locator('h2')).toHaveText('Customers who viewed this item also viewed')
  await expect(page.locator('.reco a[href="/en' + path + '"]')).toHaveCount(0)
  const first = await top.locator('.item-link').first().getAttribute('href')
  await top.locator('.next').click()
  await expect(top.locator('.counter')).toContainText('Page 2')
  await expect(bottom.locator('.counter')).toContainText('Page 1')
  await top.locator('.prev').click()
  await expect(top.locator('.item-link').first()).toHaveAttribute('href', first!)
  await bottom.locator('.next').focus()
  await page.keyboard.press('ArrowRight')
  await expect(bottom.locator('.counter')).toContainText('Page 2')
  const target = bottom.locator('.item-link').first()
  const url = await target.getAttribute('href')
  await target.click()
  await expect(page).toHaveURL(url!)
  await expect(page.locator('.reco a[href="' + url + '"]')).toHaveCount(0)
  await expect(top.locator('.counter')).toContainText('Page 1')
})

test('the last category influences related suggestions and history controls persist', async ({ page }) => {
  await page.goto('/en/products/nova-front-load-washing-machine-8kg')
  await expect(page.locator('.reco')).toHaveCount(2)
  await page.goto('/en' + path)
  await expect(page.locator('[data-row="related"] .item-link').first()).toContainText('Washing Machine')
  await page.getByRole('link', { name: 'See more' }).click()
  await expect(page).toHaveURL('/en/history')
  await expect(page.locator('.product-name')).toHaveText([
    'Forma Espresso Machine',
    'Front Load Washing Machine 8 KG',
  ])
  await page.getByRole('button', { name: 'Remove Forma Espresso Machine from history' }).click()
  await expect(page.locator('.product-name')).toHaveCount(1)
  await page.reload()
  await expect(page.locator('.product-name')).toHaveText('Front Load Washing Machine 8 KG')
  page.once('dialog', (d) => d.accept())
  await page.locator('.clear').click()
  await expect(page.locator('.empty-state')).toBeVisible()
  await expect(page.locator('.product-card')).toHaveCount(0)
})
test('mobile Arabic rows support RTL swiping and localized history', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 820 })
  await page.goto('/ar' + path)
  const top = page.locator('[data-row="related"]')
  await expect(top.locator('li')).toHaveCount(2)
  await top.locator('ul').evaluate((el) => {
    for (const [name, x] of [
      ['touchstart', 30],
      ['touchend', 230],
    ] as const) {
      const touch = new Touch({ identifier: 1, target: el, clientX: x, clientY: 30 })
      el.dispatchEvent(new TouchEvent(name, { touches: [touch], changedTouches: [touch] }))
    }
  })
  await expect(top.locator('.counter')).toContainText('صفحة 2')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  await top.locator('.more').click()
  await expect(page).toHaveURL('/ar/history')
  await expect(page.locator('.history h1')).toHaveText('سجل التصفح')
  await expect(page.locator('.product-name')).toHaveText('Forma Espresso Machine')
})
