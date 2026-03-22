import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import type { AlertSeverity, VideoStatus } from "@/types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number | null | undefined): string {
  if (!bytes) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export function formatDuration(seconds: number | null | undefined): string {
  if (!seconds) return "—";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  if (h > 0) return `${h}:${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function formatPercent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

export function formatScore(score: number): string {
  return (score * 100).toFixed(1) + "%";
}

export const VIDEO_STATUS_COLORS: Record<VideoStatus, string> = {
  pending: "bg-gray-100 text-gray-700",
  ingesting: "bg-blue-100 text-blue-700",
  extracting: "bg-blue-100 text-blue-700",
  inferring: "bg-purple-100 text-purple-700",
  moderating: "bg-yellow-100 text-yellow-700",
  approved: "bg-green-100 text-green-700",
  rejected: "bg-red-100 text-red-700",
  pending_review: "bg-orange-100 text-orange-700",
  failed: "bg-red-100 text-red-800",
};

export const SEVERITY_COLORS: Record<AlertSeverity, string> = {
  info: "bg-blue-100 text-blue-700 border-blue-200",
  warning: "bg-yellow-100 text-yellow-700 border-yellow-200",
  high: "bg-orange-100 text-orange-700 border-orange-200",
  critical: "bg-red-100 text-red-700 border-red-200",
};

export const SEVERITY_DOT_COLORS: Record<AlertSeverity, string> = {
  info: "bg-blue-500",
  warning: "bg-yellow-500",
  high: "bg-orange-500",
  critical: "bg-red-500",
};

export function getTopCategory(
  scores: Record<string, number>
): { category: string; score: number } | null {
  const harmful = Object.entries(scores).filter(
    ([k]) => k !== "safe" && k !== "unknown"
  );
  if (!harmful.length) return null;
  const [category, score] = harmful.sort(([, a], [, b]) => b - a)[0];
  return { category, score };
}
