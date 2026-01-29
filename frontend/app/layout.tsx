import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import { ThemeProvider } from "@/components/theme-provider";
import { Scene } from "@/components/scene";

export const metadata: Metadata = {
  title: "bullhshitcheck.com",
  description: "Deterministic critique of written claims.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="font-sans">
        <ThemeProvider>
          <Scene />
          <div className="mx-auto flex min-h-screen max-w-4xl flex-col px-6 py-8">
            <header className="mb-12 space-y-4">
              <p className="text-xs uppercase tracking-[0.4em] text-base-400">bullhshitcheck.com</p>
              <h1 className="text-3xl font-semibold text-base-50 md:text-4xl">
                Audit how defensible your statements are.
              </h1>
              <p className="max-w-2xl text-base-300">
                We don&apos;t fact-check. We flag weak claims before someone else does.
              </p>
            </header>
            <main className="flex-1">{children}</main>
          </div>
        </ThemeProvider>
      </body>
    </html>
  );
}
