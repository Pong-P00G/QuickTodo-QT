<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

import { resolveMediaUrl } from '../../lib/http'

const props = withDefaults(defineProps<{
  src: string
  autoRotate?: boolean
  transparent?: boolean
  height?: number | string
  showLoading?: boolean
}>(), {
  autoRotate: true,
  transparent: true,
  height: 330,
  showLoading: true,
})

const host = ref<HTMLDivElement | null>(null)
const loading = ref(true)
const errorMessage = ref<string | null>(null)
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let renderer: THREE.WebGLRenderer | null = null
let controls: OrbitControls | null = null
let currentModel: THREE.Object3D | null = null
let keyLight: THREE.DirectionalLight | null = null
let shadowFloor: THREE.Mesh | null = null
let resizeObserver: ResizeObserver | null = null
let animationFrame = 0
let requestVersion = 0
let currentBounds: THREE.Box3 | null = null
const loader = new GLTFLoader()
const DEFAULT_VIEW_DIRECTION = new THREE.Vector3(0.62, 0.42, 0.78).normalize()
const viewDirection = DEFAULT_VIEW_DIRECTION.clone()
const UP = new THREE.Vector3(0, 1, 0)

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

/** Smallest camera distance at which every box corner fits the current frustum. */
function fitDistance(bounds: THREE.Box3): number {
  if (!camera) return 4
  const half = bounds.getSize(new THREE.Vector3()).multiplyScalar(0.5)
  const right = new THREE.Vector3().crossVectors(viewDirection, UP)
  if (right.lengthSq() < 1e-6) right.set(1, 0, 0)
  right.normalize()
  const up = new THREE.Vector3().crossVectors(right, viewDirection).normalize()
  const vTan = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2)
  const hTan = vTan * Math.max(camera.aspect, 0.25)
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
  return distance * 1.1
}

/** Point the orbit camera at the model and pull back just far enough to frame it. */
function frameModel(bounds: THREE.Box3, keepDirection: boolean) {
  if (!camera || !controls) return
  const center = bounds.getCenter(new THREE.Vector3())
  if (keepDirection) {
    const current = camera.position.clone().sub(controls.target)
    if (current.lengthSq() > 1e-6) viewDirection.copy(current).normalize()
  }
  const distance = fitDistance(bounds)
  controls.target.copy(center)
  camera.position.copy(center).addScaledVector(viewDirection, distance)
  camera.near = Math.max(distance / 200, 0.01)
  camera.far = distance * 25
  camera.updateProjectionMatrix()
  controls.minDistance = distance * 0.5
  controls.maxDistance = distance * 2.2
  controls.update()
}

/** Stretch the shadow camera and floor to the loaded model's footprint. */
function fitShadow(bounds: THREE.Box3) {
  if (!keyLight || !shadowFloor) return
  const size = bounds.getSize(new THREE.Vector3())
  const center = bounds.getCenter(new THREE.Vector3())
  const radius = Math.max(size.x, size.z) * 0.85 + 0.6
  const shadowCamera = keyLight.shadow.camera
  shadowCamera.left = -radius
  shadowCamera.right = radius
  shadowCamera.top = radius
  shadowCamera.bottom = -radius
  shadowCamera.near = 0.1
  shadowCamera.far = radius * 8
  shadowCamera.updateProjectionMatrix()
  keyLight.position.set(center.x + 4, bounds.min.y + 7, center.z + 5)
  keyLight.target.position.set(center.x, bounds.min.y, center.z)
  keyLight.target.updateMatrixWorld()
  keyLight.updateMatrixWorld()
  shadowFloor.scale.setScalar(radius * 4)
  shadowFloor.position.set(center.x, bounds.min.y + 0.002, center.z)
}

/** Return to the default three-quarter framing for the current model. */
function resetView() {
  viewDirection.copy(DEFAULT_VIEW_DIRECTION)
  if (currentBounds) frameModel(currentBounds, false)
}

function resize() {
  if (!host.value || !renderer || !camera) return
  const width = Math.max(1, host.value.clientWidth)
  const height = Math.max(1, host.value.clientHeight)
  renderer.setSize(width, height, false)
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  if (currentBounds) frameModel(currentBounds, true)
}

async function loadModel(src: string) {
  if (!scene || !src) return
  const version = ++requestVersion
  loading.value = true
  errorMessage.value = null
  try {
    const gltf = await loader.loadAsync(resolveMediaUrl(src))
    if (version !== requestVersion || !scene) {
      disposeObject(gltf.scene)
      return
    }
    if (currentModel) {
      scene.remove(currentModel)
      disposeObject(currentModel)
    }
    const model = gltf.scene
    model.updateMatrixWorld(true)
    const originalBounds = new THREE.Box3().setFromObject(model)
    const originalSize = originalBounds.getSize(new THREE.Vector3())
    const maxDimension = Math.max(originalSize.x, originalSize.y, originalSize.z) || 1
    model.scale.setScalar(2.8 / maxDimension)
    model.updateMatrixWorld(true)
    const bounds = new THREE.Box3().setFromObject(model)
    const center = bounds.getCenter(new THREE.Vector3())
    model.position.set(-center.x, -bounds.min.y, -center.z)
    model.updateMatrixWorld(true)
    const fittedBounds = new THREE.Box3().setFromObject(model)
    model.traverse((node) => {
      const mesh = node as THREE.Mesh
      if (!mesh.isMesh) return
      mesh.castShadow = true
      mesh.receiveShadow = true
      // The voxel export is single-sided quads with inconsistent winding, so
      // front-face culling punches holes through the model.
      for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
        material.side = THREE.DoubleSide
        material.needsUpdate = true
      }
    })
    scene.add(model)
    currentModel = model
    const keepDirection = currentBounds !== null
    currentBounds = fittedBounds
    fitShadow(fittedBounds)
    frameModel(fittedBounds, keepDirection)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Could not load this GLB model.'
  } finally {
    if (version === requestVersion) loading.value = false
  }
}

function animate() {
  animationFrame = requestAnimationFrame(animate)
  controls?.update()
  if (renderer && scene && camera) renderer.render(scene, camera)
}

onMounted(() => {
  if (!host.value) return
  try {
    scene = new THREE.Scene()
    camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100)
    camera.position.copy(viewDirection).multiplyScalar(6)
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: props.transparent, powerPreference: 'high-performance' })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.NeutralToneMapping
    renderer.toneMappingExposure = 1.15
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    renderer.setClearColor(0x000000, props.transparent ? 0 : 1)
    host.value.appendChild(renderer.domElement)
    controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.dampingFactor = 0.06
    // The idle spin is decorative; honor prefers-reduced-motion.
    controls.autoRotate =
      props.autoRotate && !window.matchMedia('(prefers-reduced-motion: reduce)').matches
    controls.autoRotateSpeed = 1.15
    controls.minDistance = 2.4
    controls.maxDistance = 9
    controls.maxPolarAngle = Math.PI * 0.82
    // Three-point rig: warm key, cool fill, lime rim. The rim separates the
    // voxel silhouette from the pale card/inspector background, and the lower
    // hemisphere light keeps the model's colors from washing out.
    scene.add(new THREE.HemisphereLight(0xeef4e3, 0x24352a, 0.95))
    keyLight = new THREE.DirectionalLight(0xfff2dd, 2.9)
    keyLight.position.set(4, 7, 5)
    keyLight.castShadow = true
    keyLight.shadow.mapSize.set(1024, 1024)
    keyLight.shadow.bias = -0.0004
    keyLight.shadow.normalBias = 0.02
    keyLight.shadow.radius = 4
    scene.add(keyLight)
    scene.add(keyLight.target)

    // Only the shadow is drawn, so the model appears to rest on the surface
    // without a visible floor in the transparent viewer.
    shadowFloor = new THREE.Mesh(
      new THREE.PlaneGeometry(1, 1),
      new THREE.ShadowMaterial({ color: 0x1d302d, opacity: 0.24 }),
    )
    shadowFloor.rotation.x = -Math.PI / 2
    shadowFloor.receiveShadow = true
    scene.add(shadowFloor)
    const fillLight = new THREE.DirectionalLight(0xb9d7f2, 0.6)
    fillLight.position.set(-5, 3, -4)
    scene.add(fillLight)
    const rimLight = new THREE.DirectionalLight(0xd6f36a, 1.5)
    rimLight.position.set(-2.5, 4.5, -6)
    scene.add(rimLight)
    resize()
    resizeObserver = new ResizeObserver(resize)
    resizeObserver.observe(host.value)
    animate()
    void loadModel(props.src)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'WebGL could not be initialized.'
    loading.value = false
  }
})

watch(() => props.src, (src) => { if (scene) void loadModel(src) })
watch(() => props.autoRotate, (value) => { if (controls) controls.autoRotate = value })

defineExpose({ resetView })

onBeforeUnmount(() => {
  requestVersion++
  currentBounds = null
  cancelAnimationFrame(animationFrame)
  resizeObserver?.disconnect()
  controls?.dispose()
  if (currentModel) disposeObject(currentModel)
  if (shadowFloor) {
    shadowFloor.geometry.dispose()
    ;(shadowFloor.material as THREE.Material).dispose()
  }
  renderer?.dispose()
  renderer?.domElement.remove()
  scene = null
  camera = null
  renderer = null
  controls = null
})
</script>

<template>
  <div class="model-viewer" :style="{ height: typeof height === 'number' ? `${height}px` : height }">
    <div ref="host" class="model-viewer__canvas"></div>
    <div v-if="showLoading && loading" class="model-viewer__status">Growing your model…</div>
    <div v-if="errorMessage" class="model-viewer__error">{{ errorMessage }}</div>
    <div class="model-viewer__hint">Drag to rotate · Scroll to zoom</div>
  </div>
</template>

<style scoped>
.model-viewer { position: relative; min-height: 180px; overflow: hidden; border-radius: 0; background: radial-gradient(ellipse at 50% 70%, rgba(112,151,91,.16), transparent 68%); }
.model-viewer__canvas { position: absolute; inset: 0; }
.model-viewer__canvas :deep(canvas) { display: block; width: 100%; height: 100%; outline: none; }
.model-viewer__status, .model-viewer__error { position: absolute; inset: auto 12px 42px; text-align: center; color: #d9e7d2; font-size: 12px; pointer-events: none; }
.model-viewer__error { color: #ffb7a9; }
.model-viewer__hint { position: absolute; bottom: 12px; left: 0; right: 0; text-align: center; color: rgba(229,239,222,.48); font-size: 10px; letter-spacing: .08em; text-transform: uppercase; pointer-events: none; }
</style>
