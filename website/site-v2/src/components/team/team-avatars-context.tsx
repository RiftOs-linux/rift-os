"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

type AvatarState = {
  mode: "loading" | "bundle" | "fallback";
  avatars: Record<string, string>;
};

const TeamAvatarsContext = createContext<AvatarState>({
  mode: "loading",
  avatars: {},
});

const MAX_FALLBACK_CONCURRENT = 4;
let activeFallbackLoads = 0;
const fallbackQueue: Array<() => void> = [];

function scheduleFallbackLoad(start: () => void) {
  const run = () => {
    activeFallbackLoads += 1;
    start();
  };
  if (activeFallbackLoads < MAX_FALLBACK_CONCURRENT) {
    queueMicrotask(run);
  } else {
    fallbackQueue.push(run);
  }
}

export function releaseFallbackSlot() {
  activeFallbackLoads = Math.max(0, activeFallbackLoads - 1);
  const next = fallbackQueue.shift();
  if (next) next();
}

export function TeamAvatarsProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AvatarState>({ mode: "loading", avatars: {} });

  useEffect(() => {
    const controller = new AbortController();
    fetch("/team-avatars/", {
      headers: { Accept: "application/json" },
      signal: controller.signal,
    })
      .then((response) => (response.ok ? response.json() : Promise.reject(new Error("unavailable"))))
      .then((data: { avatars?: Record<string, string>; fallback?: boolean }) => {
        if (controller.signal.aborted) return;
        if (data && !data.fallback && data.avatars && typeof data.avatars === "object") {
          setState({ mode: "bundle", avatars: data.avatars });
        } else {
          setState({ mode: "fallback", avatars: {} });
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setState({ mode: "fallback", avatars: {} });
        }
      });
    return () => controller.abort();
  }, []);

  return (
    <TeamAvatarsContext.Provider value={state}>
      {children}
    </TeamAvatarsContext.Provider>
  );
}

export function useTeamAvatar(avatarUrl: string | null, visible: boolean) {
  const { mode, avatars } = useContext(TeamAvatarsContext);
  const [fallbackReady, setFallbackReady] = useState(false);

  useEffect(() => {
    if (mode !== "fallback" || !avatarUrl || !visible || fallbackReady) return;
    let cancelled = false;
    scheduleFallbackLoad(() => {
      if (cancelled) {
        releaseFallbackSlot();
        return;
      }
      setFallbackReady(true);
    });
    return () => {
      cancelled = true;
    };
  }, [mode, avatarUrl, visible, fallbackReady]);

  if (!avatarUrl) return { src: null, isFallback: false };
  if (mode === "bundle") {
    return { src: avatars[avatarUrl] ?? null, isFallback: false };
  }
  if (mode === "fallback" && fallbackReady) {
    return { src: avatarUrl, isFallback: true };
  }
  return { src: null, isFallback: false };
}
