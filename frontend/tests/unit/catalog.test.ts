import { existsSync, readFileSync } from 'node:fs'
import { describe, it, expect } from 'vitest'
import catalog from '../../app/utils/catalog.json'
import { fallbackProducts, samples } from '../../app/utils/catalog'
import { models } from '../../app/utils/models'
describe('expanded sample catalog', () => {
  it('matches the API fixture when both source trees are installed', () => {
    const backend = '../backend/app/catalog.json'
    if (existsSync(backend)) expect(JSON.parse(readFileSync(backend, 'utf8'))).toEqual(catalog)
  })
  it('includes a viewer and local media for each sample appliance', () => {
    expect(samples.length).toBeGreaterThan(30)
    for (const product of Object.values(fallbackProducts)) {
      expect(models[product.slug]).toBeTruthy()
      for (const image of [product.image_url, ...(product.variants || []).map((v) => v.image_url)])
        expect(existsSync('public' + image)).toBe(true)
    }
  })
})
