import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { WorkspaceSelector } from "@/components/WorkspaceSelector";
import { useWorkspaceData } from "@/hooks/useWorkspaceData";
import { Archive, ArrowRight, FilePlus2, Loader2, Plus, ShieldAlert, Trash2 } from "lucide-react";
import { FormEvent, useState } from "react";
import { useLocation } from "wouter";

export default function Cases() {
  const [, navigate] = useLocation();
  const data = useWorkspaceData();
  const [showCreate, setShowCreate] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [retentionDays, setRetentionDays] = useState("365");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const canDelete = data.activeWorkspace?.role === "owner" || data.activeWorkspace?.role === "admin";

  const createCase = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await data.createCase({ name, description: description || undefined, retentionDays: Number(retentionDays) });
      setName("");
      setDescription("");
      setShowCreate(false);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The case could not be created.");
    } finally {
      setSaving(false);
    }
  };

  const deleteCase = (id: string, label: string) => {
    if (!window.confirm(`Delete ${label} and its analyses? This cannot be undone.`)) return;
    void data.deleteCase(id).catch(caught => setError(caught instanceof Error ? caught.message : "The case could not be deleted."));
  };

  return <div className="space-y-7">
    <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div><p className="text-xs font-semibold uppercase tracking-[0.15em] text-[#708177]">Case registry</p><h1 className="mt-1 font-serif text-4xl font-semibold tracking-[-0.035em]">Cases are controlled evidence containers.</h1><p className="mt-2 max-w-2xl text-sm leading-6 text-[#68736a]">Each case scopes its variants, phenotype evidence, analysis history, retention policy, exports, and immutable audit trail to a single workspace.</p></div>
      <div className="flex flex-wrap items-center gap-2"><WorkspaceSelector workspaces={data.workspaces} activeWorkspaceId={data.activeWorkspaceId} onChange={data.setActiveWorkspaceId} onCreate={data.createWorkspace}/><Button onClick={() => setShowCreate(value => !value)} disabled={!data.activeWorkspaceId} className="bg-[#2f5b4a] hover:bg-[#254938]"><Plus size={16} /> New case</Button></div>
    </section>
    {data.error && <div className="rounded-xl border border-[#efd1ca] bg-[#fff5f2] px-4 py-3 text-sm text-[#9d3e35]"><ShieldAlert className="mr-2 inline" size={16}/>{data.error}</div>}
    {showCreate && <form onSubmit={createCase} className="grid gap-4 rounded-2xl border border-[#ded8ce] bg-[#fffefa] p-5 shadow-sm lg:grid-cols-[1fr_1fr_auto]"><div className="space-y-1.5"><Label htmlFor="case-name">Case label</Label><Input id="case-name" value={name} onChange={event => setName(event.target.value)} required maxLength={160} placeholder="e.g. Family 023, proband" /></div><div className="space-y-1.5"><Label htmlFor="retention">Retention (days)</Label><Input id="retention" value={retentionDays} type="number" min="1" max="3650" onChange={event => setRetentionDays(event.target.value)} required /></div><div className="flex items-end gap-2"><Button type="submit" disabled={saving} className="bg-[#2f5b4a] hover:bg-[#254938]">{saving && <Loader2 size={15} className="animate-spin"/>} Create case</Button><Button type="button" variant="outline" onClick={() => setShowCreate(false)}>Cancel</Button></div><div className="space-y-1.5 lg:col-span-2"><Label htmlFor="case-description">Research note <span className="font-normal text-muted-foreground">(optional)</span></Label><Textarea id="case-description" value={description} onChange={event => setDescription(event.target.value)} maxLength={2000} placeholder="Record protocol context without direct identifiers." /></div>{error && <p role="alert" className="lg:col-span-3 text-sm text-[#9d3e35]">{error}</p>}</form>}
    {data.loading ? <div className="grid place-items-center rounded-2xl border border-dashed border-[#ded8ce] py-20 text-[#6d756e]"><Loader2 className="animate-spin"/></div> : !data.activeWorkspace ? <EmptyWorkspace onCreated={data.createWorkspace}/> : !data.cases.length ? <EmptyCaseList onCreate={() => setShowCreate(true)}/> : <CaseRegistry cases={data.cases} canDelete={canDelete} onAnalyze={id => navigate(`/cases/${id}/analysis`)} onDelete={deleteCase}/>} 
  </div>;
}

type CaseItem = ReturnType<typeof useWorkspaceData>["cases"][number];
function CaseRegistry({ cases, canDelete, onAnalyze, onDelete }: { cases: CaseItem[]; canDelete: boolean; onAnalyze: (id: string) => void; onDelete: (id: string, label: string) => void }) {
  return <>
    <div className="space-y-3 sm:hidden">{cases.map(item => <article key={item.id} className="rounded-2xl border border-[#ded8ce] bg-[#fffefa] p-4 shadow-sm"><div className="flex items-start justify-between gap-3"><div className="min-w-0"><h2 className="break-words font-serif text-xl font-semibold text-[#33453a]">{item.name}</h2><p className="mt-1 break-words text-xs leading-5 text-[#748078]">{item.description || "No research note recorded."}</p></div><span className="shrink-0 rounded-full bg-[#e6eee5] px-2 py-1 text-[11px] font-semibold capitalize text-[#345846]">{item.status}</span></div><dl className="mt-4 grid grid-cols-2 gap-3 border-t border-[#eee9df] pt-3 text-xs"><div><dt className="font-semibold uppercase tracking-[0.12em] text-[#8b918b]">Retention</dt><dd className="mt-1 text-[#5d685f]">{item.retentionDays ?? 365} days</dd></div><div><dt className="font-semibold uppercase tracking-[0.12em] text-[#8b918b]">Updated</dt><dd className="mt-1 text-[#5d685f]">{item.updatedAt ? new Date(item.updatedAt).toLocaleDateString() : "—"}</dd></div></dl><div className="mt-4 flex flex-wrap gap-2"><Button size="sm" variant="outline" onClick={() => onAnalyze(item.id)}>Analyze <ArrowRight size={14}/></Button>{canDelete && <Button size="sm" variant="outline" aria-label={`Delete ${item.name}`} onClick={() => onDelete(item.id, item.name)}><Trash2 size={14}/><span className="sr-only">Delete</span></Button>}</div></article>)}</div>
    <div className="hidden overflow-hidden rounded-2xl border border-[#ded8ce] bg-[#fffefa] sm:block"><div className="overflow-x-auto"><table className="w-full min-w-[720px] text-left"><thead className="border-b border-[#e8e2d8] bg-[#faf8f3] text-[10px] font-semibold uppercase tracking-[0.14em] text-[#7b817a]"><tr><th className="px-5 py-3">Case</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Retention</th><th className="px-5 py-3">Updated</th><th className="px-5 py-3"></th></tr></thead><tbody>{cases.map(item => <tr key={item.id} className="border-b border-[#f0ece5] last:border-0"><td className="px-5 py-4"><p className="font-semibold text-[#33453a]">{item.name}</p><p className="mt-0.5 max-w-md truncate text-xs text-[#748078]">{item.description || "No research note recorded."}</p></td><td className="px-5 py-4"><span className="rounded-full bg-[#e6eee5] px-2 py-1 text-xs font-semibold capitalize text-[#345846]">{item.status}</span></td><td className="px-5 py-4 text-sm text-[#5d685f]">{item.retentionDays ?? 365} days</td><td className="px-5 py-4 text-sm text-[#5d685f]">{item.updatedAt ? new Date(item.updatedAt).toLocaleDateString() : "—"}</td><td className="px-5 py-4 text-right"><div className="flex justify-end gap-2"><Button size="sm" variant="outline" onClick={() => onAnalyze(item.id)}>Analyze <ArrowRight size={14}/></Button>{canDelete && <Button size="sm" variant="outline" aria-label={`Delete ${item.name}`} onClick={() => onDelete(item.id, item.name)}><Trash2 size={14}/></Button>}</div></td></tr>)}</tbody></table></div></div>
  </>;
}

function EmptyCaseList({ onCreate }: { onCreate: () => void }) { return <div className="rounded-2xl border border-dashed border-[#dcd6cc] bg-[#fbfaf7] px-6 py-20 text-center"><Archive className="mx-auto text-[#7b9280]"/><h2 className="mt-4 font-serif text-2xl font-semibold">No cases yet</h2><p className="mx-auto mt-2 max-w-md text-sm leading-6 text-[#6d756e]">Create a workspace-scoped case before collecting variants or phenotypes. The first analysis is unavailable until a case exists.</p><Button onClick={onCreate} className="mt-5 bg-[#2f5b4a] hover:bg-[#254938]"><FilePlus2 size={16}/> Create the first case</Button></div>; }

function EmptyWorkspace({ onCreated }: { onCreated: (name: string) => Promise<unknown> }) {
  const [name, setName] = useState(""); const [saving, setSaving] = useState(false); const [error, setError] = useState<string | null>(null);
  const submit = async (event: FormEvent) => { event.preventDefault(); setSaving(true); setError(null); try { await onCreated(name); } catch (caught) { setError(caught instanceof Error ? caught.message : "Workspace could not be created."); } finally { setSaving(false); } };
  return <div className="mx-auto max-w-lg rounded-2xl border border-[#ded8ce] bg-[#fffefa] p-7 shadow-sm"><p className="text-xs font-semibold uppercase tracking-[0.15em] text-[#708177]">Required first step</p><h2 className="mt-2 font-serif text-3xl font-semibold tracking-[-0.03em]">Create an isolated workspace</h2><p className="mt-2 text-sm leading-6 text-[#68736a]">Workspace membership is evaluated before case, phenotype, analysis, export, or audit access.</p><form onSubmit={submit} className="mt-5 space-y-3"><div className="space-y-1.5"><Label htmlFor="workspace-name">Workspace name</Label><Input id="workspace-name" value={name} onChange={event => setName(event.target.value)} required minLength={2} maxLength={100} placeholder="e.g. Northstar Research"/></div>{error && <p role="alert" className="text-sm text-[#9d3e35]">{error}</p>}<Button disabled={saving} className="w-full bg-[#2f5b4a] hover:bg-[#254938]">{saving && <Loader2 className="animate-spin" size={15}/>} Create protected workspace</Button></form></div>;
}
