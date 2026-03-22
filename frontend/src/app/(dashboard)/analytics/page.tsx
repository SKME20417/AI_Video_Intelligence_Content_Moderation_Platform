"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Header } from "@/components/layout/Header";
import { getModerationFunnel, getPlatformOverview, getQueueStats } from "@/lib/api/analytics";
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
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`bg-gray-100 animate-pulse rounded-lg ${className}`} />;
}

export default function AnalyticsPage() {
  const [overview, setOverview] = useState<PlatformOverviewStats | null>(null);
  const [funnel, setFunnel] = useState<ModerationFunnelStats | null>(null);
  const [queue, setQueue] = useState<QueueStats | null>(null);
  const [days, setDays] = useState(7);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [o, f, q] = await Promise.all([
          getPlatformOverview(),
          getModerationFunnel(days),
          getQueueStats(),
        ]);
        setOverview(o);
        setFunnel(f);
        setQueue(q);
      } catch {
        toast.error("Failed to load analytics.");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [days]);

  const decisionPieData = funnel
    ? [
        { name: "Auto Approved", value: funnel.auto_approved, fill: "#22c55e" },
        { name: "Auto Rejected", value: funnel.auto_rejected, fill: "#ef4444" },
        { name: "Human Review", value: funnel.pending_review + funnel.human_approved + funnel.human_rejected, fill: "#f97316" },
      ].filter((d) => d.value > 0)
    : [];

  return (
    <div className="flex flex-col h-full">
      <Header title="Analytics" subtitle="Content moderation intelligence" />
      <div className="flex-1 overflow-auto p-6 space-y-6">
        {/* Time range selector */}
        <div className="flex items-center gap-2">
          {[7, 14, 30, 90].map((d) => (
            <button
              key={d}
              onClick={() => setDays(d)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                days === d
                  ? "bg-gray-900 text-white"
                  : "bg-white border text-gray-600 hover:bg-gray-50"
              }`}
            >
              {d}d
            </button>
          ))}
        </div>

        {/* Top stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          {loading ? (
            Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-24" />)
          ) : (
            <>
              <MetricCard label="Total Processed" value={(funnel?.total_processed ?? 0).toLocaleString()} />
              <MetricCard label="Auto-Approve Rate" value={formatPercent(funnel?.auto_approve_rate ?? 0)} />
              <MetricCard label="Auto-Reject Rate" value={formatPercent(funnel?.auto_reject_rate ?? 0)} />
              <MetricCard label="Human Review Rate" value={formatPercent(funnel?.human_review_rate ?? 0)} />
            </>
          )}
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-xl border p-5">
            <h2 className="text-sm font-semibold text-gray-900 mb-4">Decision Distribution</h2>
            {loading ? (
              <Skeleton className="h-56" />
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie data={decisionPieData} cx="50%" cy="50%" innerRadius={60} outerRadius={90} dataKey="value" paddingAngle={3}>
                    {decisionPieData.map((entry, i) => (
                      <Cell key={i} fill={entry.fill} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v: number) => [v.toLocaleString(), "Videos"]} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>

          <div className="bg-white rounded-xl border p-5">
            <h2 className="text-sm font-semibold text-gray-900 mb-4">Queue Health</h2>
            {loading ? (
              <Skeleton className="h-56" />
            ) : (
              <div className="space-y-3 pt-4">
                <MetricRow label="Queue Depth" value={(queue?.queue_depth ?? 0).toString()} />
                <MetricRow label="SLA Compliance" value={formatPercent(queue?.sla_compliance_rate ?? 0)} />
                <MetricRow label="SLA Breaches" value={(queue?.sla_breach_count ?? 0).toString()} />
                <MetricRow label="Reviewed Today" value={(queue?.items_reviewed_today ?? 0).toString()} />
                <MetricRow label="Avg Review Time" value={`${(queue?.avg_review_time_minutes ?? 0).toFixed(1)} min`} />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-white rounded-xl border p-4">
      <p className="text-xs text-gray-500">{label}</p>
      <p className="text-xl font-bold text-gray-900 mt-1">{value}</p>
    </div>
  );
}

function MetricRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between text-sm py-1 border-b border-gray-50">
      <span className="text-gray-600">{label}</span>
      <span className="font-semibold text-gray-900">{value}</span>
    </div>
  );
}
