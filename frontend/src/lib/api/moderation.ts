import { apiClient } from "./client";
import type {
  ModerationAlert,
  ModerationDecision,
  ModerationOutcome,
  ModerationPolicy,
  PaginatedResponse,
  ReviewQueueItem,
} from "@/types";

// ── Review Queue ──────────────────────────────────────────────────────────────

export async function getReviewQueue(params: {
  severity?: string;
  page?: number;
  page_size?: number;
}): Promise<PaginatedResponse<ReviewQueueItem>> {
  const response = await apiClient.get<PaginatedResponse<ReviewQueueItem>>(
    "/moderation/queue",
    { params }
  );
  return response.data;
}

export async function assignQueueItem(itemId: string): Promise<void> {
  await apiClient.post(`/moderation/queue/${itemId}/assign`);
}

// ── Decisions ─────────────────────────────────────────────────────────────────

export async function submitReview(
  videoId: string,
  outcome: ModerationOutcome,
  notes?: string
): Promise<ModerationDecision> {
  const response = await apiClient.post<ModerationDecision>(
    `/moderation/videos/${videoId}/review`,
    { outcome, notes }
  );
  return response.data;
}

export async function getModerationDecision(
  videoId: string
): Promise<ModerationDecision> {
  const response = await apiClient.get<ModerationDecision>(
    `/moderation/videos/${videoId}/decision`
  );
  return response.data;
}

// ── Alerts ────────────────────────────────────────────────────────────────────

export async function getAlerts(severity?: string): Promise<ModerationAlert[]> {
  const response = await apiClient.get<ModerationAlert[]>(
    "/moderation/alerts",
    { params: severity ? { severity } : undefined }
  );
  return response.data;
}

export async function acknowledgeAlert(alertId: string): Promise<void> {
  await apiClient.post(`/moderation/alerts/${alertId}/acknowledge`);
}

// ── Policies ──────────────────────────────────────────────────────────────────

export async function getActivePolicy(): Promise<ModerationPolicy> {
  const response = await apiClient.get<ModerationPolicy>(
    "/moderation/policies/active"
  );
  return response.data;
}
