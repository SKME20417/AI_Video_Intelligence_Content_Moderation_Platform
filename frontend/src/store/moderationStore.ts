"use client";

import { create } from "zustand";
import type { ModerationAlert, ReviewQueueItem, WSEvent } from "@/types";

interface ModerationState {
  queueItems: ReviewQueueItem[];
  activeAlerts: ModerationAlert[];
  queueDepth: number;
  wsConnected: boolean;
  setQueueItems: (items: ReviewQueueItem[]) => void;
  setActiveAlerts: (alerts: ModerationAlert[]) => void;
  setQueueDepth: (depth: number) => void;
  addAlert: (alert: ModerationAlert) => void;
  removeAlert: (alertId: string) => void;
  setWsConnected: (connected: boolean) => void;
  handleWsEvent: (event: WSEvent) => void;
}

export const useModerationStore = create<ModerationState>((set, get) => ({
  queueItems: [],
  activeAlerts: [],
  queueDepth: 0,
  wsConnected: false,

  setQueueItems: (items) => set({ queueItems: items }),
  setActiveAlerts: (alerts) => set({ activeAlerts: alerts }),
  setQueueDepth: (depth) => set({ queueDepth: depth }),

  addAlert: (alert) =>
    set((state) => ({ activeAlerts: [alert, ...state.activeAlerts] })),

  removeAlert: (alertId) =>
    set((state) => ({
      activeAlerts: state.activeAlerts.filter((a) => a.id !== alertId),
    })),

  setWsConnected: (connected) => set({ wsConnected: connected }),

  handleWsEvent: (event) => {
    const state = get();
    if (event.type === "alert.triggered") {
      state.addAlert(event.payload as ModerationAlert);
    } else if (event.type === "queue.updated") {
      const { depth } = event.payload as { depth: number };
      state.setQueueDepth(depth);
    }
  },
}));
