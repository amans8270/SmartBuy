"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { motion } from "framer-motion";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuthStore } from "@/stores/auth-store";
import { ApiError } from "@/lib/api/client";

const LandingScene = dynamic(
  () =>
    import("@/components/cinematic/landing-scene").then((m) => m.LandingScene),
  { ssr: false },
);

export default function RegisterPage() {
  const router = useRouter();
  const register = useAuthStore((s) => s.register);
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);

  // Password strength calculation
  const hasMinLength = password.length >= 8;
  const hasNumber = /\d/.test(password);
  const hasLetter = /[a-zA-Z]/.test(password);
  const strengthScore = [hasMinLength, hasNumber, hasLetter].filter(Boolean).length;

  const fillRandomOperator = () => {
    const randomId = Math.floor(1000 + Math.random() * 9000);
    setEmail(`operator_${randomId}@smartbuy.ai`);
    setUsername(`operator_${randomId}`);
    setPassword("SmartBuy@2026!");
    toast.info("Generated test operator credentials");
  };

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await register({
        email: email.trim(),
        username: username.trim() || undefined,
        password,
      });
      toast.success("Operator account provisioned! Please authenticate.");
      router.replace("/login");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Registration failed");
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
          <span>PROVISIONING // NEW_OPERATOR</span>
        </div>
        <div className="hidden sm:flex items-center gap-4">
          <span className="text-cyan-500/40">AUTH PROTOCOL v1</span>
          <span>CONSTITUTION ENFORCED</span>
        </div>
      </div>

      <div className="relative z-10 flex min-h-screen items-center justify-center px-4 py-12">
        <motion.div
          initial={{ opacity: 0, y: 20, scale: 0.95 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
          className="w-full max-w-md"
        >
          <Card className="relative overflow-hidden border-cyan-400/30 bg-black/70 shadow-[0_0_90px_rgba(34,211,238,0.22)] backdrop-blur-2xl">
            {/* Top scanning bar animation */}
            <div className="absolute top-0 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-cyan-400 to-transparent jarvis-sweep" />

            <CardHeader className="space-y-2 pb-2">
              <div className="flex items-center justify-between">
                <p className="font-mono text-[10px] font-bold uppercase tracking-[0.45em] text-cyan-400">
                  Jarvis · Account Provisioning
                </p>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[9px] text-emerald-300">
                  PAPER SAFE
                </span>
              </div>
              <CardTitle className="text-2xl font-bold tracking-tight text-cyan-50">
                Register Operator
              </CardTitle>
              <p className="text-xs text-slate-400 leading-relaxed">
                Create a new operator identity to manage risk parameters and strategies.
              </p>
            </CardHeader>

            <CardContent className="pt-4">
              <form className="space-y-4" onSubmit={onSubmit}>
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-cyan-200/70">
                    <label htmlFor="email">Operator Email</label>
                    <span className="text-[9px] text-cyan-500/50">REQUIRED</span>
                  </div>
                  <Input
                    id="email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="trader@smartbuy.ai"
                    required
                    className="border-cyan-500/30 bg-black/60 text-cyan-100 placeholder:text-slate-600 focus-visible:border-cyan-400 focus-visible:ring-cyan-400/40"
                  />
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-cyan-200/70">
                    <label htmlFor="username">Username Handle</label>
                    <span className="text-[9px] text-cyan-500/30">OPTIONAL</span>
                  </div>
                  <Input
                    id="username"
                    type="text"
                    autoComplete="username"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    placeholder="e.g. quantum_trader"
                    className="border-cyan-500/30 bg-black/60 text-cyan-100 placeholder:text-slate-600 focus-visible:border-cyan-400 focus-visible:ring-cyan-400/40"
                  />
                </div>

                <div className="space-y-1.5">
                  <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-cyan-200/70">
                    <label htmlFor="password">Access Key (Password)</label>
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="text-[9px] text-cyan-400/80 hover:text-cyan-300 transition-colors uppercase tracking-widest cursor-pointer"
                    >
                      {showPassword ? "Hide Key" : "Show Key"}
                    </button>
                  </div>
                  <Input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 8 characters"
                    required
                    minLength={8}
                    className="border-cyan-500/30 bg-black/60 text-cyan-100 placeholder:text-slate-600 focus-visible:border-cyan-400 focus-visible:ring-cyan-400/40"
                  />

                  {/* Password strength indicator */}
                  {password.length > 0 && (
                    <div className="space-y-1 pt-1">
                      <div className="flex h-1 gap-1 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className={`h-full transition-all duration-300 ${
                            strengthScore === 1
                              ? "w-1/3 bg-rose-500"
                              : strengthScore === 2
                              ? "w-2/3 bg-amber-400"
                              : "w-full bg-emerald-400"
                          }`}
                        />
                      </div>
                      <div className="flex justify-between font-mono text-[9px] text-slate-400">
                        <span>Strength: {strengthScore === 1 ? "Weak" : strengthScore === 2 ? "Moderate" : "Strong"}</span>
                        <span>{password.length}/8 chars</span>
                      </div>
                    </div>
                  )}
                </div>

                {/* Quick Auto-generate Button */}
                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={fillRandomOperator}
                    className="font-mono text-[10px] text-cyan-400/70 hover:text-cyan-300 transition-colors cursor-pointer flex items-center gap-1 hover:underline"
                  >
                    <span>🎲 Generate Random Credentials</span>
                  </button>
                </div>

                <Button
                  type="submit"
                  className="w-full relative isolate font-mono uppercase tracking-widest bg-gradient-to-r from-cyan-600 via-cyan-500 to-teal-500 text-black font-bold shadow-[0_0_25px_rgba(34,211,238,0.4)] hover:shadow-[0_0_40px_rgba(34,211,238,0.7)] transition-all cursor-pointer"
                  size="lg"
                  disabled={loading}
                >
                  {loading ? (
                    <span className="flex items-center gap-2">
                      <span className="h-2 w-2 rounded-full bg-black jarvis-link-blink" />
                      Provisioning Account…
                    </span>
                  ) : (
                    "Provision Operator →"
                  )}
                </Button>
              </form>

              <div className="mt-6 pt-4 border-t border-cyan-500/15 flex items-center justify-between text-xs text-slate-400">
                <span>Already registered?</span>
                <div className="flex items-center gap-3">
                  <Link href="/login" className="font-mono text-[11px] text-cyan-300 hover:text-cyan-200 hover:underline">
                    Log In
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
    </div>
  );
}
