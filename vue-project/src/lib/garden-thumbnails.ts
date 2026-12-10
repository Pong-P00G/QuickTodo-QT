/**
 * Renders garden GLB models to static PNG data URLs for card previews.
 *
 * A single offscreen WebGL renderer is reused and jobs are queued one at a
 * time, so a catalog grid never exhausts the browser's WebGL context budget.
 */
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'

import { resolveMediaUrl } from './http'

const WIDTH = 480
const HEIGHT = 360
const FIT_PADDING = 1.12
const viewDirection = new THREE.Vector3(0.62, 0.42, 0.78).normalize()
const UP = new THREE.Vector3(0, 1, 0)

let renderer: THREE.WebGLRenderer | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
const loader = new GLTFLoader()
const cache = new Map<string, Promise<string>>()
let queue: Promise<unknown> = Promise.resolve()

function disposeObject(object: THREE.Object3D) {
  object.traverse((node) => {
    const mesh = node as THREE.Mesh
    if (!mesh.isMesh) return
    mesh.geometry.dispose()
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
    for (const material of materials) {
      for (const value of Object.values(material)) {
        if (value instanceof THREE.Texture) value.dispose()
      }
      material.dispose()
    }
  })
}

function ensureRenderer() {
  if (renderer && scene && camera) return
  renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,
    preserveDrawingBuffer: true,
    powerPreference: 'low-power',
  })
  renderer.setPixelRatio(1)
  renderer.setSize(WIDTH, HEIGHT, false)
  renderer.outputColorSpace = THREE.SRGBColorSpace
  renderer.toneMapping = THREE.NeutralToneMapping
  renderer.toneMappingExposure = 1.15
  renderer.setClearColor(0x000000, 0)

  scene = new THREE.Scene()
  // Matches the viewer rig so Browse cards and the inspector show the same
  // lighting, with a lime rim to lift the silhouette off the transparent PNG.
  scene.add(new THREE.HemisphereLight(0xeef4e3, 0x24352a, 1.0))
  const key = new THREE.DirectionalLight(0xfff2dd, 2.9)
  key.position.set(4, 7, 5)
  scene.add(key)
  const fill = new THREE.DirectionalLight(0xb9d7f2, 0.6)
  fill.position.set(-5, 3, -4)
  scene.add(fill)
  const rim = new THREE.DirectionalLight(0xd6f36a, 1.6)
  rim.position.set(-2.5, 4.5, -6)
  scene.add(rim)

  camera = new THREE.PerspectiveCamera(32, WIDTH / HEIGHT, 0.1, 100)
}

/** Tightest camera distance that keeps every box corner inside the frustum. */
function fitDistance(bounds: THREE.Box3, lens: THREE.PerspectiveCamera): number {
  const half = bounds.getSize(new THREE.Vector3()).multiplyScalar(0.5)
  const right = new THREE.Vector3().crossVectors(viewDirection, UP)
  if (right.lengthSq() < 1e-6) right.set(1, 0, 0)
  right.normalize()
  const up = new THREE.Vector3().crossVectors(right, viewDirection).normalize()
  const vTan = Math.tan(THREE.MathUtils.degToRad(lens.fov) / 2)
  const hTan = vTan * Math.max(lens.aspect, 0.25)
  const corner = new THREE.Vector3()
  let distance = 0
  for (const sx of [-1, 1]) {
    for (const sy of [-1, 1]) {
      for (const sz of [-1, 1]) {
        corner.set(half.x * sx, half.y * sy, half.z * sz)
        const alongView = corner.dot(viewDirection)
        distance = Math.max(
          distance,
          alongView + Math.abs(corner.dot(right)) / hTan,
          alongView + Math.abs(corner.dot(up)) / vTan,
        )
      }
    }
  }
  return distance * FIT_PADDING
}

async function renderOnce(src: string): Promise<string> {
  let model: THREE.Object3D | null = null
  try {
    ensureRenderer()
    const gltf = await loader.loadAsync(resolveMediaUrl(src))
    model = gltf.scene
    // Voxel quads are single-sided with mixed winding; without DoubleSide the
    // card thumbnails show holes through the model.
    model.traverse((node) => {
      const mesh = node as THREE.Mesh
      if (!mesh.isMesh) return
      for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
        material.side = THREE.DoubleSide
        material.needsUpdate = true
      }
    })
    model.updateMatrixWorld(true)

    const original = new THREE.Box3().setFromObject(model)
    const size = original.getSize(new THREE.Vector3())
    const maxDimension = Math.max(size.x, size.y, size.z) || 1
    model.scale.setScalar(2.8 / maxDimension)
    model.updateMatrixWorld(true)

    const scaled = new THREE.Box3().setFromObject(model)
    const center = scaled.getCenter(new THREE.Vector3())
    model.position.set(-center.x, -scaled.min.y, -center.z)
    model.updateMatrixWorld(true)

    const bounds = new THREE.Box3().setFromObject(model)
    scene!.add(model)

    const target = bounds.getCenter(new THREE.Vector3())
    const distance = fitDistance(bounds, camera!)
    camera!.position.copy(target).addScaledVector(viewDirection, distance)
    camera!.near = Math.max(distance / 200, 0.01)
    camera!.far = distance * 25
    camera!.lookAt(target)
    camera!.updateProjectionMatrix()

    renderer!.render(scene!, camera!)
    return renderer!.domElement.toDataURL('image/png')
  } catch {
    return ''
  } finally {
    if (model && scene) {
      scene.remove(model)
      disposeObject(model)
    }
  }
}

/** Resolve to a cached PNG data URL for a model, or '' when it cannot load. */
export function gardenModelThumbnail(src: string): Promise<string> {
  if (!src) return Promise.resolve('')
  const cached = cache.get(src)
  if (cached) return cached

  const job = queue.then(() => renderOnce(src))
  queue = job.catch(() => undefined)
  const promise = job.catch(() => '')
  cache.set(src, promise)
  return promise
}
