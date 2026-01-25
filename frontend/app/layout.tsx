import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import { ThemeProvider } from "@/components/theme-provider";
import { ThemeToggle } from "@/components/theme-toggle";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Planning Firefighter Copilot",
  description: "Excel-first manufacturing constraint explainer and action list",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="font-sans">
        <ThemeProvider>
          <div className="mx-auto flex min-h-screen max-w-7xl flex-col px-6 py-8">
            <header className="mb-10 flex flex-col gap-6 rounded-xl border border-base-100/60 bg-white/70 p-6 shadow-soft backdrop-blur dark:border-base-700/60 dark:bg-base-800/70">
              <div className="flex items-start justify-between gap-6">
                <div>
                  <p className="text-xs uppercase tracking-[0.4em] text-base-400 dark:text-base-300">
                    Planning Firefighter Copilot
                  </p>
                  <h1 className="mt-2 text-3xl font-semibold text-base-900 dark:text-base-50">
                    Make plans feasible in three clicks.
                  </h1>
                </div>
                <ThemeToggle />
              </div>
              <nav className="flex flex-wrap items-center gap-3 text-sm font-medium text-base-600 dark:text-base-200">
                <Link className="rounded-full border border-base-200 px-4 py-2 hover:border-base-300 dark:border-base-700" href="/">
                  Runs
                </Link>
                <Link className="rounded-full border border-base-200 px-4 py-2 hover:border-base-300 dark:border-base-700" href="/setup">
                  Setup
                </Link>
                <Link className="rounded-full border border-base-200 px-4 py-2 hover:border-base-300 dark:border-base-700" href="/upload">
                  Upload Wizard
                </Link>
                <Link className="rounded-full border border-base-200 px-4 py-2 hover:border-base-300 dark:border-base-700" href="/dashboard">
                  Dashboard
                </Link>
                <Link className="rounded-full border border-base-200 px-4 py-2 hover:border-base-300 dark:border-base-700" href="/actions">
                  Action List
                </Link>
                <Link className="rounded-full border border-base-200 px-4 py-2 hover:border-base-300 dark:border-base-700" href="/rules">
                  Rules Studio
                </Link>
              </nav>
            </header>
            <main className="flex-1">{children}</main>
          </div>
        </ThemeProvider>
      </body>
    </html>
  );
}
