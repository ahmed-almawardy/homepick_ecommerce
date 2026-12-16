import * as T from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { appliance } from './appliances'

export function stage(target: HTMLDivElement, kind: string) {
  const renderer = new T.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' })
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio))
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.05
  target.appendChild(renderer.domElement)
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(34, 1, 0.1, 50)
  const env = new T.PMREMGenerator(renderer)
  const room = new RoomEnvironment()
  const texture = env.fromScene(room, 0.04)
  scene.environment = texture.texture
  env.dispose()
  room.dispose()
  const key = new T.DirectionalLight(0xfff9f2, 2)
  key.position.set(4, 6, 5)
  const rim = new T.DirectionalLight(0xc9ddff, 2.6)
  rim.position.set(-5, 4, -3)
  const { model, setFinish } = appliance(kind)
  scene.add(key, rim, model)
  const controls = new OrbitControls(camera, renderer.domElement)
  controls.enablePan = false
  controls.minDistance = 2.7
  controls.maxDistance = 11
  controls.maxPolarAngle = Math.PI * 0.64
  const draw = () => renderer.render(scene, camera)
  function rotate(y: number) {
    model.rotation.y += y
    draw()
  }
  function reset() {
    model.rotation.y = 0
    camera.position.set(2.35, 1.08, 4.8).multiplyScalar(Math.max(1, 1 / camera.aspect))
    controls.update()
    draw()
  }
  function size() {
    const { clientWidth: w, clientHeight: h } = target
    if (!w || !h) return
    renderer.setSize(w, h)
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    draw()
  }
  size()
  reset()
  const observer = new ResizeObserver(size)
  observer.observe(target)
  controls.addEventListener('change', draw)
  return {
    finish(hex?: string | null) {
      setFinish(hex)
      draw()
    },
    rotate,
    reset,
    dispose() {
      observer.disconnect()
      controls.removeEventListener('change', draw)
      controls.dispose()
      model.traverse((child) => {
        if (child instanceof T.Mesh) {
          child.geometry.dispose()
          child.material.map?.dispose()
          child.material.dispose()
        }
      })
      texture.dispose()
      renderer.dispose()
      renderer.domElement.remove()
    },
  }
}
