"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useState } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BootSequence } from "@/components/cinematic/boot-sequence";
import { TimeWarpOverlay } from "@/components/cinematic/time-warp";
import { useAuthStore } from "@/stores/auth-store";
import { ApiError } from "@/lib/api/client";

const LandingScene = dynamic(
  () =>
    import("@/components/cinematic/landing-scene").then((m) => m.LandingScene),
  { ssr: false },
);

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const fromPortal = params.get("from") === "portal";
  const reduce = useReducedMotion();
  const login = useAuthStore((s) => s.login);
  const setBooting = useAuthStore((s) => s.setBooting);
  const booting = useAuthStore((s) => s.booting);

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [exitWarp, setExitWarp] = useState(false);

  const onBootDone = useCallback(() => {
    if (reduce) {
      setBooting(false);
      router.replace("/dashboard");
      return;
    }
    setExitWarp(true);
  }, [reduce, router, setBooting]);

  const onWarpToDash = useCallback(() => {
    setBooting(false);
    router.replace("/dashboard");
  }, [router, setBooting]);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await login(username.trim(), password);
      setBooting(true);
      toast.success("Identity verified");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Login failed";
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#02040a]">
      <LandingScene collapsing={false} dim />

      <div className="pointer-events-none absolute inset-0 z-[1] jarvis-scanlines opacity-20" />

      <div className="relative z-10 flex min-h-screen items-center justify-center px-4">
        <motion.div
          initial={{
            opacity: 0,
            y: fromPortal ? 48 : 16,
            scale: fromPortal ? 0.88 : 1,
            filter: fromPortal ? "blur(8px)" : "blur(0px)",
          }}
          animate={{ opacity: 1, y: 0, scale: 1, filter: "blur(0px)" }}
          transition={{ duration: fromPortal ? 0.55 : 0.4, ease: [0.22, 1, 0.36, 1] }}
          className="w-full max-w-md"
        >
          <Card className="border-cyan-400/25 bg-black/60 shadow-[0_0_80px_rgba(34,211,238,0.18)] backdrop-blur-xl">
            <CardHeader>
              <div>
                <p className="font-mono text-[10px] uppercase tracking-[0.4em] text-cyan-400/90">
                  Jarvis · Secure access
                </p>
                <CardTitle className="mt-1 text-xl tracking-tight">Operator Login</CardTitle>
                <p className="mt-1 text-xs text-[var(--muted)]">
                  Authenticate to enter the Trading OS command deck.
                </p>
              </div>
            </CardHeader>
            <CardContent>
              <form className="space-y-4" onSubmit={onSubmit}>
                <div className="space-y-2">
                  <label className="font-mono text-[10px] uppercase tracking-wider text-[var(--muted)]">
                    Identity
                  </label>
                  <Input
                    autoComplete="username"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="trader@smartbuy.ai"
                    required
                    className="border-cyan-500/20 bg-black/40 focus-visible:ring-cyan-400/50"
                  />
                </div>
                <div className="space-y-2">
                  <label className="font-mono text-[10px] uppercase tracking-wider text-[var(--muted)]">
                    Access key
                  </label>
                  <Input
                    type="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    required
                    className="border-cyan-500/20 bg-black/40 focus-visible:ring-cyan-400/50"
                  />
                </div>
                <Button
                  type="submit"
                  className="w-full"
                  size="lg"
                  disabled={loading || booting || exitWarp}
                >
                  {loading ? "Authenticating…" : "Enter Trading OS"}
                </Button>
              </form>
              <p className="mt-4 text-center text-xs text-[var(--muted)]">
                No account?{" "}
                <Link href="/register" className="text-cyan-300 hover:underline">
                  Register
                </Link>
                {" · "}
                <Link href="/" className="text-cyan-300 hover:underline">
                  Back
                </Link>
              </p>
            </CardContent>
          </Card>
        </motion.div>
      </div>

      <BootSequence active={booting && !exitWarp} onComplete={onBootDone} />
      <TimeWarpOverlay
        active={exitWarp}
        label="JUMPING TO COMMAND DECK"
        tone="emerald"
        durationMs={780}
        onComplete={onWarpToDash}
      />
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-[var(--background)] text-[var(--muted)]">
          Loading…
        </div>
      }
    >
      <LoginForm />
    </Suspense>
  );
}
