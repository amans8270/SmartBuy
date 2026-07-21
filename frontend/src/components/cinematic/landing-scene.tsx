"use client";

import { Canvas, useFrame } from "@react-three/fiber";
import { Float, Stars } from "@react-three/drei";
import { Suspense, useMemo, useRef } from "react";
import * as THREE from "three";

function BlinkingLinkRing({
  radius,
  count,
  speed,
  color,
  reverse = false,
}: {
  radius: number;
  count: number;
  speed: number;
  color: string;
  reverse?: boolean;
}) {
  const group = useRef<THREE.Group>(null);
  const mats = useRef<THREE.MeshStandardMaterial[]>([]);

  const nodes = useMemo(() => {
    return Array.from({ length: count }).map((_, i) => {
      const a = (i / count) * Math.PI * 2;
      return {
        pos: new THREE.Vector3(Math.cos(a) * radius, Math.sin(a) * radius * 0.12, Math.sin(a) * radius),
        phase: (i / count) * Math.PI * 2,
      };
    });
  }, [count, radius]);

  useFrame((state, delta) => {
    if (group.current) {
      group.current.rotation.y += delta * speed * (reverse ? -1 : 1);
    }
    const t = state.clock.elapsedTime;
    mats.current.forEach((m, i) => {
      if (!m) return;
      const blink = 0.25 + 0.75 * Math.pow(0.5 + 0.5 * Math.sin(t * 4.5 + nodes[i].phase), 8);
      m.emissiveIntensity = 0.6 + blink * 2.4;
      m.opacity = 0.35 + blink * 0.65;
    });
  });

  return (
    <group ref={group} rotation={[0.35, 0, 0.15]}>
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[radius, 0.008, 8, 128]} />
        <meshBasicMaterial color={color} transparent opacity={0.35} />
      </mesh>
      {nodes.map((n, i) => (
        <mesh key={i} position={n.pos}>
          <sphereGeometry args={[i % 4 === 0 ? 0.055 : 0.032, 12, 12]} />
          <meshStandardMaterial
            ref={(el) => {
              if (el) mats.current[i] = el;
            }}
            color={color}
            emissive={color}
            emissiveIntensity={1.2}
            transparent
            opacity={0.85}
          />
        </mesh>
      ))}
    </group>
  );
}

function DataPackets({ radius, speed, color }: { radius: number; speed: number; color: string }) {
  const group = useRef<THREE.Group>(null);
  const packets = useMemo(
    () =>
      Array.from({ length: 5 }).map((_, i) => ({
        offset: (i / 5) * Math.PI * 2,
        yWave: 0.08 + (i % 3) * 0.04,
      })),
    [],
  );

  useFrame((state) => {
    const t = state.clock.elapsedTime * speed;
    if (!group.current) return;
    group.current.children.forEach((child, i) => {
      const p = packets[i];
      const a = t + p.offset;
      child.position.set(
        Math.cos(a) * radius,
        Math.sin(a * 2) * p.yWave,
        Math.sin(a) * radius,
      );
      const pulse = 0.5 + 0.5 * Math.sin(t * 6 + p.offset);
      child.scale.setScalar(0.7 + pulse * 0.6);
    });
  });

  return (
    <group ref={group} rotation={[0.4, 0, 0]}>
      {packets.map((_, i) => (
        <mesh key={i}>
          <octahedronGeometry args={[0.06, 0]} />
          <meshStandardMaterial
            color="#ffffff"
            emissive={color}
            emissiveIntensity={2.2}
            transparent
            opacity={0.95}
          />
        </mesh>
      ))}
    </group>
  );
}

function ArcReactor({ intensity = 1 }: { intensity?: number }) {
  const group = useRef<THREE.Group>(null);
  const core = useRef<THREE.Mesh>(null);
  const ringA = useRef<THREE.Mesh>(null);
  const ringB = useRef<THREE.Mesh>(null);
  const ringC = useRef<THREE.Mesh>(null);
  const hex = useRef<THREE.Group>(null);
  const coreMat = useRef<THREE.MeshStandardMaterial>(null);

  useFrame((state, delta) => {
    const t = state.clock.elapsedTime;
    if (group.current) {
      group.current.rotation.y += delta * 0.22 * intensity;
      group.current.position.y = Math.sin(t * 0.7) * 0.08;
    }
    if (core.current) {
      const pulse = 1 + Math.sin(t * 3.8 * intensity) * 0.08;
      core.current.scale.setScalar(pulse);
    }
    if (coreMat.current) {
      const blink = 0.5 + 0.5 * Math.sin(t * 5.5);
      coreMat.current.emissiveIntensity = (2.2 + blink * 1.4) * intensity;
    }
    if (ringA.current) {
      ringA.current.rotation.z += delta * 1.1 * intensity;
      const m = ringA.current.material as THREE.MeshBasicMaterial;
      m.opacity = 0.45 + 0.45 * (0.5 + 0.5 * Math.sin(t * 6));
    }
    if (ringB.current) ringB.current.rotation.x -= delta * 0.7 * intensity;
    if (ringC.current) ringC.current.rotation.y += delta * 0.55 * intensity;
    if (hex.current) hex.current.rotation.z -= delta * 0.35 * intensity;
  });

  return (
    <group ref={group}>
      <mesh ref={core}>
        <sphereGeometry args={[0.42, 48, 48]} />
        <meshStandardMaterial
          ref={coreMat}
          color="#e0f7ff"
          emissive="#22d3ee"
          emissiveIntensity={2.4 * intensity}
          transparent
          opacity={0.95}
        />
      </mesh>

      <mesh scale={0.72}>
        <sphereGeometry args={[1, 32, 32]} />
        <meshStandardMaterial
          color="#67e8f9"
          emissive="#0891b2"
          emissiveIntensity={1.1}
          transparent
          opacity={0.22}
        />
      </mesh>

      <mesh>
        <icosahedronGeometry args={[1.05, 1]} />
        <meshStandardMaterial
          color="#22d3ee"
          emissive="#0e7490"
          emissiveIntensity={0.9}
          wireframe
          transparent
          opacity={0.55}
        />
      </mesh>

      <group ref={hex}>
        {Array.from({ length: 6 }).map((_, i) => {
          const a = (i / 6) * Math.PI * 2;
          return (
            <mesh key={i} position={[Math.cos(a) * 1.35, Math.sin(a) * 1.35, 0]}>
              <boxGeometry args={[0.12, 0.35, 0.04]} />
              <meshStandardMaterial
                color="#a5f3fc"
                emissive="#22d3ee"
                emissiveIntensity={1.5}
                metalness={0.6}
                roughness={0.2}
              />
            </mesh>
          );
        })}
      </group>

      <mesh ref={ringA} rotation={[Math.PI / 2, 0, 0]}>
        <torusGeometry args={[1.55, 0.035, 20, 140]} />
        <meshBasicMaterial color="#22d3ee" transparent opacity={0.85} />
      </mesh>
      <mesh ref={ringB} rotation={[Math.PI / 2.6, 0.35, 0.1]}>
        <torusGeometry args={[2.05, 0.02, 16, 160]} />
        <meshBasicMaterial color="#38bdf8" transparent opacity={0.55} />
      </mesh>
      <mesh ref={ringC} rotation={[0.9, 0.5, 0.2]}>
        <torusGeometry args={[2.55, 0.012, 12, 180]} />
        <meshBasicMaterial color="#4ade80" transparent opacity={0.4} />
      </mesh>

      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <ringGeometry args={[2.9, 3.05, 96]} />
        <meshBasicMaterial
          color="#67e8f9"
          transparent
          opacity={0.25}
          side={THREE.DoubleSide}
        />
      </mesh>
    </group>
  );
}

function ParticleField({ count = 1200, collapse = false }: { count?: number; collapse?: boolean }) {
  const ref = useRef<THREE.Points>(null);
  const positions = useMemo(() => {
    const arr = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const r = 3.5 + Math.random() * 12;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      arr[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      arr[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
      arr[i * 3 + 2] = r * Math.cos(phi);
    }
    return arr;
  }, [count]);

  useFrame((_, delta) => {
    if (!ref.current) return;
    ref.current.rotation.y += delta * (collapse ? 1.8 : 0.08);
    ref.current.rotation.x += delta * (collapse ? 0.6 : 0.015);
    const s = collapse ? Math.max(0.08, ref.current.scale.x - delta * 1.6) : 1;
    ref.current.scale.setScalar(s);
  });

  return (
    <points ref={ref}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <pointsMaterial
        size={collapse ? 0.055 : 0.032}
        color="#7dd3fc"
        transparent
        opacity={0.9}
        sizeAttenuation
        depthWrite={false}
      />
    </points>
  );
}

function HudNodes() {
  const labels = useMemo(
    () =>
      Array.from({ length: 10 }).map((_, i) => {
        const a = (i / 10) * Math.PI * 2;
        return new THREE.Vector3(Math.cos(a) * 3.6, Math.sin(a * 1.7) * 0.7, Math.sin(a) * 3.6);
      }),
    [],
  );
  const g = useRef<THREE.Group>(null);
  const mats = useRef<THREE.MeshStandardMaterial[]>([]);

  useFrame((state, d) => {
    if (g.current) g.current.rotation.y += d * 0.14;
    const t = state.clock.elapsedTime;
    mats.current.forEach((m, i) => {
      if (!m) return;
      const blink = Math.pow(0.5 + 0.5 * Math.sin(t * 5 + i * 0.9), 10);
      m.emissiveIntensity = 0.8 + blink * 2.5;
    });
  });

  return (
    <group ref={g}>
      {labels.map((p, i) => (
        <Float key={i} speed={1.2 + (i % 3) * 0.3} rotationIntensity={0.5} floatIntensity={0.5}>
          <mesh position={p}>
            <octahedronGeometry args={[0.07, 0]} />
            <meshStandardMaterial
              ref={(el) => {
                if (el) mats.current[i] = el;
              }}
              color={i % 2 === 0 ? "#22d3ee" : "#4ade80"}
              emissive={i % 2 === 0 ? "#0891b2" : "#16a34a"}
              emissiveIntensity={1.4}
            />
          </mesh>
        </Float>
      ))}
    </group>
  );
}

function CollapseCamera({ collapsing }: { collapsing: boolean }) {
  useFrame((state) => {
    const cam = state.camera;
    const targetZ = collapsing ? 2.2 : 7.2;
    const targetY = collapsing ? 0.1 : 0.45;
    cam.position.z += (targetZ - cam.position.z) * 0.08;
    cam.position.y += (targetY - cam.position.y) * 0.08;
    cam.lookAt(0, 0, 0);
  });
  return null;
}

export function LandingScene({
  collapsing = false,
  dim = false,
}: {
  collapsing?: boolean;
  dim?: boolean;
}) {
  return (
    <div className="absolute inset-0 -z-10">
      <Canvas
        camera={{ position: [0, 0.45, 7.2], fov: 48 }}
        dpr={[1, 1.6]}
        gl={{ antialias: true, alpha: true, powerPreference: "high-performance" }}
      >
        <color attach="background" args={["#02040a"]} />
        <fog attach="fog" args={["#02040a", 8, 28]} />
        <ambientLight intensity={0.25} />
        <pointLight position={[3, 2, 4]} intensity={55} color="#22d3ee" />
        <pointLight position={[-4, -1, -2]} intensity={28} color="#38bdf8" />
        <pointLight position={[0, 4, 1]} intensity={18} color="#4ade80" />
        <Suspense fallback={null}>
          <Stars radius={90} depth={50} count={3200} factor={3.2} fade speed={0.8} />
          <group scale={collapsing ? 0.2 : dim ? 0.85 : 1}>
            <ArcReactor intensity={collapsing ? 3.2 : 1} />
            <ParticleField count={collapsing ? 500 : 1100} collapse={collapsing} />
            {!collapsing && (
              <>
                <BlinkingLinkRing radius={3.1} count={18} speed={0.35} color="#22d3ee" />
                <BlinkingLinkRing radius={3.7} count={24} speed={0.22} color="#67e8f9" reverse />
                <BlinkingLinkRing radius={4.4} count={28} speed={0.16} color="#4ade80" />
                <DataPackets radius={3.4} speed={0.9} color="#22d3ee" />
                <DataPackets radius={4.0} speed={-0.65} color="#4ade80" />
                <HudNodes />
              </>
            )}
          </group>
          <CollapseCamera collapsing={collapsing} />
        </Suspense>
      </Canvas>

      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_10%,rgba(2,4,10,0.55)_55%,rgba(2,4,10,0.92)_100%)]" />
      <div className="pointer-events-none absolute inset-0 jarvis-grid opacity-[0.14]" />
      <div className="pointer-events-none absolute inset-0 jarvis-scanlines opacity-[0.12]" />
      <div className="pointer-events-none absolute inset-0 jarvis-vignette" />

      {collapsing && (
        <div className="pointer-events-none absolute inset-0 animate-pulse bg-cyan-400/10" />
      )}
    </div>
  );
}
