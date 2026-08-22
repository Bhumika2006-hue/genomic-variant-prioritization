import { Button } from "@/components/ui/button";
import { WorkspaceSelector } from "@/components/WorkspaceSelector";
import { useWorkspaceData } from "@/hooks/useWorkspaceData";
import { orchestrator } from "@/lib/orchestrator";
import { FileDown, Loader2, ShieldCheck, Trash2, UserRoundCog } from "lucide-react";
import { useEffect, useState } from "react";

type AuditEvent = { id: string; action?: string; actorUid?: string; resourceType?: string; resourceId?: string; createdAt?: string; metadata?: Record<string, unknown> };

export default function Workspace() {
  const data = useWorkspaceData();
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [auditLoading, setAuditLoading] = useState(false);
  const [auditError, setAuditError] = useState<string | null>(null);

  useEffect(() => {
    if (!data.activeWorkspaceId) { setEvents([]); return; }
    let disposed = false;
    setAuditLoading(true);
    void orchestrator.listAuditEvents(data.activeWorkspaceId).then(response => {
      if (!disposed) { setEvents(response.events as AuditEvent[]); setAuditError(null); }
    }).catch(caught => {
      if (!disposed) setAuditError(caught instanceof Error ? caught.message : "The audit trail could not be loaded.");
    }).finally(() => { if (!disposed) setAuditLoading(false); });
    return () => { disposed = true; };
  }, [data.activeWorkspaceId]);

  return <div className="mx-auto max-w-5xl space-y-7"><section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-[#708177]">Workspace governance</p><h1 className="mt-1 font-serif text-4xl font-semibold tracking-[-0.035em]">Privacy is part of the protocol.</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#68736a]">Membership, exports, deletion requests, and audit visibility are tenant-scoped and role-aware. Privileged operations are handled by the authenticated orchestration service.</p></div><WorkspaceSelector workspaces={data.workspaces} activeWorkspaceId={data.activeWorkspaceId} onChange={data.setActiveWorkspaceId}/></section><div className="grid gap-5 md:grid-cols-2"><GovernanceCard icon={UserRoundCog} title="Membership and roles" copy="Owners and administrators manage membership. Analysts can create cases and submit analyses; reviewers have read-only access." action="Open membership controls"/><GovernanceCard icon={FileDown} title="Export and retention" copy="Exports include release provenance and are governed by workspace membership and case retention settings." action="Request case export"/><GovernanceCard icon={Trash2} title="Deletion controls" copy="Deletion requests are recorded in an immutable audit event and handled by a privileged backend workflow." action="Request deletion" destructive/></div><section className="rounded-2xl border border-[#d7dfd2] bg-[#f3f7f0] p-6"><div className="flex gap-3"><ShieldCheck className="mt-0.5 text-[#3d6d50]"/><div><h2 className="font-serif text-2xl font-semibold">Audit trail</h2><p className="mt-2 text-sm leading-6 text-[#52705d]">Events are scoped to the selected workspace and redact patient payloads, credentials, and other unapproved fields. Use this record to reconcile analysis submissions, exports, deletions, and retention actions.</p></div></div>{auditError && <p role="alert" className="mt-5 rounded-lg bg-[#fff5f2] px-3 py-2 text-sm text-[#9d3e35]">{auditError}</p>}{auditLoading ? <div className="mt-6 flex items-center gap-2 text-sm text-[#52705d]"><Loader2 size={16} className="animate-spin"/> Loading scoped events…</div> : events.length ? <div className="mt-6 overflow-x-auto rounded-xl border border-[#dce5d9] bg-[#fffefa]"><table className="w-full min-w-[680px] text-left text-sm"><thead className="border-b border-[#e8e2d8] bg-[#faf8f3] text-[10px] font-semibold uppercase tracking-[0.14em] text-[#7b817a]"><tr><th className="px-4 py-3">Action</th><th className="px-4 py-3">Resource</th><th className="px-4 py-3">Actor</th><th className="px-4 py-3">Recorded</th></tr></thead><tbody>{events.map(event => <tr key={event.id} className="border-b border-[#f0ece5] last:border-0"><td className="px-4 py-3 font-medium text-[#345846]">{event.action || "Unknown event"}</td><td className="px-4 py-3 text-[#5d685f]">{event.resourceType || "—"} <span className="font-mono text-xs text-[#7d877f]">{event.resourceId || ""}</span></td><td className="px-4 py-3 font-mono text-xs text-[#6d756e]">{event.actorUid ? `${event.actorUid.slice(0, 10)}…` : "—"}</td><td className="px-4 py-3 text-[#5d685f]">{event.createdAt ? new Date(event.createdAt).toLocaleString() : "—"}</td></tr>)}</tbody></table></div> : <div className="mt-6 rounded-xl border border-dashed border-[#cdd9cc] bg-[#fbfdf9] px-5 py-8 text-center text-sm text-[#6d756e]">No audit events have been recorded for this workspace yet.</div>}</section></div>;
}

function GovernanceCard({ icon: Icon, title, copy, action, destructive }: { icon: typeof UserRoundCog; title: string; copy: string; action: string; destructive?: boolean }) { return <article className="rounded-2xl border border-[#ded8ce] bg-[#fffefa] p-5"><Icon className={destructive ? "text-[#a6473f]" : "text-[#668573]"} size={19}/><h2 className="mt-4 font-serif text-2xl font-semibold">{title}</h2><p className="mt-2 text-sm leading-6 text-[#647066]">{copy}</p><Button variant="outline" disabled className="mt-5 text-xs">{action}</Button><p className="mt-2 text-[11px] text-[#7c837d]">Available after privileged workflow deployment.</p></article>; }
