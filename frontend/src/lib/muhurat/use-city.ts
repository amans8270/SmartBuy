"use client";

import { useCallback, useSyncExternalStore } from "react";
import { cityById, DEFAULT_CITY } from "./cities";
import type { City } from "./types";

const STORAGE_KEY = "smartbuy_muhurat_city";

function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  return () => window.removeEventListener("storage", callback);
}

function getSnapshot(): City {
  try {
    return cityById(window.localStorage.getItem(STORAGE_KEY));
  } catch {
    return DEFAULT_CITY;
  }
}

function getServerSnapshot(): City {
  return DEFAULT_CITY; // Mumbai (NSE) until localStorage is readable
}

/** Muhurat city preference, persisted to localStorage (default: Mumbai / NSE). */
export function useMuhuratCity(): [City, (c: City) => void] {
  const city = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);

  const set = useCallback((c: City) => {
    try {
      window.localStorage.setItem(STORAGE_KEY, c.id);
      // "storage" doesn't fire in the originating window — nudge subscribers.
      window.dispatchEvent(new Event("storage"));
    } catch {
      /* private mode etc. */
    }
  }, []);

  return [city, set];
}
