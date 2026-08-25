import { firebaseAuth } from "@/lib/firebase";

export type VariantInput = {
  gene: string;
  transcript: string;
  proteinPosition: number;
  referenceAminoAcid: string;
  alternateAminoAcid: string;
  genomeBuild?: "GRCh37" | "GRCh38";
};

export type AnalysisRequest = {
  contractVersion: "1.0";
  workspaceId: string;
  caseId: string;
  idempotencyKey: string;
  variants: VariantInput[];
  hpoTerms: string[];
};

export type ModalityAvailability = {
  structure: "available" | "missing" | "low_confidence";
  conservation: "available" | "missing";
  phenotype: "available" | "missing";
  inferencePath: "multimodal" | "sequence_only";
};

export type RankedVariant = {
  variantKey: string;
  gene: string;
  pathogenicityProbability: number;
  uncertainty: { epistemic: number | null; aleatoric: number | null; ood: boolean; calibratedInterval: [number, number] | null; limitation?: string };
  ddg: { estimate: number | null; interval: [number, number] | null };
  modeOfAction: Array<{ label: string; probability: number }>;
  modalities: ModalityAvailability;
  evidence: Array<{ label: string; value: string; direction: "supports" | "limits" | "neutral" }>;
  attribution: Array<{ feature: string; contribution: number; validated: boolean }>;
  counterfactuals: Array<{ change: string; feasibility: "validated" | "illustrative" }>;
  provenance: { modelRelease: string; datasetRelease: string; normalizationVersion: string; generatedAt: string };
};

export type AnalysisResult = {
  analysisId: string;
  status: "queued" | "running" | "succeeded" | "failed";
  expertReviewRequired: true;
  modelRelease?: string | null;
  datasetRelease?: string | null;
  safety?: { expertReviewRequired: true; message: string };
  result?: { rankedVariants?: RankedVariant[] } | null;
  errorCode?: string | null;
};

export type Workspace = { id: string; name: string; role: "owner" | "admin" | "analyst" | "reviewer"; createdAt?: string };
export type CaseRecord = { id: string; name: string; description?: string | null; status: "draft" | "active" | "archived"; retentionDays?: number; createdAt?: string; updatedAt?: string };
export type ReviewerInvitation = { id: string; email: string; role: "reviewer"; status: "pending" | "accepted" | "revoked"; createdAt?: string; expiresAt?: string; acceptedAt?: string; revokedAt?: string };
export type OrganizationContactInput = { organization: string; name: string; email: string; message: string; consent: true };
export type OrganizationContactRequest = { id: string; organization: string; name: string; email: string; message: string; status: "received" | "reviewed" | "archived"; createdAt?: string; updatedAt?: string };

function apiBaseUrl(): string {
  const baseUrl = import.meta.env.VITE_ORCHESTRATOR_BASE_URL;
  if (!baseUrl) throw new Error("The secure analysis service is not configured for this environment.");
  return baseUrl.replace(/\/$/, "");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const user = firebaseAuth.currentUser;
  if (!user) throw new Error("Sign in is required before accessing protected analysis data.");

  const token = await user.getIdToken();
  const response = await fetch(`${apiBaseUrl()}${path}`, {
    ...options,
    headers: {
      "x-locus-id-token": `Bearer ${token}`,
      "content-type": "application/json",
      ...options.headers,
    },
  });

  if (!response.ok) {
    const detail = await response.json().catch(() => null) as { detail?: string } | null;
    throw new Error(detail?.detail ?? "The protected analysis service could not complete this request.");
  }

  return response.json() as Promise<T>;
}

export const orchestrator = {
  listWorkspaces: () => request<{ workspaces: Workspace[] }>("/v1/workspaces"),
  createWorkspace: (name: string) => request<Workspace>("/v1/workspaces", { method: "POST", body: JSON.stringify({ name }) }),
  listCases: (workspaceId: string) => request<{ cases: CaseRecord[] }>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/cases`),
  createCase: (workspaceId: string, input: { name: string; description?: string; retentionDays: number }) => request<CaseRecord>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/cases`, { method: "POST", body: JSON.stringify(input) }),
  createAnalysis: (payload: AnalysisRequest) => request<AnalysisResult>("/v1/analyses", { method: "POST", body: JSON.stringify(payload) }),
  getAnalysis: (workspaceId: string, analysisId: string) => request<AnalysisResult>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/analyses/${encodeURIComponent(analysisId)}`),
  exportAnalysis: (workspaceId: string, analysisId: string) => request<Record<string, unknown>>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/analyses/${encodeURIComponent(analysisId)}/export`),
  deleteCase: (workspaceId: string, caseId: string) => request<{ deleted: boolean; caseId: string; deletedAnalysisCount: number }>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/cases/${encodeURIComponent(caseId)}`, { method: "DELETE" }),
  listAuditEvents: (workspaceId: string) => request<{ events: Array<Record<string, unknown>> }>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/audit-events`),
  listReviewerInvitations: (workspaceId: string) => request<{ invitations: ReviewerInvitation[] }>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/reviewer-invitations`),
  createReviewerInvitation: (workspaceId: string, input: { email: string; expiresInDays: number }) => request<{ invitationId: string; email: string; role: "reviewer"; status: "pending"; expiresAt: string; acceptanceCode: string; safety: string }>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/reviewer-invitations`, { method: "POST", body: JSON.stringify(input) }),
  revokeReviewerInvitation: (workspaceId: string, invitationId: string) => request<{ invitationId: string; revoked: true }>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/reviewer-invitations/${encodeURIComponent(invitationId)}/revoke`, { method: "POST", body: "{}" }),
  redeemReviewerInvitation: (workspaceId: string, invitationId: string, code: string) => request<{ workspaceId: string; role: "reviewer"; accepted: true; safety: string }>(`/v1/workspaces/${encodeURIComponent(workspaceId)}/reviewer-invitations/${encodeURIComponent(invitationId)}/redeem`, { method: "POST", body: JSON.stringify({ code }) }),
  getRelease: () => request<Record<string, unknown>>("/v1/releases"),
  submitOrganizationContact: (input: OrganizationContactInput) => request<{ requestId: string; received: true; message: string }>("/v1/contact-requests", { method: "POST", body: JSON.stringify(input) }),
  listOrganizationContactRequests: () => request<{ requests: OrganizationContactRequest[] }>("/v1/contact-requests"),
  updateOrganizationContactRequest: (requestId: string, status: "reviewed" | "archived") => request<{ requestId: string; status: "reviewed" | "archived" }>(`/v1/contact-requests/${encodeURIComponent(requestId)}/status`, { method: "POST", body: JSON.stringify({ status }) }),
};
