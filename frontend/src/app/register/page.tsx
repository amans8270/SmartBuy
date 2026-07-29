"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { toast } from "sonner";

export default function RegisterPage() {
  const router = useRouter();

  useEffect(() => {
    toast.info("Self-registration is disabled. Single-operator access active.");
    router.replace("/login");
  }, [router]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#02040a] text-cyan-200 font-mono text-sm">
      Redirecting to Operator Login…
    </div>
  );
}
