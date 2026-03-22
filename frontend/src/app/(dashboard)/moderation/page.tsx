"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { AlertTriangle, CheckCircle, Clock, SkipForward, XCircle } from "lucide-react";
import { Header } from "@/components/layout/Header";
import {
  acknowledgeAlert,
  assignQueueItem,
  getAlerts,
  getReviewQueue,
  submitReview,
} from "@/lib/api/moderation";
import type { ModerationAlert, PaginatedResponse, ReviewQueueItem } from "@/types";
import {
  cn,
  formatScore,
  getTopCategory,
  SEVERITY_COLORS,
  SEVERITY_DOT_COLORS,
} from "@/lib/utils";
import { useModerationStore } from "@/store/moderationStore";

// ── Alert Banner ──────────────────────────────────────────────────────────────

function AlertBanner({
  alert,
  onAcknowledge,
}: {
  alert: ModerationAlert;
  onAcknowledge: (id: string) => void;
}) {
  return (
    <div
      className={cn(
        "flex items-start gap-3 px-4 py-3 rounded-lg border text-sm",
        SEVERITY_COLORS[alert.severity]
      )}
    >
      <span
        className={cn(
          "mt-1 w-2 h-2 rounded-full flex-shrink-0",
          SEVERITY_DOT_COLORS[alert.severity],
          alert.severity === "critical" && "severity-critical-pulse"
        )}
      />
      <div className="flex-1 min-w-0">
        <p className="font-medium capitalize">{alert.severity} — {alert.category}</p>
        <p className="text-xs opacity-80 mt-0.5">{alert.message}</p>
        <Link
          href={`/videos/${alert.video_id}`}
          className="text-xs underline underline-offset-2 mt-0.5 inline-block"
        >
          View video
        </Link>
      </div>
      <button
        onClick={() => onAcknowledge(alert.id)}
        className="text-xs underline opacity-70 hover:opacity-100 flex-shrink-0"
      >
        Dismiss
      </button>
    </div>
  );
}

// ── Queue Item Card ───────────────────────────────────────────────────────────

function QueueCard({
  item,
  onAction,
}: {
  item: ReviewQueueItem;
  onAction: () => void;
}) {
  const [loading, setLoading] = useState(false);
  const topCategory = item.trigger_summary?.scores
    ? getTopCategory(item.trigger_summary.scores)
    : null;

  const slaBreached =
    item.sla_deadline && new Date(item.sla_deadline) < new Date();

  async function handleAction(outcome: "approved" | "rejected") {
    setLoading(true);
    try {
      await assignQueueItem(item.id);
      await submitReview(item.video_id, outcome);
      toast.success(`Video ${outcome}.`);
      onAction();
    } catch {
      toast.error("Failed to submit review.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="bg-white rounded-xl border p-4 space-y-3">
      {/* Header row */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <span
            className={cn(
              "w-2 h-2 rounded-full flex-shrink-0",
              SEVERITY_DOT_COLORS[item.severity]
            )}
          />
          <span className="text-xs font-medium capitalize text-gray-700">
            {item.severity}
          </span>
          {slaBreached && (
            <span className="px-1.5 py-0.5 bg-red-100 text-red-700 text-xs rounded font-medium">
              SLA BREACHED
            </span>
          )}
        </div>
        <span className="text-xs text-gray-400">
          {new Date(item.created_at).toLocaleTimeString()}
        </span>
      </div>

      {/* Score highlight */}
      {topCategory && (
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-orange-500 flex-shrink-0" />
          <span className="text-sm text-gray-700">
            <span className="font-medium capitalize">{topCategory.category}</span>
            {" — "}
            <span className="text-orange-600 font-semibold">
              {formatScore(topCategory.score)}
            </span>
          </span>
        </div>
      )}

      {/* All scores */}
      {item.trigger_summary?.scores && (
        <div className="grid grid-cols-2 gap-1.5">
          {Object.entries(item.trigger_summary.scores)
            .filter(([k, v]) => k !== "safe" && v > 0.05)
            .sort(([, a], [, b]) => b - a)
            .slice(0, 4)
            .map(([category, score]) => (
              <div key={category} className="text-xs">
                <div className="flex justify-between mb-0.5 text-gray-600">
                  <span className="capitalize">{category.replace("_", " ")}</span>
                  <span>{formatScore(score)}</span>
                </div>
                <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                  <div
                    className={cn(
                      "h-full rounded-full score-bar",
                      score > 0.8 ? "bg-red-500" : score > 0.5 ? "bg-orange-400" : "bg-yellow-400"
                    )}
                    style={{ width: `${score * 100}%` }}
                  />
                </div>
              </div>
            ))}
        </div>
      )}

      {/* SLA deadline */}
      {item.sla_deadline && (
        <div className="flex items-center gap-1.5 text-xs text-gray-400">
          <Clock className="w-3.5 h-3.5" />
          <span>
            SLA:{" "}
            {new Date(item.sla_deadline).toLocaleString()}
          </span>
        </div>
      )}

      {/* Actions */}
      <div className="flex gap-2 pt-1">
        <button
          disabled={loading}
          onClick={() => handleAction("approved")}
          className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-green-50 text-green-700 border border-green-200 text-sm font-medium hover:bg-green-100 disabled:opacity-50 transition-colors"
        >
          <CheckCircle className="w-4 h-4" />
          Approve
        </button>
        <button
          disabled={loading}
          onClick={() => handleAction("rejected")}
          className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-red-50 text-red-700 border border-red-200 text-sm font-medium hover:bg-red-100 disabled:opacity-50 transition-colors"
        >
          <XCircle className="w-4 h-4" />
          Reject
        </button>
        <Link
          href={`/videos/${item.video_id}`}
          className="px-3 py-2 rounded-lg bg-gray-50 border text-gray-600 text-sm hover:bg-gray-100 transition-colors"
        >
          Review
        </Link>
      </div>
    </div>
  );
}

// ── Moderation Page ───────────────────────────────────────────────────────────

export default function ModerationPage() {
  const [queue, setQueue] = useState<PaginatedResponse<ReviewQueueItem> | null>(null);
  const [alerts, setAlerts] = useState<ModerationAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const { setQueueDepth } = useModerationStore();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [q, a] = await Promise.all([
        getReviewQueue({ page_size: 20 }),
        getAlerts(),
      ]);
      setQueue(q);
      setAlerts(a);
      setQueueDepth(q.total);
    } catch {
      toast.error("Failed to load moderation data.");
    } finally {
      setLoading(false);
    }
  }, [setQueueDepth]);

  useEffect(() => { load(); }, [load]);

  async function handleAcknowledge(alertId: string) {
    try {
      await acknowledgeAlert(alertId);
      setAlerts((prev) => prev.filter((a) => a.id !== alertId));
    } catch {
      toast.error("Failed to acknowledge alert.");
    }
  }

  return (
    <div className="flex flex-col h-full">
      <Header
        title="Review Queue"
        subtitle={`${queue?.total ?? 0} items pending review`}
      />
      <div className="flex-1 overflow-auto p-6 space-y-5">
        {/* Active alerts */}
        {alerts.length > 0 && (
          <div className="space-y-2">
            <h2 className="text-sm font-semibold text-gray-700">
              Active Alerts ({alerts.length})
            </h2>
            {alerts.slice(0, 5).map((a) => (
              <AlertBanner key={a.id} alert={a} onAcknowledge={handleAcknowledge} />
            ))}
          </div>
        )}

        {/* Review queue */}
        <div>
          <h2 className="text-sm font-semibold text-gray-700 mb-3">
            Pending Review
          </h2>
          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="h-48 bg-gray-100 animate-pulse rounded-xl" />
              ))}
            </div>
          ) : !queue?.items.length ? (
            <div className="bg-white rounded-xl border py-12 text-center text-sm text-gray-400">
              No items in the review queue.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {queue.items.map((item) => (
                <QueueCard key={item.id} item={item} onAction={load} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
