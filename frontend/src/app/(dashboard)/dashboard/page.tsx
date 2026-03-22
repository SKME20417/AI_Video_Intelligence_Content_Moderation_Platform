"use client";

import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle, Clock, Film, TrendingUp, Users } from "lucide-react";
import { toast } from "sonner";
import { Header } from "@/components/layout/Header";
import { getPlatformOverview, getModerationFunnel, getQueueStats } from "@/lib/api/analytics";
import type { ModerationFunnelStats, PlatformOverviewStats, QueueStats } from "@/types";
import { formatPercent } from "@/lib/utils";
import {
  BarChart,
  Bar,
  Cell,
  PieChart,
  Pie,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

// ── Stat Card ────────────────────────────────────────────────────────────────

function StatCard({
  label,
  value,
  icon: Icon,
  color,
  subtitle,
}: {
  label: string;
  value: string | number;
  icon: React.ElementType;
  color: string;
  subtitle?: string;
}) {
  return (
    <div className="bg-white rounded-xl border p-5 flex items-start gap-4">
      <div className={`p-2.5 rounded-lg ${color}`}>
        <Icon className="w-5 h-5" />
      </div>
      <div>
        <p className="text-sm text-gray-500">{label}</p>
        <p className="text-2xl font-bold text-gray-900 mt-0.5">{value}</p>
        {subtitle && <p className="text-xs text-gray-400 mt-0.5">{subtitle}</p>}
      </div>
    </div>
  );
}

// ── Skeleton ─────────────────────────────────────────────────────────────────

function Skeleton({ className = "" }: { className?: string }) {
  return (
    <div className={`bg-gray-100 animate-pulse rounded-lg ${className}`} />
  );
}

// ── Dashboard Page ────────────────────────────────────────────────────────────

export default function DashboardPage() {
  const [overview, setOverview] = useState<PlatformOverviewStats | null>(null);
  const [funnel, setFunnel] = useState<ModerationFunnelStats | null>(null);
  const [queue, setQueue] = useState<QueueStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [o, f, q] = await Promise.all([
          getPlatformOverview(),
          getModerationFunnel(7),
          getQueueStats(),
        ]);
        setOverview(o);
        setFunnel(f);
        setQueue(q);
      } catch {
        toast.error("Failed to load dashboard data.");
      } finally {
        setLoading(false);
      }
    }
    load();
    const interval = setInterval(load, 30_000); // Refresh every 30s
    return () => clearInterval(interval);
  }, []);

  const funnelChartData = funnel
    ? [
        { name: "Auto Approved", value: funnel.auto_approved, fill: "#22c55e" },
        { name: "Auto Rejected", value: funnel.auto_rejected, fill: "#ef4444" },
        { name: "Human Review", value: funnel.pending_review, fill: "#f97316" },
        { name: "Human Approved", value: funnel.human_approved, fill: "#86efac" },
        { name: "Human Rejected", value: funnel.human_rejected, fill: "#fca5a5" },
      ]
    : [];

  return (
    <div className="flex flex-col h-full">
      <Header
        title="Dashboard"
        subtitle="Platform overview and real-time metrics"
      />
      <div className="flex-1 overflow-auto p-6">
        {/* Stats row */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {loading ? (
            Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-28" />
            ))
          ) : (
            <>
              <StatCard
                label="Processed Today"
                value={overview?.videos_processed_today ?? 0}
                icon={Film}
                color="bg-blue-50 text-blue-600"
              />
              <StatCard
                label="Active Alerts"
                value={overview?.alerts_active ?? 0}
                icon={AlertTriangle}
                color="bg-red-50 text-red-600"
                subtitle="Unacknowledged"
              />
              <StatCard
                label="Review Queue"
                value={queue?.queue_depth ?? 0}
                icon={Clock}
                color="bg-orange-50 text-orange-600"
                subtitle={`${queue?.sla_breach_count ?? 0} SLA breaches`}
              />
              <StatCard
                label="Auto-Approval Rate"
                value={formatPercent(overview?.auto_approval_rate ?? 0)}
                icon={CheckCircle}
                color="bg-green-50 text-green-600"
                subtitle="Last 7 days"
              />
            </>
          )}
        </div>

        {/* Charts row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Moderation funnel */}
          <div className="bg-white rounded-xl border p-5">
            <h2 className="text-sm font-semibold text-gray-900 mb-4">
              Moderation Funnel (7 days)
            </h2>
            {loading ? (
              <Skeleton className="h-56" />
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={funnelChartData} margin={{ top: 0, right: 0, bottom: 0, left: -20 }}>
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {funnelChartData.map((entry, index) => (
                      <Cell key={index} fill={entry.fill} />
                    ))}
                  </Bar>
                  <Tooltip
                    formatter={(value: number) => [value.toLocaleString(), "Videos"]}
                  />
                  <Legend />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          {/* Queue SLA compliance */}
          <div className="bg-white rounded-xl border p-5">
            <h2 className="text-sm font-semibold text-gray-900 mb-4">
              Review Queue Health
            </h2>
            {loading ? (
              <Skeleton className="h-56" />
            ) : (
              <div className="space-y-4">
                <QueueMetric
                  label="SLA Compliance"
                  value={formatPercent(queue?.sla_compliance_rate ?? 0)}
                  bar={queue?.sla_compliance_rate ?? 0}
                  color="bg-green-500"
                />
                <QueueMetric
                  label="Items Reviewed Today"
                  value={(queue?.items_reviewed_today ?? 0).toString()}
                  bar={Math.min((queue?.items_reviewed_today ?? 0) / 100, 1)}
                  color="bg-blue-500"
                />
                <QueueMetric
                  label="SLA Breaches"
                  value={(queue?.sla_breach_count ?? 0).toString()}
                  bar={Math.min((queue?.sla_breach_count ?? 0) / 20, 1)}
                  color="bg-red-500"
                />
                <div className="grid grid-cols-2 gap-3 pt-2">
                  <InfoBox
                    label="Avg Review Time"
                    value={`${(queue?.avg_review_time_minutes ?? 0).toFixed(1)} min`}
                  />
                  <InfoBox
                    label="Oldest Item Age"
                    value={`${(queue?.oldest_item_age_minutes ?? 0).toFixed(0)} min`}
                  />
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function QueueMetric({
  label,
  value,
  bar,
  color,
}: {
  label: string;
  value: string;
  bar: number;
  color: string;
}) {
  return (
    <div>
      <div className="flex justify-between text-sm mb-1">
        <span className="text-gray-600">{label}</span>
        <span className="font-medium text-gray-900">{value}</span>
      </div>
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full score-bar ${color}`}
          style={{ width: `${Math.min(bar * 100, 100)}%` }}
        />
      </div>
    </div>
  );
}

function InfoBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-gray-50 rounded-lg px-3 py-2">
      <p className="text-xs text-gray-500">{label}</p>
      <p className="text-sm font-semibold text-gray-900 mt-0.5">{value}</p>
    </div>
  );
}
