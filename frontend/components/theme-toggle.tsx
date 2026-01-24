"use client";

import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const isDark = theme === "dark";

  return (
    <button
      className="flex items-center gap-2 rounded-full border border-base-200 bg-white/70 px-3 py-2 text-xs font-semibold text-base-700 transition hover:border-base-300 hover:text-base-900 dark:border-base-700 dark:bg-base-800/70 dark:text-base-200"
      onClick={() => setTheme(isDark ? "light" : "dark")}
      type="button"
    >
      {isDark ? <Sun size={14} /> : <Moon size={14} />}
      {isDark ? "Light" : "Dark"}
    </button>
  );
}
