"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { apiRequest } from "@/lib/api/client";
import { getPaperAccount } from "@/lib/api/trading";
import { ModulePage } from "@/components/trading/module-page";
import { Panel } from "@/components/ui/panel";
import { Button } from "@/components/ui/button";

export default function PaperPage() {
  const qc = useQueryClient();
  const account = useQuery({ queryKey: ["paper", "account"], queryFn: getPaperAccount });
  const history = useQuery({
    queryKey: ["paper", "history"],
    queryFn: () => apiRequest<unknown[]>("/paper-trading/history"),
  });
  const reset = useMutation({
    mutationFn: () => apiRequest("/paper-trading/reset", { method: "POST", body: {} }),
    onSuccess: () => {
      toast.success("Paper account reset");
      void qc.invalidateQueries({ queryKey: ["paper"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  return (
    <ModulePage
      title="Paper Trading"
      subtitle="Default safe mode — practice the full pipeline without live capital."
      actions={
        <Button
          variant="danger"
          size="sm"
          disabled={reset.isPending}
          onClick={() => {
            if (window.confirm("Reset paper account?")) reset.mutate();
          }}
        >
          Reset account
        </Button>
      }
    >
      <Panel className="p-4">
        <pre className="overflow-auto font-mono text-xs text-[var(--muted)]">
          {JSON.stringify(account.data ?? {}, null, 2)}
        </pre>
      </Panel>
      <Panel className="p-4">
        <h3 className="mb-2 text-sm font-semibold">History</h3>
        <pre className="max-h-96 overflow-auto font-mono text-xs text-[var(--muted)]">
          {JSON.stringify(history.data ?? [], null, 2)}
        </pre>
      </Panel>
    </ModulePage>
  );
}
