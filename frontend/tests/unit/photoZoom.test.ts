import { describe, expect, it } from 'vitest'
import { photoZoom } from '../../app/utils/photoZoom'
const layout = { left: 60, top: 180, width: 1200, height: 800 }
const stage = { left: 60, top: 180, width: 445, height: 450 }
const frame = { left: 85, top: 218, width: 395, height: 350 }
const screen = { width: 1320, height: 850 }
const photo = { width: 1800, height: 1400 }
describe('Photo magnifier', () => {
  it('tracks the center of a landscape photo, regardless of horizontal and vertical letterboxing', () => {
    for (const size of [photo, { width: 650, height: 1700 }]) {
      const result = photoZoom(frame, stage, layout, size, { x: 282.5, y: 393 }, screen, false)!
      expect(result.lens.left + result.lens.width / 2).toBeCloseTo(frame.width / 2)
      expect(result.lens.top + result.lens.height / 2).toBeCloseTo(frame.height / 2)
      expect(result.expanded.left + result.expanded.width / 2).toBeCloseTo(result.panel.width / 2)
      expect(result.expanded.top + result.expanded.height / 2).toBeCloseTo(result.panel.height / 2)
    }
  })
  it('keeps the zoomed image inside the panel at every edge', () => {
    for (const x of [85, 480])
      for (const y of [218, 568]) {
        const { expanded, panel, lens } = photoZoom(frame, stage, layout, photo, { x, y }, screen, false)!
        expect(expanded.left).toBeLessThanOrEqual(0)
        expect(expanded.top).toBeLessThanOrEqual(0)
        expect(expanded.width + expanded.left).toBeGreaterThanOrEqual(panel.width - 0.01)
        expect(expanded.height + expanded.top).toBeGreaterThanOrEqual(panel.height - 0.01)
        expect(lens.left).toBeGreaterThanOrEqual(0)
        expect(lens.top).toBeGreaterThanOrEqual(0)
        expect(lens.top + lens.height).toBeLessThanOrEqual(frame.height + 0.01)
      }
  })
  it('places the panel to the left for RTL, and skips a phone or an unloaded image', () => {
    const cursor = { x: 1000, y: 360 }
    const rtl = photoZoom(
      { ...frame, left: 840 },
      { ...stage, left: 815 },
      layout,
      photo,
      cursor,
      screen,
      true,
    )!
    expect(rtl.panel.left + rtl.panel.width).toBeLessThan(815)
    expect(photoZoom(frame, stage, layout, photo, cursor, { width: 390, height: 780 }, false)).toBeNull()
    expect(photoZoom(frame, stage, layout, { width: 0, height: 0 }, cursor, screen, false)).toBeNull()
  })
})
