import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

// Visual studies built from physical parts, in local coordinates facing +Z.
export function appliance(kind: string) {
  const root = new T.Group()
  const surface = (color: number, metalness = 0, roughness = 0.32) =>
    new T.MeshStandardMaterial({ color, metalness, roughness })
  const steel = surface(0xb6c1d0, 0.81, 0.33),
    chrome = surface(0xe1e7f1, 0.95, 0.14)
  const white = surface(0xf1f4fc, 0.21),
    dark = surface(0x131821, 0.44, 0.23)
  const black = surface(0x07090f, 0.2, 0.31),
    glass = surface(0x14202e, 0.63, 0.1)
  const shell = ['washer', 'heater', 'ac'].includes(kind)
    ? white
    : kind === 'fryer' || kind === 'twin'
      ? dark
      : kind === 'tv'
        ? black
        : steel
  const original = shell.color.clone(),
    metalness = shell.metalness
  function setFinish(hex?: string | null) {
    shell.color.copy(original)
    shell.metalness = metalness
    if (hex && /^#[0-9a-f]{6}$/i.test(hex)) {
      shell.color.set(hex)
      shell.metalness = kind === 'coffee' ? 0.26 : 0.42
    }
  }
  const led = new T.MeshBasicMaterial({ color: 0x8ddfff })
  const part = (geo: T.BufferGeometry, m: T.Material, x: number, y: number, z: number) => {
    const mesh = new T.Mesh(geo, m)
    mesh.position.set(x, y, z)
    root.add(mesh)
    return mesh
  }
  const box = (x: number, y: number, z: number, w: number, h: number, d: number, m: T.Material, r = 0.025) =>
    part(new RoundedBoxGeometry(w, h, d, 3, r), m, x, y, z)
  const cylinder = (x: number, y: number, z: number, r: number, h: number, m: T.Material, front = false) => {
    const p = part(new T.CylinderGeometry(r, r, h, 64), m, x, y, z)
    if (front) p.rotation.x = Math.PI / 2
    return p
  }
  const ring = (x: number, y: number, z: number, r: number, t: number, m: T.Material) =>
    part(new T.TorusGeometry(r, t, 12, 72), m, x, y, z)
  const knob = (x: number, y: number, z: number, r: number) => {
    cylinder(x, y, z, r, 0.07, black, true)
    cylinder(x, y, z + 0.035, r * 0.92, 0.075, chrome, true)
    cylinder(x, y, z + 0.074, r * 0.83, 0.006, steel, true)
    box(x, y + r * 0.56, z + 0.08, 0.009, r * 0.45, 0.008, dark)
  }
  const display = (x: number, y: number, z: number, w: number, h: number) => {
    box(x, y, z, w, h, 0.026, black)
    for (let i = 0; i < 5; i++) box(x + (i - 2) * w * 0.125, y, z + 0.016, w * 0.06, h * 0.1, 0.005, led)
  }
  if (kind === 'fridge') {
    box(0, 0, -0.04, 1.25, 2.38, 0.88, steel, 0.05)
    box(0, 0, 0.405, 1.24, 2.35, 0.05, black)
    for (const sign of [-1, 1]) {
      box(0.313 * sign, 0.51, 0.48, 0.616, 1.35, 0.115, steel, 0.035)
      box(0.064 * sign, 0.51, 0.61, 0.036, 1.06, 0.048, chrome)
      for (const y of [0.03, 0.99]) box(0.064 * sign, y, 0.56, 0.035, 0.046, 0.105, steel)
    }
    for (const y of [-0.404, -0.93]) {
      box(0, y, 0.48, 1.24, 0.506, 0.12, steel)
      box(0, y + 0.15, 0.597, 1.04, 0.04, 0.049, chrome)
      for (const x of [-0.47, 0.47]) box(x, y + 0.15, 0.56, 0.04, 0.04, 0.09, steel)
    }
    box(-0.32, 0.26, 0.548, 0.31, 0.44, 0.027, black)
    box(-0.32, 0.25, 0.57, 0.24, 0.31, 0.03, glass)
    cylinder(-0.32, 0.358, 0.61, 0.035, 0.097, chrome)
    display(-0.32, 0.46, 0.57, 0.27, 0.063)
    box(0, -1.197, 0, 1.1, 0.05, 0.86, dark)
  } else if (kind === 'washer') {
    box(0, 0, 0, 1.5, 1.91, 1.42, white, 0.047)
    box(0, 0.79, 0.711, 1.48, 0.29, 0.04, white)
    box(-0.46, 0.78, 0.738, 0.46, 0.19, 0.021, steel)
    box(-0.46, 0.77, 0.753, 0.43, 0.155, 0.036, white)
    box(-0.46, 0.82, 0.776, 0.34, 0.04, 0.008, dark)
    knob(0.03, 0.79, 0.75, 0.108)
    display(0.467, 0.784, 0.745, 0.44, 0.19)
    for (const sign of [-1, 1])
      for (let i = 0; i < 4; i++) box(sign * 0.75, 0, -0.5 + i * 0.31, 0.012, 1.45, 0.06, white)
    cylinder(0, -0.06, 0.74, 0.6, 0.08, dark, true)
    ring(0, -0.06, 0.8, 0.557, 0.046, chrome)
    cylinder(0, -0.06, 0.81, 0.52, 0.07, black, true)
    ring(0, -0.06, 0.85, 0.423, 0.016, steel)
    const lens = part(new T.SphereGeometry(0.415, 64, 36), glass, 0, -0.06, 0.848)
    lens.scale.z = 0.23
    box(0.507, -0.737, 0.716, 0.24, 0.22, 0.012, steel)
    box(0.507, -0.737, 0.725, 0.226, 0.21, 0.012, white)
    box(0, -0.96, 0, 1.4, 0.048, 1.3, black)
  } else if (kind === 'coffee') {
    box(0, -0.59, 0, 1.3, 0.15, 1.12, steel, 0.04)
    box(0, -0.5, 0.19, 1.22, 0.04, 0.65, dark)
    for (let i = -10; i <= 10; i++) box(i * 0.055, -0.474, 0.2, 0.025, 0.01, 0.55, chrome)
    box(0, -0.06, -0.25, 1.28, 1.07, 0.56, steel, 0.06)
    box(0, 0.43, 0, 1.32, 0.37, 1.12, steel, 0.06)
    box(0, 0.43, 0.56, 1.22, 0.3, 0.04, steel)
    knob(0, 0.43, 0.586, 0.117)
    for (const x of [-0.48, -0.31, 0.31, 0.48]) knob(x, 0.43, 0.567, 0.046)
    cylinder(-0.1, 0.655, -0.07, 0.34, 0.13, black)
    cylinder(-0.1, 0.776, -0.07, 0.386, 0.14, glass)
    cylinder(-0.1, 0.856, -0.07, 0.408, 0.03, dark)
    cylinder(-0.09, 0.16, 0.31, 0.215, 0.19, chrome)
    cylinder(-0.09, 0.04, 0.31, 0.167, 0.09, dark)
    cylinder(-0.09, -0.036, 0.31, 0.055, 0.096, steel)
    box(0.155, 0.04, 0.503, 0.61, 0.075, 0.077, black).rotation.y = -0.59
    cylinder(0.48, -0.044, 0.235, 0.031, 0.6, chrome).rotation.z = 0.19
    cylinder(-0.09, -0.342, 0.299, 0.16, 0.253, white)
    cylinder(-0.09, -0.215, 0.299, 0.14, 0.005, surface(0x6f3b22))
    ring(0.064, -0.325, 0.299, 0.079, 0.019, white)
  } else if (kind === 'cooker') {
    box(0, 0, 0, 1.86, 1.7, 1.22, steel, 0.036)
    box(0, -0.08, 0.625, 1.81, 1.15, 0.081, black)
    box(0, -0.11, 0.67, 1.55, 0.82, 0.018, glass)
    for (let i = 0; i < 6; i++) knob(-0.75 + i * 0.3, 0.666, 0.628, 0.083)
    box(0, 0.405, 0.761, 1.69, 0.063, 0.064, chrome)
    for (const x of [-0.78, 0.78]) box(x, 0.405, 0.695, 0.05, 0.057, 0.13, dark)
    for (const [x, z] of [
      [-0.56, 0.3],
      [-0.56, -0.29],
      [0, 0],
      [0.56, 0.3],
      [0.56, -0.29],
    ] as const) {
      cylinder(x, 0.885, z, 0.165, 0.069, dark)
      for (let i = 0; i < 2; i++) box(x, 0.937, z, 0.48, 0.028, 0.032, black).rotation.y = (i * Math.PI) / 2
    }
    for (const x of [-0.76, 0.76]) for (const z of [-0.45, 0.45]) cylinder(x, -0.9, z, 0.059, 0.117, dark)
  } else if (kind === 'ac') {
    box(0, 0, 0, 2.4, 0.78, 0.59, white, 0.097)
    box(0, -0.27, 0.261, 2.16, 0.153, 0.06, dark)
    box(0, -0.271, 0.318, 2.12, 0.033, 0.13, white).rotation.x = 0.36
    box(0, 0.067, 0.278, 2.37, 0.544, 0.061, white, 0.03)
    for (let i = 0; i < 7; i++) box(0, 0.39, -0.21 + 0.045 * i, 2.14, 0.006, 0.02, steel)
    box(0.94, -0.11, 0.314, 0.07, 0.013, 0.007, led)
  } else if (kind === 'tv') {
    box(0, 0, 0, 2.6, 1.5, 0.084, black)
    box(0, -0.1, -0.067, 1.66, 0.95, 0.14, dark)
    const screen = box(0, 0.006, 0.045, 2.56, 1.435, 0.018, glass)
    const canvas = document.createElement('canvas')
    canvas.width = 800
    canvas.height = 460
    const ctx = canvas.getContext('2d')!
    const sky = ctx.createLinearGradient(0, 0, 0, 430)
    sky.addColorStop(0, '#082375')
    sky.addColorStop(0.64, '#56cafa')
    sky.addColorStop(1, '#ffb49d')
    ctx.fillStyle = sky
    ctx.fillRect(0, 0, 800, 460)
    ctx.fillStyle = '#fff4c5'
    ctx.beginPath()
    ctx.arc(495, 213, 53, 0, Math.PI * 2)
    ctx.fill()
    for (let j = 0; j < 5; j++) {
      ctx.fillStyle = ['#9caada', '#627dcb', '#4755a7', '#282e77', '#141d49'][j]!
      ctx.beginPath()
      ctx.moveTo(0, 460)
      for (let x = 0; x <= 800; x++)
        ctx.lineTo(x, 225 + j * 44 + Math.cos(x / 108 + j) * 52 + Math.sin(x / 55 + j) * 17)
      ctx.lineTo(800, 460)
      ctx.fill()
    }
    const map = new T.CanvasTexture(canvas)
    map.colorSpace = T.SRGBColorSpace
    screen.material = new T.MeshBasicMaterial({ map })
    for (const x of [-0.88, 0.88])
      for (const z of [-1, 1]) box(x, -0.81, z * 0.095, 0.049, 0.046, 0.31, dark).rotation.x = 0.58 * z
  } else if (kind === 'microwave') {
    box(0, 0, 0, 2, 1.14, 1.23, steel, 0.045)
    box(-0.21, 0, 0.63, 1.55, 1.09, 0.064, black)
    box(-0.252, 0, 0.666, 1.16, 0.783, 0.026, glass)
    box(0.48, 0, 0.746, 0.05, 0.84, 0.066, chrome)
    for (const y of [-0.38, 0.38]) box(0.48, y, 0.68, 0.05, 0.04, 0.126, steel)
    display(0.781, 0.36, 0.633, 0.33, 0.172)
    for (const x of [0.69, 0.77, 0.85])
      for (let j = 0; j < 4; j++) box(x, 0.16 - j * 0.092, 0.632, 0.055, 0.035, 0.027, dark)
    knob(0.78, -0.339, 0.63, 0.12)
  } else if (kind === 'twin') {
    box(0, 0, 0, 2.15, 1.65, 1.48, dark, 0.16)
    box(0, 0.37, 0, 2.16, 0.035, 1.49, chrome)
    knob(0, 0.55, 0.76, 0.14)
    for (const sign of [-1, 1]) {
      const x = sign * 0.52
      display(x, 0.55, 0.75, 0.52, 0.16)
      box(x, -0.22, 0.74, 1, 1, 0.08, black, 0.04)
      box(x, -0.18, 0.903, 0.155, 0.67, 0.25, chrome, 0.06)
    }
  } else if (kind === 'blender') {
    const ivory = surface(0xf3e5cd, 0.14)
    const jug = new T.MeshPhysicalMaterial({
      color: 0xd4e8eb,
      transparent: true,
      opacity: 0.35,
      roughness: 0.05,
      side: T.DoubleSide,
    })
    cylinder(0, -0.96, 0, 0.52, 0.06, chrome)
    part(new T.CylinderGeometry(0.38, 0.52, 0.7, 64), ivory, 0, -0.59, 0)
    knob(0, -0.57, 0.457, 0.145)
    cylinder(0, -0.19, 0, 0.366, 0.13, chrome)
    part(new T.CylinderGeometry(0.48, 0.345, 1.16, 24), jug, 0, 0.43, 0)
    cylinder(0, 1.02, 0, 0.5, 0.08, ivory)
    cylinder(0, 1.09, 0, 0.17, 0.08, chrome)
    cylinder(0, 0, 0, 0.055, 0.25, steel)
    for (const h of [0.02, 0.06]) box(0, h, 0, 0.53, 0.022, 0.068, chrome).rotation.y = h * 39
    for (const y of [0.21, 0.88]) box(0.55, y, 0, 0.34, 0.07, 0.11, jug)
    box(0.72, 0.54, 0, 0.08, 0.74, 0.11, jug)
  } else if (kind === 'vacuum') {
    box(-0.55, -0.57, 0, 1.1, 0.86, 1.1, dark, 0.26)
    box(-0.55, -0.34, 0, 1.07, 0.48, 1.09, steel, 0.21)
    for (const z of [-0.54, 0.54]) cylinder(-0.73, -0.74, z, 0.33, 0.12, black, true)
    const hose = new T.CatmullRomCurve3([
      new T.Vector3(-0.44, -0.13, 0),
      new T.Vector3(-0.64, 0.84, 0),
      new T.Vector3(0.12, 1.13, 0),
      new T.Vector3(0.68, 0.68, 0),
    ])
    part(new T.TubeGeometry(hose, 64, 0.056, 12, false), black, 0, 0, 0)
    cylinder(0.68, -0.12, 0, 0.044, 1.64, chrome)
    box(0.68, -0.99, 0, 0.84, 0.15, 0.45, black)
  } else if (kind === 'fryer') {
    box(0, 0, 0, 1.56, 1.64, 1.55, dark, 0.225)
    box(0, 0.532, 0, 1.58, 0.038, 1.565, steel)
    display(0, 0.31, 0.77, 1.24, 0.34)
    box(0, -0.323, 0.753, 1.416, 0.833, 0.134, black, 0.08)
    box(0, -0.172, 0.894, 0.224, 0.159, 0.24, steel)
    box(0, -0.386, 1.019, 0.206, 0.641, 0.134, dark, 0.05)
  } else {
    cylinder(0, 0, 0, 0.657, 1.82, white)
    for (const sign of [-1, 1]) {
      cylinder(0, sign * 0.908, 0, 0.653, 0.045, steel)
      cylinder(0.17 * sign, -1, 0, 0.072, 0.162, sign === 1 ? surface(0xff5544) : surface(0x2457ed))
    }
    cylinder(0, 0.565, 0.66, 0.177, 0.064, chrome, true)
    cylinder(0, 0.565, 0.699, 0.151, 0.01, white, true)
    box(0.032, 0.592, 0.708, 0.013, 0.126, 0.01, dark).rotation.z = -0.72
    knob(0, -0.69, 0.67, 0.081)
  }
  const bounds = new T.Box3().setFromObject(root)
  const size = bounds.getSize(new T.Vector3())
  root.position.sub(bounds.getCenter(new T.Vector3()))
  const model = new T.Group()
  model.add(root)
  model.scale.setScalar(2.32 / Math.max(size.x, size.y, size.z))
  return { model, setFinish }
}
