import { Workspace } from "@/lib/orchestrator";
import { ChevronDown, Layers3 } from "lucide-react";

export function WorkspaceSelector({ workspaces, activeWorkspaceId, onChange }: { workspaces: Workspace[]; activeWorkspaceId: string | null; onChange: (id: string) => void }) {
  if (!workspaces.length) return <div className="flex items-center gap-2 rounded-lg border border-dashed border-[#d9d3c9] px-3 py-2 text-xs text-[#778078]"><Layers3 size={15} /> Create a workspace to begin.</div>;
  return <label className="relative block"><span className="sr-only">Active workspace</span><select value={activeWorkspaceId ?? ""} onChange={event => onChange(event.target.value)} className="appearance-none rounded-lg border border-[#dfd9cf] bg-[#fffefa] py-2 pl-3 pr-8 text-sm font-medium text-[#35453b] shadow-sm outline-none transition-shadow focus:ring-2 focus:ring-[#567c67]">{workspaces.map(workspace => <option value={workspace.id} key={workspace.id}>{workspace.name} · {workspace.role}</option>)}</select><ChevronDown size={14} className="pointer-events-none absolute right-2.5 top-2.5 text-[#6d756e]" /></label>;
}

