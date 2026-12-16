export interface PhotoBox {
  left: number
  top: number
  width: number
  height: number
}

const clamp = (value: number, max: number) => Math.min(Math.max(0, value), Math.max(0, max))

/** Map a cursor in viewport coordinates to the original photo, ignoring object-fit letterboxing.
 * The lens and magnified crop share one scale, including at the four image edges. */
export function photoZoom(
  frame: PhotoBox,
  stage: PhotoBox,
  layout: PhotoBox,
  photo: { width: number; height: number },
  cursor: { x: number; y: number },
  viewport: { width: number; height: number },
  rtl: boolean,
) {
  if (!photo.width || !photo.height || !frame.width || !frame.height || viewport.width <= 760) return null
  const gap = 14
  const edge = rtl ? stage.left - gap : stage.left + stage.width + gap
  const width = rtl
    ? edge - Math.max(12, layout.left)
    : Math.min(viewport.width - 12, layout.left + layout.width) - edge
  const height = Math.min(viewport.height - 32, Math.max(395, stage.height * 1.32))
  if (width < 245 || height < 210) return null
  const panel = {
    left: rtl ? edge - width : edge,
    top: 16 + clamp(stage.top - 16, viewport.height - height - 32),
    width,
    height,
  }
  const fit = Math.min(frame.width / photo.width, frame.height / photo.height)
  const w = photo.width * fit,
    h = photo.height * fit
  const dx = (frame.width - w) / 2,
    dy = (frame.height - h) / 2
  const scale = Math.max(3.05, width / w, height / h)
  const lensWidth = width / scale,
    lensHeight = height / scale
  const x = clamp(cursor.x - frame.left - dx - lensWidth / 2, w - lensWidth)
  const y = clamp(cursor.y - frame.top - dy - lensHeight / 2, h - lensHeight)
  return {
    panel,
    lens: { left: dx + x, top: dy + y, width: lensWidth, height: lensHeight },
    expanded: { left: -x * scale, top: -y * scale, width: w * scale, height: h * scale },
  }
}
