"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Settings, Shield } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { getActivePolicy } from "@/lib/api/moderation";
import type { ModerationPolicy } from "@/types";
import { formatScore } from "@/lib/utils";

export default function AdminPage() {
  const [policy, setPolicy] = useState<ModerationPolicy | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getActivePolicy()
      .then(setPolicy)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="flex flex-col h-full">
      <Header title="Admin" subtitle="Platform configuration and policy management" />
      <div className="flex-1 overflow-auto p-6 space-y-6">
        {/* Active Policy */}
        <div className="bg-white rounded-xl border p-5">
          <div className="flex items-center gap-2 mb-4">
            <Shield className="w-4 h-4 text-gray-600" />
            <h2 className="text-sm font-semibold text-gray-900">
              Active Moderation Policy
            </h2>
            {policy && (
              <span className="ml-auto text-xs text-gray-400">
                v{policy.version} &middot; {policy.name}
              </span>
            )}
          </div>

          {loading ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="h-10 bg-gray-100 animate-pulse rounded-lg" />
              ))}
            </div>
          ) : !policy ? (
            <p className="text-sm text-gray-400">
              No active policy configured. Default thresholds apply.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-xs text-gray-500">
                    <th className="text-left pb-2 font-medium">Category</th>
                    <th className="text-right pb-2 font-medium">Auto Approve &lt;</th>
                    <th className="text-right pb-2 font-medium">Human Review</th>
                    <th className="text-right pb-2 font-medium">Auto Reject &gt;</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {Object.entries(policy.thresholds).map(([category, thresholds]) => (
                    <tr key={category} className="text-gray-700">
                      <td className="py-2 capitalize font-medium">
                        {category.replace("_", " ")}
                      </td>
                      <td className="py-2 text-right text-green-600">
                        {formatScore(thresholds.auto_approve)}
                      </td>
                      <td className="py-2 text-right text-orange-500 text-xs">
                        {formatScore(thresholds.auto_approve)} – {formatScore(thresholds.auto_reject)}
                      </td>
                      <td className="py-2 text-right text-red-600">
                        {formatScore(thresholds.auto_reject)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {policy?.change_reason && (
            <p className="text-xs text-gray-400 mt-3 border-t pt-3">
              Last change: {policy.change_reason}
            </p>
          )}
        </div>

        {/* System info */}
        <div className="bg-white rounded-xl border p-5">
          <div className="flex items-center gap-2 mb-4">
            <Settings className="w-4 h-4 text-gray-600" />
            <h2 className="text-sm font-semibold text-gray-900">System</h2>
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div className="bg-gray-50 rounded-lg p-3">
              <p className="text-xs text-gray-500">API Endpoint</p>
              <p className="font-mono text-xs mt-1 text-gray-700">
                {process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}
              </p>
            </div>
            <div className="bg-gray-50 rounded-lg p-3">
              <p className="text-xs text-gray-500">Environment</p>
              <p className="font-mono text-xs mt-1 text-gray-700">
                {process.env.NODE_ENV}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
