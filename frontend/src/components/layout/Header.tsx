"use client";

import { Bell } from "lucide-react";
import { useModerationStore } from "@/store/moderationStore";
import { cn } from "@/lib/utils";

interface HeaderProps {
  title: string;
  subtitle?: string;
}

export function Header({ title, subtitle }: HeaderProps) {
  const activeAlerts = useModerationStore((s) => s.activeAlerts);
  const unacknowledged = activeAlerts.filter((a) => !a.acknowledged).length;

  return (
    <header className="flex items-center justify-between px-6 py-4 border-b bg-white">
      <div>
        <h1 className="text-xl font-semibold text-gray-900">{title}</h1>
        {subtitle && (
          <p className="text-sm text-gray-500 mt-0.5">{subtitle}</p>
        )}
      </div>
      <div className="flex items-center gap-3">
        <button className="relative p-2 rounded-lg hover:bg-gray-100 transition-colors">
          <Bell className="w-5 h-5 text-gray-600" />
          {unacknowledged > 0 && (
            <span
              className={cn(
                "absolute top-1 right-1 w-2.5 h-2.5 rounded-full text-[9px] font-bold flex items-center justify-center",
                unacknowledged > 0 ? "bg-red-500" : "bg-gray-300"
              )}
            />
          )}
        </button>
      </div>
    </header>
  );
}
