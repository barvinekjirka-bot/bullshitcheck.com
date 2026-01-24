import { Search } from "lucide-react";

export function CommandPalette() {
  return (
    <div className="card flex items-center gap-3 px-4 py-3 text-sm text-base-500 dark:text-base-300">
      <Search size={16} />
      <span>Command palette: Jump to run, rule, or SKU...</span>
      <span className="ml-auto rounded-full border border-base-200 px-2 py-1 text-xs dark:border-base-700">⌘K</span>
    </div>
  );
}
