import { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import { Float, MeshDistortMaterial, MeshTransmissionMaterial, RoundedBox, Sparkles } from "@react-three/drei";
import * as THREE from "three";

export function GlassKnot({ position = [0, 0, 0], scale = 1, color = "#c4b5fd" }) {
  const m = useRef();
  useFrame((_, dt) => { if (m.current) { m.current.rotation.x += dt * 0.12; m.current.rotation.y += dt * 0.18; } });
  return (
    <Float speed={1.4} rotationIntensity={0.4} floatIntensity={0.8}>
      <mesh ref={m} position={position} scale={scale}>
        <torusKnotGeometry args={[1, 0.34, 220, 36]} />
        <MeshTransmissionMaterial samples={6} resolution={512} transmission={1} thickness={1.2} roughness={0.08}
          chromaticAberration={0.35} anisotropy={0.3} distortion={0.25} distortionScale={0.4} temporalDistortion={0.1}
          ior={1.4} color={color} backside />
      </mesh>
    </Float>
  );
}

export function GlassRing({ position = [0, 0, 0], scale = 1, rotation = [1.1, 0.3, 0], color = "#e0e7ff" }) {
  const m = useRef();
  useFrame((_, dt) => { if (m.current) m.current.rotation.z += dt * 0.25; });
  return (
    <Float speed={1.1} rotationIntensity={0.3} floatIntensity={0.6}>
      <mesh ref={m} position={position} rotation={rotation} scale={scale}>
        <torusGeometry args={[1.3, 0.16, 48, 160]} />
        <MeshTransmissionMaterial samples={4} resolution={256} thickness={0.6} roughness={0.05} chromaticAberration={0.5} ior={1.5} color={color} backside />
      </mesh>
    </Float>
  );
}

export function LiquidOrb({ position = [0, 0, 0], scale = 1, color = "#7c5cff", speed = 2, distort = 0.38 }) {
  return (
    <Float speed={1.6} rotationIntensity={0.6} floatIntensity={1}>
      <mesh position={position} scale={scale}>
        <icosahedronGeometry args={[1, 24]} />
        <MeshDistortMaterial color={color} speed={speed} distort={distort} roughness={0.12} metalness={0.55} envMapIntensity={1.4} clearcoat={1} clearcoatRoughness={0.1} />
      </mesh>
    </Float>
  );
}

export function ChromeShape({ kind = "octa", position, scale = 0.4, color = "#ffffff", speed = 2 }) {
  const m = useRef();
  const seed = useMemo(() => Math.random() * 10, []);
  useFrame((s) => {
    if (!m.current) return;
    m.current.rotation.x = s.clock.elapsedTime * 0.3 + seed;
    m.current.rotation.y = s.clock.elapsedTime * 0.4 + seed;
  });
  const geo = {
    octa: <octahedronGeometry args={[1, 0]} />,
    ico: <icosahedronGeometry args={[1, 0]} />,
    sphere: <sphereGeometry args={[1, 48, 48]} />,
    torus: <torusGeometry args={[0.8, 0.32, 32, 80]} />,
    cone: <coneGeometry args={[0.9, 1.6, 4]} />,
  }[kind];
  return (
    <Float speed={speed} rotationIntensity={1} floatIntensity={1.4}>
      <mesh ref={m} position={position} scale={scale}>
        {geo}
        <meshPhysicalMaterial color={color} metalness={0.9} roughness={0.15} clearcoat={1} envMapIntensity={1.6} flatShading={kind === "octa" || kind === "ico"} />
      </mesh>
    </Float>
  );
}

export function TestCube({ position, color = "#34d399", scale = 0.34 }) {
  const m = useRef();
  const seed = useMemo(() => Math.random() * 10, []);
  useFrame((s) => { if (m.current) { m.current.rotation.y = s.clock.elapsedTime * 0.5 + seed; m.current.rotation.x = Math.sin(s.clock.elapsedTime * 0.4 + seed) * 0.4; } });
  return (
    <Float speed={2.2} rotationIntensity={0.6} floatIntensity={1.2}>
      <RoundedBox ref={m} args={[1, 1, 1]} radius={0.18} smoothness={6} position={position} scale={scale}>
        <meshPhysicalMaterial color={color} roughness={0.1} metalness={0.15} transmission={0.6} thickness={1} clearcoat={1} emissive={color} emissiveIntensity={0.25} envMapIntensity={1.5} />
      </RoundedBox>
    </Float>
  );
}

/** Ring of cubes orbiting a center: a test-suite metaphor. */
export function Orbit({ radius = 2.6, count = 7, colors = ["#34d399", "#34d399", "#34d399", "#f87171", "#34d399", "#fbbf24", "#34d399"], tilt = 0.45, speed = 0.18 }) {
  const g = useRef();
  useFrame((_, dt) => { if (g.current) g.current.rotation.y += dt * speed; });
  return (
    <group rotation={[tilt, 0, 0.1]}>
      <group ref={g}>
        {Array.from({ length: count }).map((_, i) => {
          const a = (i / count) * Math.PI * 2;
          return <TestCube key={i} position={[Math.cos(a) * radius, 0, Math.sin(a) * radius]} color={colors[i % colors.length]} />;
        })}
      </group>
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[radius, 0.006, 8, 200]} />
        <meshBasicMaterial color="#a5b4fc" transparent opacity={0.35} />
      </mesh>
    </group>
  );
}

export function Dust({ count = 60, scale = [14, 8, 6], color = "#c4b5fd" }) {
  return <Sparkles count={count} scale={scale} size={2.2} speed={0.35} opacity={0.6} color={color} />;
}

export const palette = (theme) => (theme === "light"
  ? { glass: "#ede9fe", orb: "#6d5bf0", orb2: "#38bdf8", chrome: "#d4d4d8", dust: "#7c3aed", ring: "#c7d2fe" }
  : { glass: "#c4b5fd", orb: "#7c5cff", orb2: "#38bdf8", chrome: "#f4f4f5", dust: "#c4b5fd", ring: "#e0e7ff" });

export const color = (c) => new THREE.Color(c);
