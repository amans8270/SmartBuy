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
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [exitWarp, setExitWarp] = useState(false);

  const fillDemo = () => {
    setUsername("admin@smartbuy.ai");
    setPassword("Admin@SmartBuy2026!");
    toast.info("Admin credentials loaded");
  };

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
      toast.success("Identity verified · Initializing neural deck");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Login failed";
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#02040a] selection:bg-cyan-500/30 selection:text-cyan-200">
      <LandingScene collapsing={false} dim />

      <div className="pointer-events-none absolute inset-0 z-[1] jarvis-scanlines opacity-20" />

      {/* Top Header telemetry */}
      <div className="pointer-events-none absolute top-6 left-6 right-6 z-10 flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.35em] text-cyan-400/50">
        <div className="flex items-center gap-2">
          <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 jarvis-core-pulse" />
          <span>PORTAL // AUTH_GATEWAY</span>
        </div>
        <div className="hidden sm:flex items-center gap-4">
          <span className="text-cyan-500/40">SECURITY: MAXIMUM</span>
          <span>TLS 1.3 ENCRYPTED</span>
        </div>
      </div>

      <div className="relative z-10 flex min-h-screen items-center justify-center px-4 py-12">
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
          <Card className="relative overflow-hidden border-cyan-400/30 bg-black/70 shadow-[0_0_90px_rgba(34,211,238,0.22)] backdrop-blur-2xl">
            {/* Top scanning bar animation */}
            <div className="absolute top-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-cyan-400 to-transparent jarvis-sweep" />

            <CardHeader className="space-y-2 pb-2">
              <div className="flex items-center justify-between">
                <p className="font-mono text-[10px] font-bold uppercase tracking-[0.45em] text-cyan-400">
                  Jarvis · Secure Access
                </p>
                <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 font-mono text-[9px] text-cyan-300">
                  v0.1.0
                </span>
              </div>
              <CardTitle className="text-2xl font-bold tracking-tight text-cyan-50">
                Operator Portal
              </CardTitle>
              <p className="text-xs text-slate-400 leading-relaxed">
                Authenticate to initialize your Trading OS command deck.
              </p>
            </CardHeader>
            <CardContent className="pt-4">
              <form className="space-y-4" onSubmit={onSubmit}>
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-cyan-200/70">
                    <label htmlFor="username">Identity (Email)</label>
                    <span className="text-[9px] text-cyan-500/50">REQUIRED</span>
                  </div>
                  <Input
                    id="username"
                    type="text"
                    autoComplete="username"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="trader@smartbuy.ai"
                    required
                    className="border-cyan-500/30 bg-black/60 text-cyan-100 placeholder:text-slate-600 focus-visible:border-cyan-400 focus-visible:ring-cyan-400/40"
                  />
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-cyan-200/70">
                    <label htmlFor="password">Access Key</label>
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="text-[9px] text-cyan-400/80 hover:text-cyan-300 transition-colors uppercase tracking-widest cursor-pointer"
                    >
                      {showPassword ? "Hide Key" : "Show Key"}
                    </button>
                  </div>
                  <div className="relative">
                    <Input
                      id="password"
                      type={showPassword ? "text" : "password"}
                      autoComplete="current-password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••"
                      required
                      className="border-cyan-500/30 bg-black/60 pr-10 text-cyan-100 placeholder:text-slate-600 focus-visible:border-cyan-400 focus-visible:ring-cyan-400/40"
                    />
                  </div>
                </div>

                {/* Quick Demo Fill Pill */}
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={fillDemo}
                    className="font-mono text-[10px] text-cyan-400/70 hover:text-cyan-300 transition-colors cursor-pointer flex items-center gap-1 hover:underline"
                  >
                    <span>⚡ Quick Fill Demo</span>
                  </button>
                </div>

                <Button
                  type="submit"
                  className="w-full relative isolate font-mono uppercase tracking-widest bg-gradient-to-r from-cyan-600 via-cyan-500 to-teal-500 text-black font-bold shadow-[0_0_25px_rgba(34,211,238,0.4)] hover:shadow-[0_0_40px_rgba(34,211,238,0.7)] transition-all cursor-pointer"
                  size="lg"
                  disabled={loading || booting || exitWarp}
                >
                  {loading ? (
                    <span className="flex items-center gap-2">
                      <span className="h-2 w-2 rounded-full bg-black jarvis-link-blink" />
                      Authenticating…
                    </span>
                  ) : (
                    "Enter Trading OS →"
                  )}
                </Button>
              </form>

              <div className="mt-6 pt-4 border-t border-cyan-500/15 flex items-center justify-between text-xs text-slate-400">
                <span>New Operator?</span>
                <div className="flex items-center gap-3">
                  <Link href="/register" className="font-mono text-[11px] text-cyan-300 hover:text-cyan-200 hover:underline">
                    Register Account
                  </Link>
                  <span className="text-slate-600">•</span>
                  <Link href="/" className="font-mono text-[11px] text-slate-400 hover:text-slate-200">
                    Back to Core
                  </Link>
                </div>
              </div>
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
