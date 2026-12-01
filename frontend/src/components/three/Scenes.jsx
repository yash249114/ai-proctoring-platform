import { useThree } from "@react-three/fiber";
import Scene, { Rig, StudioLights } from "./Scene";
import { ChromeShape, Dust, GlassKnot, GlassRing, LiquidOrb, Orbit, TestCube, palette } from "./Objects";
import { useTheme } from "../../context/ThemeContext";

function useLayout() {
  const { viewport } = useThree();
  return viewport.width < 7 ? "narrow" : "wide";
}

function HeroContent({ p }) {
  const narrow = useLayout() === "narrow";
  const sx = narrow ? 0.55 : 1;
  return (
    <Rig strength={0.3}>
      <group position={[narrow ? 2.2 : 6.9, narrow ? 2.4 : 0.6, -2.5]} scale={sx}>
        <GlassKnot scale={1.15} color={p.glass} />
        <Orbit radius={2.4} />
      </group>
      <group position={[narrow ? -2.2 : -6.9, narrow ? -2.6 : -0.4, -2.5]} scale={sx}>
        <LiquidOrb scale={1.25} color={p.orb} />
        <GlassRing scale={1.25} color={p.ring} />
      </group>
      {!narrow && <>
        <ChromeShape kind="octa" position={[-4.6, 3.1, -2]} scale={0.38} color={p.chrome} />
        <ChromeShape kind="torus" position={[4.6, -3.2, -1]} scale={0.42} color={p.orb2} />
        <ChromeShape kind="ico" position={[3.8, 3.4, -3]} scale={0.3} color={p.orb} />
        <ChromeShape kind="sphere" position={[-4.4, -3.3, -2.5]} scale={0.24} color={p.chrome} />
        <ChromeShape kind="cone" position={[7.6, 3, -4]} scale={0.32} color={p.orb} />
        <TestCube position={[-7.6, 2.6, -3]} color="#34d399" scale={0.4} />
      </>}
      <Dust color={p.dust} scale={[18, 9, 6]} count={narrow ? 30 : 70} />
    </Rig>
  );
}

export function HeroScene({ className }) {
  const { theme } = useTheme();
  const p = palette(theme);
  return (
    <Scene className={className} camera={{ position: [0, 0, 10], fov: 42 }}>
      <StudioLights tint={p.orb} />
      <HeroContent p={p} />
    </Scene>
  );
}

export function AuthScene({ className }) {
  const { theme } = useTheme();
  const p = palette(theme);
  return (
    <Scene className={className} camera={{ position: [0, 0, 9], fov: 40 }}>
      <StudioLights tint={p.orb} />
      <Rig strength={0.4}>
        <group position={[0.6, 1.7, -1]} scale={0.82}>
          <LiquidOrb scale={1.5} color={p.orb} distort={0.32} />
          <Orbit radius={2.9} count={8} tilt={0.55} speed={0.22} />
          <GlassRing scale={1.65} rotation={[1.3, 0.4, 0.2]} color={p.ring} />
        </group>
        <ChromeShape kind="octa" position={[-3, 3.2, -1]} scale={0.28} color={p.chrome} />
        <ChromeShape kind="torus" position={[3.2, -0.6, -1]} scale={0.3} color={p.orb2} />
        <Dust color={p.dust} scale={[10, 9, 5]} count={40} />
      </Rig>
    </Scene>
  );
}

export function BadgeScene({ className, kind = "knot" }) {
  const { theme } = useTheme();
  const p = palette(theme);
  return (
    <Scene className={className} camera={{ position: [0, 0, 6], fov: 40 }}>
      <StudioLights tint={p.orb} />
      <Rig strength={0.5}>
        {kind === "knot" ? <GlassKnot scale={0.88} color={p.glass} /> : <LiquidOrb scale={1.3} color={p.orb} />}
        <Orbit radius={2.1} count={6} tilt={0.5} speed={0.3} />
      </Rig>
    </Scene>
  );
}
