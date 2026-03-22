"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { WSEvent } from "@/types";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
const MAX_RETRIES = 5;
const INITIAL_BACKOFF_MS = 1000;

type WSStatus = "connecting" | "connected" | "disconnected" | "error";

interface UseWebSocketOptions {
  room: string;
  onEvent?: (event: WSEvent) => void;
  enabled?: boolean;
}

export function useWebSocket({
  room,
  onEvent,
  enabled = true,
}: UseWebSocketOptions) {
  const wsRef = useRef<WebSocket | null>(null);
  const retriesRef = useRef(0);
  const backoffRef = useRef(INITIAL_BACKOFF_MS);
  const [status, setStatus] = useState<WSStatus>("disconnected");

  const connect = useCallback(() => {
    if (!enabled || typeof window === "undefined") return;

    const token =
      typeof window !== "undefined"
        ? localStorage.getItem("vip_access_token")
        : null;
    if (!token) return;

    const url = `${WS_URL}/ws/${room}?token=${token}`;
    setStatus("connecting");

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setStatus("connected");
      retriesRef.current = 0;
      backoffRef.current = INITIAL_BACKOFF_MS;
    };

    ws.onmessage = (event) => {
      try {
        const data: WSEvent = JSON.parse(event.data);
        onEvent?.(data);
      } catch {
        // Ignore malformed messages
      }
    };

    ws.onclose = () => {
      setStatus("disconnected");
      if (retriesRef.current < MAX_RETRIES) {
        const delay = backoffRef.current;
        backoffRef.current = Math.min(delay * 2, 30_000);
        retriesRef.current += 1;
        setTimeout(connect, delay);
      }
    };

    ws.onerror = () => {
      setStatus("error");
      ws.close();
    };
  }, [room, enabled, onEvent]);

  useEffect(() => {
    connect();
    return () => {
      wsRef.current?.close();
    };
  }, [connect]);

  const sendMessage = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  return { status, sendMessage };
}
