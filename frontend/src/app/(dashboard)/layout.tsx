"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Sidebar } from "@/components/layout/Sidebar";
import { useModerationStore } from "@/store/moderationStore";
import { useWebSocket } from "@/lib/hooks/useWebSocket";
import { useAuthStore } from "@/store/authStore";
import type { WSEvent } from "@/types";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const { handleWsEvent, setWsConnected } = useModerationStore();

  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/login");
    }
  }, [isAuthenticated, router]);

  const { status } = useWebSocket({
    room: "moderation_queue",
    onEvent: (event: WSEvent) => handleWsEvent(event),
    enabled: isAuthenticated,
  });

  useEffect(() => {
    setWsConnected(status === "connected");
  }, [status, setWsConnected]);

  if (!isAuthenticated) return null;

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />
      <main className="flex-1 flex flex-col overflow-hidden">{children}</main>
    </div>
  );
}
