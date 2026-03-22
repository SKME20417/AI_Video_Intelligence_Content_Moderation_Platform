import { apiClient } from "./client";
import type {
  ModerationFunnelStats,
  PlatformOverviewStats,
  QueueStats,
} from "@/types";

export async function getPlatformOverview(): Promise<PlatformOverviewStats> {
  const response = await apiClient.get<PlatformOverviewStats>(
    "/analytics/overview"
  );
  return response.data;
}

export async function getModerationFunnel(
  days: number = 7
): Promise<ModerationFunnelStats> {
  const response = await apiClient.get<ModerationFunnelStats>(
    "/analytics/moderation/funnel",
    { params: { days } }
  );
  return response.data;
}

export async function getQueueStats(): Promise<QueueStats> {
  const response = await apiClient.get<QueueStats>("/analytics/queue/stats");
  return response.data;
}
