import { Card, CardHeader, Button, Badge } from "@/components/ui";
import { Plus, History } from "lucide-react";

const rules = [
  {
    id: "rule-1",
    name: "Dairy campaign min",
    type: "MIN_CAMPAIGN_HOURS",
    value: "12h",
    valid: "2026-W20 → 2026-W52",
  },
  {
    id: "rule-2",
    name: "Bakery cleanup",
    type: "Setup/Clean",
    value: "4h",
    valid: "Always",
  },
];

const tabs = ["Families & Campaigns", "Setup/Clean Matrix", "Time Windows", "Shared Resources", "Frozen Constraints"];

export default function RulesPage() {
  return (
    <div className="space-y-8">
      <Card>
        <CardHeader title="Rules Studio" subtitle="Admin + Planner" />
        <div className="flex flex-wrap gap-3">
          {tabs.map((tab) => (
            <Button key={tab} variant="outline">
              {tab}
            </Button>
          ))}
        </div>
      </Card>

      <div className="grid gap-6 md:grid-cols-3">
        <Card className="md:col-span-2">
          <div className="flex items-center justify-between">
            <CardHeader title="Active rules" subtitle="Versioned" />
            <div className="flex items-center gap-3">
              <Button variant="outline">
                <History size={14} /> Audit log
              </Button>
              <Button>
                <Plus size={14} /> New rule
              </Button>
            </div>
          </div>
          <div className="mt-2 space-y-4">
            {rules.map((rule) => (
              <div key={rule.id} className="flex items-center justify-between rounded-xl border border-base-200 p-4 dark:border-base-700">
                <div>
                  <p className="text-sm font-semibold text-base-700 dark:text-base-100">{rule.name}</p>
                  <p className="text-xs text-base-500 dark:text-base-300">{rule.type}</p>
                </div>
                <div className="text-right">
                  <Badge tone="neutral" label={rule.value} />
                  <p className="mt-2 text-xs text-base-400 dark:text-base-300">{rule.valid}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <CardHeader title="Rule preview" subtitle="What applies" />
          <div className="space-y-3 text-sm text-base-600 dark:text-base-300">
            <p>Week 2026-W32 on Line L2</p>
            <ul className="list-disc space-y-2 pl-5">
              <li>MIN_CAMPAIGN_HOURS: Dairy group 12h</li>
              <li>Setup matrix: Bakery → Dairy 3h</li>
              <li>Frozen: Week 2026-W31 locked</li>
            </ul>
          </div>
        </Card>
      </div>
    </div>
  );
}
