import { Component, Suspense, useEffect, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { AdaptiveDpr, Environment, Lightformer } from "@react-three/drei";
import * as THREE from "three";

export const hasWebGL = () => {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
};

const reducedMotion = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

class Guard extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() {}
  render() { return this.state.failed ? null : this.props.children; }
}

/** Eases the whole scene toward the pointer for a parallax feel. */
export function Rig({ strength = 0.35, children }) {
  const g = useRef();
  useFrame((state, dt) => {
    if (!g.current) return;
    const k = 1 - Math.exp(-dt * 3);
    g.current.rotation.y = THREE.MathUtils.lerp(g.current.rotation.y, state.pointer.x * strength, k);
    g.current.rotation.x = THREE.MathUtils.lerp(g.current.rotation.x, -state.pointer.y * strength * 0.6, k);
  });
  return <group ref={g}>{children}</group>;
}

export function StudioLights({ tint = "#8b7bff" }) {
  return (
    <>
      <ambientLight intensity={0.35} />
      <directionalLight position={[5, 6, 4]} intensity={1.6} />
      <pointLight position={[-6, -2, 3]} intensity={30} color={tint} />
      <Environment resolution={256}>
        <Lightformer form="rect" intensity={4} position={[0, 4, -6]} scale={[12, 2, 1]} color="#ffffff" />
        <Lightformer form="rect" intensity={3} position={[-6, 1, 0]} rotation-y={Math.PI / 2} scale={[8, 3, 1]} color={tint} />
        <Lightformer form="rect" intensity={2.5} position={[6, -1, 0]} rotation-y={-Math.PI / 2} scale={[8, 3, 1]} color="#38bdf8" />
        <Lightformer form="ring" intensity={2} position={[0, 0, 6]} scale={4} color="#ffffff" />
      </Environment>
    </>
  );
}

/** Canvas that pauses when off-screen and degrades to nothing without WebGL. */
export default function Scene({ children, camera = { position: [0, 0, 8], fov: 40 }, className, style }) {
  const host = useRef();
  const [ok] = useState(hasWebGL);
  const [visible, setVisible] = useState(true);
  const [lost, setLost] = useState(false);
  useEffect(() => {
    if (!host.current || !("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver(([e]) => setVisible(e.isIntersecting), { rootMargin: "100px" });
    io.observe(host.current);
    return () => io.disconnect();
  }, []);
  if (!ok || lost) return null;
  return (
    <div ref={host} className={className} style={style} aria-hidden="true">
      <Guard>
        <Canvas
          dpr={[1, 1.75]}
          camera={camera}
          frameloop={visible && !reducedMotion() ? "always" : "demand"}
          gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
          style={{ pointerEvents: "none" }}
          eventSource={typeof document !== "undefined" ? document.body : undefined}
          eventPrefix="client"
          onCreated={({ gl }) => {
            gl.domElement.addEventListener("webglcontextlost", (e) => { e.preventDefault(); setLost(true); }, { once: true });
          }}
        >
          <AdaptiveDpr pixelated={false} />
          <Suspense fallback={null}>{children}</Suspense>
        </Canvas>
      </Guard>
    </div>
  );
}
