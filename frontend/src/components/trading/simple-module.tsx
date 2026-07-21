"use client";

import { useQuery } from "@tanstack/react-query";
import { ModulePage, EmptyState } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { apiRequest } from "@/lib/api/client";

export function SimpleModulePage({
  title,
  subtitle,
  queryKey,
  path,
  emptyTitle,
  emptyDescription,
}: {
  title: string;
  subtitle: string;
  queryKey: string[];
  path: string;
  emptyTitle?: string;
  emptyDescription?: string;
}) {
  const q = useQuery({
    queryKey,
    queryFn: () => apiRequest<unknown>(path),
    retry: 1,
  });

  return (
    <ModulePage title={title} subtitle={subtitle}>
      {q.isLoading && (
        <Panel className="p-8 text-center text-sm text-[var(--muted)]">Loading…</Panel>
      )}
      {q.isError && (
        <EmptyState
          title={emptyTitle ?? "Data unavailable"}
          description={
            emptyDescription ??
            "Backend returned an error or the endpoint is empty. The OS shell is ready — connect live feeds when the API is up."
          }
        />
      )}
      {q.data !== undefined && !q.isError && (
        <Panel className="p-4">
          <pre className="max-h-[70vh] overflow-auto whitespace-pre-wrap break-all font-mono text-xs text-[var(--muted)]">
            {JSON.stringify(q.data, null, 2)}
          </pre>
        </Panel>
      )}
    </ModulePage>
  );
}
