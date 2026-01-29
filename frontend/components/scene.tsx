"use client";

import { useEffect, useState } from "react";

export function Scene() {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
    const defer =
      typeof window !== "undefined" && "requestIdleCallback" in window
        ? (cb: () => void) => (window as unknown as { requestIdleCallback: (fn: () => void) => void }).requestIdleCallback(cb)
        : (cb: () => void) => window.setTimeout(cb, 0);

    defer(() => {
      if (!cancelled) {
        setReady(true);
      }
    });

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!ready) return;
    const root = document.documentElement;
    let raf = 0;
    let lastX = 0;
    let lastY = 0;
    const handleMove = (event: MouseEvent) => {
      lastX = (event.clientX / window.innerWidth - 0.5) * 2;
      lastY = (event.clientY / window.innerHeight - 0.5) * 2;
      if (raf) return;
      raf = window.requestAnimationFrame(() => {
        root.style.setProperty("--mx", lastX.toFixed(3));
        root.style.setProperty("--my", lastY.toFixed(3));
        raf = 0;
      });
    };
    window.addEventListener("mousemove", handleMove, { passive: true });
    return () => {
      window.removeEventListener("mousemove", handleMove);
      if (raf) window.cancelAnimationFrame(raf);
    };
  }, [ready]);

  if (!ready) return null;

  return (
    <div className="scene" aria-hidden>
      <div className="bg-grid" />
      <div className="bg-orb orb-one" />
      <div className="bg-orb orb-two" />
      <div className="bg-orb orb-three" />
      <div className="bg-ring" />
      <div className="bg-spotlight" />
    </div>
  );
}
