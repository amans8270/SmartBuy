"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Sidebar } from "@/components/shell/sidebar";
import { Topbar } from "@/components/shell/topbar";
import { getUnreadCount } from "@/lib/api/trading";
import { useAuthStore } from "@/stores/auth-store";
import { useUiStore } from "@/stores/ui-store";

export function OsShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const hydrated = useAuthStore((s) => s.hydrated);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const setConnectionLabel = useUiStore((s) => s.setConnectionLabel);

  useEffect(() => {
    if (hydrated && !isAuthenticated) {
      router.replace("/login");
    }
  }, [hydrated, isAuthenticated, router]);

  const { data: unreadRaw } = useQuery({
    queryKey: ["notifications", "unread"],
    queryFn: getUnreadCount,
    enabled: isAuthenticated,
    refetchInterval: 30_000,
  });

  useEffect(() => {
    const onOnline = () => setConnectionLabel("online");
    const onOffline = () => setConnectionLabel("offline");
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    setConnectionLabel(navigator.onLine ? "online" : "offline");
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, [setConnectionLabel]);

  const unread =
    typeof unreadRaw === "number"
      ? unreadRaw
      : typeof unreadRaw === "object" && unreadRaw && "count" in unreadRaw
        ? Number((unreadRaw as { count: number }).count)
        : 0;

  if (!hydrated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[var(--background)] text-[var(--muted)]">
        <p className="font-mono text-xs tracking-[0.3em]">LOADING SESSION…</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  return (
    <motion.div
      className="flex h-screen overflow-hidden bg-[var(--background)] text-[var(--foreground)]"
      initial={{ opacity: 0, filter: "blur(10px)", scale: 1.02 }}
      animate={{ opacity: 1, filter: "blur(0px)", scale: 1 }}
      transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
    >
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar unread={unread} />
        <main className="flex-1 overflow-y-auto p-4 md:p-6">{children}</main>
      </div>
    </motion.div>
  );
}
