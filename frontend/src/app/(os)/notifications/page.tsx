"use client";

import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from "@/lib/api/trading";
import { ModulePage, EmptyState } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";
import { useWebSocket } from "@/lib/ws/useWebSocket";

export default function NotificationsPage() {
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ["notifications"], queryFn: getNotifications });

  useWebSocket("/ws/notifications", {
    onMessage: () => {
      void qc.invalidateQueries({ queryKey: ["notifications"] });
    },
  });

  const markAll = useMutation({
    mutationFn: markAllNotificationsRead,
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const markOne = useMutation({
    mutationFn: (id: string) => markNotificationRead(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["notifications"] }),
  });

  return (
    <ModulePage
      title="Notifications"
      subtitle="Pipeline alerts and system events"
      actions={
        <Button variant="secondary" size="sm" onClick={() => markAll.mutate()}>
          Mark all read
        </Button>
      }
    >
      {!list.data?.length && (
        <EmptyState title="Inbox clear" description="Approvals, fills, and risk events appear here." />
      )}
      <div className="space-y-2">
        {(list.data ?? []).map((n) => {
          const targetLink =
            (n.data as Record<string, unknown> | undefined)?.link ??
            ((n.data as Record<string, unknown> | undefined)?.payload as Record<string, unknown> | undefined)?.link ??
            (n.message?.includes("Settings") ? "/settings" : undefined);

          return (
            <Panel key={String(n.id)} className="p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-medium text-white">{n.title}</p>
                  <p className="mt-1 text-sm text-[var(--muted)]">{n.message}</p>
                  <p className="mt-2 font-mono text-[10px] text-[var(--muted)]">{n.created_at}</p>
                  {typeof targetLink === "string" && (
                    <Link
                      href={targetLink}
                      className="mt-3 inline-flex items-center text-xs font-semibold text-cyan-400 hover:text-cyan-300 hover:underline"
                    >
                      Manage LLM keys in Settings &rarr;
                    </Link>
                  )}
                </div>
                {!n.read && (
                  <Button size="sm" variant="ghost" onClick={() => markOne.mutate(String(n.id))}>
                    Mark read
                  </Button>
                )}
              </div>
            </Panel>
          );
        })}
      </div>
    </ModulePage>
  );
}
