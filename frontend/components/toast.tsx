import { CheckCircle2 } from "lucide-react";

export function Toast() {
  return (
    <div className="fixed bottom-6 right-6 z-50 flex items-center gap-3 rounded-xl border border-base-100 bg-white/90 px-4 py-3 text-sm text-base-700 shadow-soft backdrop-blur dark:border-base-700 dark:bg-base-800/90 dark:text-base-100">
      <CheckCircle2 size={18} className="text-accent-600" />
      Feasibility computed in 21 seconds.
    </div>
  );
}
