import type { ReactNode, ButtonHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn("card p-6", className)}>{children}</div>;
}

export function CardHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-4">
      {subtitle ? (
        <p className="text-xs uppercase tracking-[0.3em] text-base-400 dark:text-base-300">{subtitle}</p>
      ) : null}
      <h2 className="text-xl font-semibold text-base-900 dark:text-base-50">{title}</h2>
    </div>
  );
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "ghost" | "outline";
};

export function Button({ children, className, variant = "primary", ...props }: ButtonProps) {
  const styles = {
    primary:
      "rounded-full bg-accent-600 px-5 py-2 text-sm font-semibold text-base-900 shadow-glow transition hover:bg-accent-500",
    ghost:
      "rounded-full px-4 py-2 text-sm font-semibold text-base-700 transition hover:bg-base-100 dark:text-base-200 dark:hover:bg-base-700",
    outline:
      "rounded-full border border-base-200 px-4 py-2 text-sm font-semibold text-base-700 transition hover:border-base-300 dark:border-base-700 dark:text-base-200",
  };
  return (
    <button className={cn(styles[variant], className)} {...props}>
      {children}
    </button>
  );
}

export function Badge({
  label,
  tone = "ok",
}: {
  label: string;
  tone?: "ok" | "risk" | "bad" | "neutral";
}) {
  const styles = {
    ok: "badge badge-ok",
    risk: "badge badge-risk",
    bad: "badge badge-bad",
    neutral: "badge bg-base-100 text-base-700 dark:bg-base-700/60 dark:text-base-200",
  };
  return <span className={styles[tone]}>{label}</span>;
}

export function Chip({ label }: { label: string }) {
  return (
    <span className="inline-flex items-center rounded-full border border-base-200 px-3 py-1 text-xs font-medium text-base-700 dark:border-base-700 dark:text-base-200">
      {label}
    </span>
  );
}

export function KpiCard({
  title,
  value,
  caption,
}: {
  title: string;
  value: string;
  caption: string;
}) {
  return (
    <div className="card p-5">
      <p className="text-xs uppercase tracking-[0.2em] text-base-400 dark:text-base-300">{title}</p>
      <div className="mt-3 flex items-baseline gap-3">
        <span className="kpi-value text-base-900 dark:text-base-50">{value}</span>
        <span className="text-xs text-base-400 dark:text-base-300">{caption}</span>
      </div>
    </div>
  );
}

export function SectionHeader({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <div className="mb-4 flex items-center justify-between">
      <h3 className="text-lg font-semibold text-base-900 dark:text-base-50">{title}</h3>
      {action}
    </div>
  );
}
