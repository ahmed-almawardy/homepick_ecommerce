import { expect, test } from '@playwright/test'

test.describe('NOVA HOME shopping flows', () => {
  test('adds a featured product to the cart and persists it after navigation', async ({ page }) => {
    await page.goto('/')
    const addButton = page.getByRole('button', { name: /add to cart/i }).first()
    await expect(addButton).toBeVisible()
    await addButton.click()
    await page.goto('/cart')
    await expect(page.getByRole('heading', { name: 'Your shopping cart' })).toBeVisible()
    await expect(page.getByText('Inverter Air Conditioner 1.5 HP')).toBeVisible()
    await expect(page.getByRole('link', { name: /continue to checkout/i })).toBeVisible()
  })


  test('animates add-to-cart and lets shoppers increase, decrease and remove from the product card', async ({ page }) => {
    await page.goto('/en')
    const card = page.locator('.product-card').filter({ hasText: 'Inverter Air Conditioner 1.5 HP' }).first()
    await expect(card).toBeVisible()
    await card.getByRole('button', { name: /add to cart/i }).click()
    await expect(card.locator('.cart-added-indicator')).toBeVisible()
    await expect(card.locator('.card-cart-state')).toBeVisible()
    await expect(card.locator('.card-cart-state output')).toHaveText('1')

    await card.getByRole('button', { name: 'Increase quantity' }).click()
    await expect(card.locator('.card-cart-state output')).toHaveText('2')
    await card.getByRole('button', { name: 'Decrease quantity' }).click()
    await expect(card.locator('.card-cart-state output')).toHaveText('1')
    await card.getByRole('button', { name: 'Remove from cart' }).click()
    await expect(card.getByRole('button', { name: /add to cart/i })).toBeVisible()
    await expect(card.locator('.product-card-cart-badge')).toHaveCount(0)
  })

  test('confirms product-detail add-to-cart and exposes the selected variant controls on its product card', async ({ page }) => {
    await page.goto('/en/products/nova-stainless-gas-cooker-5-burner')
    await page.getByRole('button', { name: /add to cart/i }).click()
    await expect(page.getByRole('button', { name: /added to cart/i })).toBeVisible()

    await page.goto('/en/products')
    const cookerCard = page.locator('.product-card').filter({ hasText: 'Stainless Gas Cooker 5 Burners' }).first()
    await expect(cookerCard.locator('.card-variant-cart-line')).toBeVisible()
    await expect(cookerCard.locator('.card-variant-cart-line output')).toHaveText('1')
    await cookerCard.getByRole('button', { name: 'Increase quantity' }).click()
    await expect(cookerCard.locator('.card-variant-cart-line output')).toHaveText('2')
    await cookerCard.getByRole('button', { name: 'Remove from cart' }).click()
    await expect(cookerCard.locator('.card-variant-cart-line')).toHaveCount(0)
    await expect(cookerCard.getByRole('link', { name: 'Choose options' })).toBeVisible()
  })

  test('filters the fallback catalog using the product search', async ({ page }) => {
    await page.goto('/')
    await page.getByRole('searchbox', { name: 'Search products' }).fill('air conditioner')
    await page.getByRole('searchbox', { name: 'Search products' }).press('Enter')
    await expect(page).toHaveURL(/\/products\?q=air/)
    await expect(page.getByRole('heading', { name: /search: air conditioner/i })).toBeVisible()
    await expect(page.getByText('Inverter Air Conditioner 1.5 HP')).toBeVisible()
  })
})
