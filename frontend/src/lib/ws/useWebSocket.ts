"use client";

import { useEffect, useRef, useState } from "react";
import { wsUrl } from "@/lib/config";
import { getAccessToken } from "@/lib/api/client";

type Status = "idle" | "connecting" | "open" | "closed" | "error";

type Options<T> = {
  enabled?: boolean;
  token?: string | null;
  onMessage?: (data: T) => void;
  parse?: (raw: string) => T;
  reconnectMs?: number;
  heartbeatMs?: number;
};

export function useWebSocket<T = unknown>(path: string, options: Options<T> = {}) {
  const {
    enabled = true,
    token,
    onMessage,
    parse,
    reconnectMs = 2500,
    heartbeatMs = 20000,
  } = options;

  const [status, setStatus] = useState<Status>("idle");
  const [lastMessage, setLastMessage] = useState<T | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const onMessageRef = useRef(onMessage);

  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    if (!enabled || typeof window === "undefined") return;

    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let beat: ReturnType<typeof setInterval> | null = null;
    let attempt = 0;

    const connect = () => {
      if (cancelled) return;
      const t = token === undefined ? getAccessToken() : token;
      if (!t) {
        setStatus("idle");
        return;
      }
      setStatus("connecting");
      const socket = new WebSocket(wsUrl(path, t));
      wsRef.current = socket;

      socket.onopen = () => {
        attempt = 0;
        setStatus("open");
        if (heartbeatMs > 0) {
          beat = setInterval(() => {
            if (socket.readyState === WebSocket.OPEN) {
              socket.send("ping");
            }
          }, heartbeatMs);
        }
      };

      socket.onmessage = (ev) => {
        try {
          const raw = String(ev.data);
          if (raw === "pong" || raw === "ping") return;
          const data = parse ? parse(raw) : (JSON.parse(raw) as T);
          setLastMessage(data);
          onMessageRef.current?.(data);
        } catch {
          /* ignore malformed */
        }
      };

      socket.onerror = () => setStatus("error");

      socket.onclose = () => {
        setStatus("closed");
        if (beat) clearInterval(beat);
        if (cancelled) return;
        attempt += 1;
        const delay = Math.min(reconnectMs * attempt, 15000);
        timer = setTimeout(connect, delay);
      };
    };

    connect();

    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
      if (beat) clearInterval(beat);
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [enabled, path, token, reconnectMs, heartbeatMs, parse]);

  return { status, lastMessage };
}
