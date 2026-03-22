"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  Bell,
  CheckSquare,
  Film,
  LayoutDashboard,
  LogOut,
  Settings,
  Shield,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { logout } from "@/lib/api/auth";
import { useModerationStore } from "@/store/moderationStore";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/videos", label: "Videos", icon: Film },
  { href: "/moderation", label: "Review Queue", icon: CheckSquare },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/admin", label: "Admin", icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();
  const { activeAlerts, queueDepth, wsConnected } = useModerationStore();
  const criticalCount = activeAlerts.filter(
    (a) => a.severity === "critical"
  ).length;

  return (
    <aside className="flex flex-col w-60 min-h-screen bg-gray-900 text-gray-100">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <Shield className="w-6 h-6 text-blue-400" />
          <div>
            <p className="text-sm font-bold leading-tight">VIP Platform</p>
            <p className="text-xs text-gray-400 leading-tight">
              AI Moderation
            </p>
          </div>
        </div>
        {/* WS indicator */}
        <div className="flex items-center gap-1.5 mt-3">
          <span
            className={cn(
              "w-2 h-2 rounded-full",
              wsConnected ? "bg-green-400" : "bg-red-400"
            )}
          />
          <span className="text-xs text-gray-400">
            {wsConnected ? "Live" : "Disconnected"}
          </span>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = pathname.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                active
                  ? "bg-gray-700 text-white"
                  : "text-gray-300 hover:bg-gray-800 hover:text-white"
              )}
            >
              <div className="flex items-center gap-3">
                <Icon className="w-4 h-4" />
                {label}
              </div>
              {/* Badges */}
              {href === "/moderation" && queueDepth > 0 && (
                <span className="bg-orange-500 text-white text-xs font-bold rounded-full px-1.5 py-0.5 min-w-[20px] text-center">
                  {queueDepth > 99 ? "99+" : queueDepth}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* Alert banner */}
      {criticalCount > 0 && (
        <div className="mx-3 mb-3 px-3 py-2 bg-red-900/50 border border-red-700 rounded-lg">
          <div className="flex items-center gap-2">
            <Bell className="w-4 h-4 text-red-400 severity-critical-pulse" />
            <span className="text-xs text-red-300 font-medium">
              {criticalCount} critical alert{criticalCount > 1 ? "s" : ""}
            </span>
          </div>
        </div>
      )}

      {/* Logout */}
      <div className="px-3 pb-4 border-t border-gray-800 pt-3">
        <button
          onClick={() => logout()}
          className="flex items-center gap-3 w-full px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-white hover:bg-gray-800 transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      </div>
    </aside>
  );
}
