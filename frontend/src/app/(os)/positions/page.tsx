"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** Renamed to /trades — keep old links working. */
export default function PositionsRedirect() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/trades");
  }, [router]);
  return null;
}
