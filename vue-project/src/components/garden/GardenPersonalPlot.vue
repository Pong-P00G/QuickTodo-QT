<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

import { assetUrl } from '../../lib/assets'

const props = defineProps<{ treeSrc: string; petSrc: string; caption?: string }>()
const emit = defineEmits<{ error: [message: string] }>()
const hostElement = ref<HTMLDivElement | null>(null)
let host: HTMLDivElement | null = null
let scene: THREE.Scene | null = null
let camera: THREE.PerspectiveCamera | null = null
let renderer: THREE.WebGLRenderer | null = null
let controls: OrbitControls | null = null
let observer: ResizeObserver | null = null
let frame = 0
let loadVersion = 0
let treeModel: THREE.Object3D | null = null
let petModel: THREE.Object3D | null = null
let contentBounds: THREE.Box3 | null = null
const loader = new GLTFLoader()
const viewDirection = new THREE.Vector3(8.5, 5.5, 11).normalize()
const UP = new THREE.Vector3(0, 1, 0)

function disposeModel(root: THREE.Object3D | null) {
  if (!root) return
  root.traverse((node) => {
    const mesh = node as THREE.Mesh
    if (!mesh.isMesh) return
    mesh.geometry.dispose()
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material]
    for (const material of materials) {
      for (const value of Object.values(material)) if (value instanceof THREE.Texture) value.dispose()
      material.dispose()
    }
  })
}

function fitModel(root: THREE.Object3D, targetHeight: number, x: number) {
  root.updateMatrixWorld(true)
  const initial = new THREE.Box3().setFromObject(root)
  const size = initial.getSize(new THREE.Vector3())
  const scale = targetHeight / Math.max(size.y, 0.001)
  root.scale.setScalar(scale)
  root.updateMatrixWorld(true)
  const bounds = new THREE.Box3().setFromObject(root)
  root.position.set(x, -bounds.min.y, 0)
  root.traverse((node) => {
    const mesh = node as THREE.Mesh
    if (!mesh.isMesh) return
    mesh.castShadow = true
    mesh.receiveShadow = true
    // Voxel quads are single-sided with mixed winding; render both sides so the
    // models stay solid instead of showing holes.
    for (const material of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
      material.side = THREE.DoubleSide
      material.needsUpdate = true
    }
  })
}

/** Smallest camera distance at which every corner of the combined models fits the frustum. */
function fitDistance(bounds: THREE.Box3): number {
  if (!camera) return 12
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
  return distance * 1.12
}

/** Union the equipped models so both are framed together, with the ground as the floor. */
function measureContent() {
  const box = new THREE.Box3()
  let hasModel = false
  for (const root of [treeModel, petModel]) {
    if (!root) continue
    box.union(new THREE.Box3().setFromObject(root))
    hasModel = true
  }
  if (!hasModel) {
    contentBounds = null
    return
  }
  box.min.y = Math.min(box.min.y, 0)
  box.max.y = Math.max(box.max.y, 0.5)
  contentBounds = box
}

/** Aim the orbit camera at the combined bounds from a comfortable three-quarter angle. */
function frameContent(keepDirection: boolean) {
  if (!camera || !controls || !contentBounds) return
  const center = contentBounds.getCenter(new THREE.Vector3())
  if (keepDirection) {
    const current = camera.position.clone().sub(controls.target)
    if (current.lengthSq() > 1e-6) viewDirection.copy(current).normalize()
  }
  const distance = fitDistance(contentBounds)
  controls.target.copy(center)
  camera.position.copy(center).addScaledVector(viewDirection, distance)
  camera.near = Math.max(distance / 200, 0.01)
  camera.far = distance * 25
  camera.updateProjectionMatrix()
  controls.minDistance = distance * 0.55
  controls.maxDistance = distance * 2.2
  controls.update()
}

async function loadEquipped() {
  if (!scene) return
  const version = ++loadVersion
  const hadContent = contentBounds !== null
  if (treeModel) { scene.remove(treeModel); disposeModel(treeModel); treeModel = null }
  if (petModel) { scene.remove(petModel); disposeModel(petModel); petModel = null }
  contentBounds = null
  try {
    if (props.treeSrc) {
      const gltf = await loader.loadAsync(assetUrl(props.treeSrc))
      if (version !== loadVersion || !scene) { disposeModel(gltf.scene); return }
      treeModel = gltf.scene
      fitModel(treeModel, 4.2, -1.6)
      scene.add(treeModel)
    }
    if (props.petSrc) {
      const gltf = await loader.loadAsync(assetUrl(props.petSrc))
      if (version !== loadVersion || !scene) { disposeModel(gltf.scene); return }
      petModel = gltf.scene
      fitModel(petModel, 2.15, 1.8)
      scene.add(petModel)
    }
    measureContent()
    frameContent(hadContent)
  } catch (error) {
    emit('error', error instanceof Error ? error.message : 'Unable to load equipped models.')
  }
}

function resize() {
  if (!host || !renderer || !camera) return
  const width = Math.max(host.clientWidth, 1)
  const height = Math.max(host.clientHeight, 1)
  renderer.setSize(width, height, false)
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  frameContent(true)
}

function animate() {
  frame = requestAnimationFrame(animate)
  controls?.update()
  if (renderer && scene && camera) renderer.render(scene, camera)
}

onMounted(() => {
  host = hostElement.value
  if (!host) return
  try {
    scene = new THREE.Scene()
    scene.background = new THREE.Color(0x0e1b13)
    scene.fog = new THREE.Fog(0x0e1b13, 18, 42)
    camera = new THREE.PerspectiveCamera(38, 1, 0.1, 100)
    camera.position.copy(viewDirection).multiplyScalar(15)
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, powerPreference: 'high-performance' })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.NeutralToneMapping
    renderer.toneMappingExposure = 1.1
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    host.appendChild(renderer.domElement)
    controls = new OrbitControls(camera, renderer.domElement)
    controls.target.set(0, 1.5, 0)
    controls.enableDamping = true
    // The idle spin is decorative; honor prefers-reduced-motion.
    controls.autoRotate = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
    controls.autoRotateSpeed = 0.45
    controls.minDistance = 7
    controls.maxDistance = 22
    controls.maxPolarAngle = Math.PI * 0.47
    // Same three-point rig as the model viewer, kept a little stronger so the
    // models stay readable against the dark plot backdrop.
    scene.add(new THREE.HemisphereLight(0xeef4e3, 0x24352a, 1.25))
    const sun = new THREE.DirectionalLight(0xfff2dd, 3.2)
    sun.position.set(-5, 12, 8)
    sun.castShadow = true
    sun.shadow.mapSize.set(1024, 1024)
    scene.add(sun)
    const fill = new THREE.DirectionalLight(0xb9d7f2, 0.7)
    fill.position.set(7, 5, -8)
    scene.add(fill)
    const rimLight = new THREE.DirectionalLight(0xd6f36a, 1.3)
    rimLight.position.set(-6, 5, -7)
    scene.add(rimLight)
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(5.2, 5.4, 0.42, 12), new THREE.MeshStandardMaterial({ color: 0x536349, roughness: 0.92 }))
    rim.position.y = -0.24
    rim.receiveShadow = true
    scene.add(rim)
    const grass = new THREE.Mesh(new THREE.CylinderGeometry(5.05, 5.05, 0.16, 12), new THREE.MeshStandardMaterial({ color: 0x375b36, roughness: 1 }))
    grass.position.y = 0.02
    grass.receiveShadow = true
    scene.add(grass)
    const innerRing = new THREE.Mesh(new THREE.TorusGeometry(4.65, 0.045, 4, 48), new THREE.MeshStandardMaterial({ color: 0xc2d78a, roughness: 0.55, metalness: 0.1 }))
    innerRing.rotation.x = Math.PI / 2
    innerRing.position.y = 0.11
    scene.add(innerRing)
    // Small stepping-stone accents on the plot, kept low so they do not obscure models.
    for (let i = 0; i < 8; i++) {
      const angle = (i / 8) * Math.PI * 2
      const stone = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.12, 0.38), new THREE.MeshStandardMaterial({ color: 0x8a9277, roughness: 1 }))
      stone.position.set(Math.cos(angle) * 4.1, 0.13, Math.sin(angle) * 4.1)
      stone.rotation.y = -angle
      scene.add(stone)
    }
    resize()
    observer = new ResizeObserver(resize)
    observer.observe(host)
    animate()
    void loadEquipped()
  } catch (error) {
    emit('error', error instanceof Error ? error.message : 'Could not initialize the 3D plot.')
  }
})

watch(() => [props.treeSrc, props.petSrc] as const, () => { void loadEquipped() })

onBeforeUnmount(() => {
  loadVersion++
  cancelAnimationFrame(frame)
  observer?.disconnect()
  controls?.dispose()
  disposeModel(treeModel)
  disposeModel(petModel)
  renderer?.dispose()
  renderer?.domElement.remove()
})
</script>

<template>
  <div ref="hostElement" class="personal-plot">
    <div class="plot-caption">
      <span class="plot-caption__label">
        <span class="plot-caption__dot" aria-hidden="true"></span>
        Biome / {{ props.caption ?? 'The Grove' }}
      </span>
      <span class="plot-caption__hint">Drag to orbit · Scroll to zoom</span>
    </div>
  </div>
</template>

<style scoped>
.personal-plot { position: relative; height: clamp(320px, 38vw, 390px); overflow: hidden; border: 2px solid var(--color-ink); border-radius: 0; background: radial-gradient(ellipse at 50% 65%, #1d3324 0%, #0e1b13 62%); box-shadow: inset 0 0 90px rgba(0,0,0,.42); }
.personal-plot::before { content: ''; position: absolute; inset: 8px; z-index: 2; border: 1px solid rgba(214,243,106,.14); pointer-events: none; }
.personal-plot :deep(canvas) { display:block; width:100%; height:100%; }
.plot-caption { position:absolute; z-index:3; top:0; left:0; right:0; display:flex; justify-content:space-between; gap:12px; padding:11px 14px 26px; background:linear-gradient(to bottom,rgba(5,14,9,.86),rgba(5,14,9,0)); color:rgba(226,239,216,.55); font:9px 'DM Mono',monospace; letter-spacing:.14em; text-transform:uppercase; pointer-events:none; }
.plot-caption__label { display:inline-flex; min-width:0; align-items:center; gap:7px; overflow:hidden; color:rgba(214,243,106,.9); font-weight:600; text-overflow:ellipsis; white-space:nowrap; }
.plot-caption__dot { width:6px; height:6px; flex:none; border:1px solid rgba(214,243,106,.7); background:#d6f36a; }
.plot-caption__hint { flex:none; text-align:right; }
@media(max-width:520px){.personal-plot{height:310px}.plot-caption{font-size:7px; padding:9px 11px 22px}.plot-caption__hint{display:none}}
</style>
