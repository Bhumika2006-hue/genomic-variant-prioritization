import { CaseRecord, orchestrator, Workspace } from "@/lib/orchestrator";
import { useCallback, useEffect, useState } from "react";

const ACTIVE_WORKSPACE_KEY = "locus.active-workspace";

export function useWorkspaceData() {
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeWorkspaceId, setActiveWorkspaceIdState] = useState<string | null>(() => sessionStorage.getItem(ACTIVE_WORKSPACE_KEY));
  const [cases, setCases] = useState<CaseRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const activeWorkspace = workspaces.find(workspace => workspace.id === activeWorkspaceId) ?? null;

  const setActiveWorkspaceId = useCallback((workspaceId: string | null) => {
    setActiveWorkspaceIdState(workspaceId);
    if (workspaceId) sessionStorage.setItem(ACTIVE_WORKSPACE_KEY, workspaceId); else sessionStorage.removeItem(ACTIVE_WORKSPACE_KEY);
  }, []);

  const refreshWorkspaces = useCallback(async () => {
    setLoading(true);
    try {
      const response = await orchestrator.listWorkspaces();
      setWorkspaces(response.workspaces);
      const selected = response.workspaces.some(workspace => workspace.id === activeWorkspaceId) ? activeWorkspaceId : response.workspaces[0]?.id ?? null;
      setActiveWorkspaceId(selected);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Workspace data could not be loaded.");
    } finally { setLoading(false); }
  }, [activeWorkspaceId, setActiveWorkspaceId]);

  const refreshCases = useCallback(async (workspaceId: string | null = activeWorkspaceId) => {
    if (!workspaceId) { setCases([]); return; }
    try {
      const response = await orchestrator.listCases(workspaceId);
      setCases(response.cases);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Cases could not be loaded.");
    }
  }, [activeWorkspaceId]);

  useEffect(() => { void refreshWorkspaces(); }, [refreshWorkspaces]);
  useEffect(() => { void refreshCases(activeWorkspaceId); }, [activeWorkspaceId, refreshCases]);

  const createWorkspace = useCallback(async (name: string) => {
    const workspace = await orchestrator.createWorkspace(name);
    setWorkspaces(previous => [...previous, workspace]);
    setActiveWorkspaceId(workspace.id);
    return workspace;
  }, [setActiveWorkspaceId]);

  const createCase = useCallback(async (input: { name: string; description?: string; retentionDays: number }) => {
    if (!activeWorkspaceId) throw new Error("Select a workspace before creating a case.");
    const created = await orchestrator.createCase(activeWorkspaceId, input);
    setCases(previous => [created, ...previous]);
    return created;
  }, [activeWorkspaceId]);

  const deleteCase = useCallback(async (caseId: string) => {
    if (!activeWorkspaceId) throw new Error("Select a workspace before deleting a case.");
    await orchestrator.deleteCase(activeWorkspaceId, caseId);
    await refreshCases(activeWorkspaceId);
  }, [activeWorkspaceId, refreshCases]);

  return { workspaces, activeWorkspace, activeWorkspaceId, setActiveWorkspaceId, cases, loading, error, refreshWorkspaces, refreshCases, createWorkspace, createCase, deleteCase };
}

