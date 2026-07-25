# R3F escape hatch — when model-viewer isn't enough

model-viewer *shows* a model. **react-three-fiber (R3F) + drei** let you *build a scene*: custom logic, many interacting objects, physics, shaders, game loops.

## Use R3F only when the page needs one of these

- A **configurator** where parts combine/reposition by rules (not just a colour swap).
- A **mini-game**, physics, or particle simulation.
- **Many** independent 3D objects reacting to state or each other.
- Custom shaders / post-processing as the point of the page.

For "show / spin / AR one product" — **stay on model-viewer.** R3F here is heavier and off-pattern.

## The real cost (tell the owner)

R3F needs **React + Node + a bundler (Vite)** and a **build step**. The result is a compiled bundle you host — **not** a double-click offline HTML file. That's a different maintenance world than the rest of their apps.

## Minimal starter (when justified)

```bash
npm create vite@latest my3d -- --template react
cd my3d
npm i three @react-three/fiber @react-three/drei
npm run dev
```

```jsx
// src/App.jsx — a model on a turntable with studio staging (drei does the polish)
import { Canvas } from '@react-three/fiber'
import { OrbitControls, Stage, useGLTF } from '@react-three/drei'

function Model() { return <primitive object={useGLTF('/shoe.glb').scene} /> }

export default function App() {
  return (
    <Canvas camera={{ fov: 40 }} style={{ height: '100vh' }}>
      <Stage environment="city" intensity={0.5}>   {/* lighting + shadow + framing */}
        <Model />
      </Stage>
      <OrbitControls autoRotate makeDefault />
    </Canvas>
  )
}
```

## drei helpers worth reaching for

`OrbitControls`, `Stage`/`Environment`/`ContactShadows` (staging), `useGLTF`/`useTexture` (loading), `Html`/`Text` (labels in 3D), `Bounds`/`Center` (framing), `PresentationControls` (drag-to-pose). drei is a big toolbox — pull one piece at a time.

## AR from R3F

There's no free lunch equivalent to model-viewer's cross-platform AR. If AR matters, a common trick is **R3F for the fancy scene, model-viewer for the AR button** on the same product. Don't rebuild AR by hand.
