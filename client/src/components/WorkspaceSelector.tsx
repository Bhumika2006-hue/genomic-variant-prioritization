import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Workspace } from "@/lib/orchestrator";
import { ChevronDown, Layers3, Loader2, Plus } from "lucide-react";
import { FormEvent, useState } from "react";

export function normalizeWorkspaceName(value: string) {
  return value.trim().replace(/\s+/g, " ");
}

export function isWorkspaceNameValid(value: string) {
  const normalized = normalizeWorkspaceName(value);
  return normalized.length >= 2 && normalized.length <= 120;
}

export function WorkspaceSelector({ workspaces, activeWorkspaceId, onChange, onCreate }: { workspaces: Workspace[]; activeWorkspaceId: string | null; onChange: (id: string) => void; onCreate?: (name: string) => Promise<unknown> }) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const canCreate = Boolean(onCreate);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    const normalized = normalizeWorkspaceName(name);
    if (!isWorkspaceNameValid(normalized) || !onCreate) {
      setError("Enter a workspace name between 2 and 120 characters.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await onCreate(normalized);
      setName("");
      setOpen(false);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The workspace could not be created.");
    } finally {
      setSaving(false);
    }
  };

  return <div className="flex flex-wrap items-center gap-2">{workspaces.length ? <label className="relative block"><span className="sr-only">Active workspace</span><select value={activeWorkspaceId ?? ""} onChange={event => onChange(event.target.value)} className="appearance-none rounded-lg border border-[#dfd9cf] bg-[#fffefa] py-2 pl-3 pr-8 text-sm font-medium text-[#35453b] shadow-sm outline-none transition-shadow focus:ring-2 focus:ring-[#567c67]">{workspaces.map(workspace => <option value={workspace.id} key={workspace.id}>{workspace.name} · {workspace.role}</option>)}</select><ChevronDown size={14} className="pointer-events-none absolute right-2.5 top-2.5 text-[#6d756e]" /></label> : <div className="flex items-center gap-2 rounded-lg border border-dashed border-[#d9d3c9] bg-[#fffefa] px-3 py-2 text-xs text-[#647066]"><Layers3 size={15} /> No workspace selected</div>}{canCreate && <Dialog open={open} onOpenChange={setOpen}><DialogTrigger asChild><Button type="button" size="sm" variant={workspaces.length ? "outline" : "default"} className={workspaces.length ? "" : "bg-[#2f5b4a] hover:bg-[#254938]"}><Plus size={15} /> Create workspace</Button></DialogTrigger><DialogContent className="border-[#ded8ce] bg-[#fffefa] text-[#27302c]"><DialogHeader><DialogTitle className="font-serif text-2xl">Start a protected workspace</DialogTitle><DialogDescription className="leading-6 text-[#68736a]">Choose a clear name for the research team or review group that will own its cases and evidence records.</DialogDescription></DialogHeader><form onSubmit={create} className="space-y-4"><div className="space-y-1.5"><Label htmlFor="workspace-name">Workspace name</Label><Input id="workspace-name" value={name} onChange={event => setName(event.target.value)} placeholder="e.g. Northstar Research" minLength={2} maxLength={120} autoFocus required /></div>{error && <p role="alert" className="rounded-lg bg-[#fff2ef] px-3 py-2 text-sm text-[#9d3e35]">{error}</p>}<DialogFooter><Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button><Button type="submit" disabled={saving} className="bg-[#2f5b4a] hover:bg-[#254938]">{saving && <Loader2 size={15} className="animate-spin"/>} Create workspace</Button></DialogFooter></form></DialogContent></Dialog>}</div>;
}
