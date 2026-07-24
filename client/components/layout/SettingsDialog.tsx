"use client";

import { Check, Cpu, Languages, Monitor, Moon, Sun } from "lucide-react";
import * as React from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui";
import { cn } from "@/lib/utils";
import { useUiStore } from "@/store";

type Theme = "light" | "dark" | "system";

const THEMES: { value: Theme; label: string; icon: typeof Sun }[] = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
];

const LANGUAGES = ["English", "Hindi", "Gujarati"];

/** Settings: theme, preferred language, and model. Reuses the existing UI store for theme. */
export function SettingsDialog({ trigger }: { trigger: React.ReactNode }) {
  const theme = useUiStore((s) => s.theme);
  const setTheme = useUiStore((s) => s.setTheme);
  const [language, setLanguage] = React.useState("English");

  return (
    <Dialog>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Settings</DialogTitle>
          <DialogDescription>Personalize your Skills4Future assistant.</DialogDescription>
        </DialogHeader>

        <div className="space-y-5 py-1">
          <Section label="Theme">
            <div className="grid grid-cols-3 gap-2">
              {THEMES.map((t) => (
                <button
                  key={t.value}
                  onClick={() => setTheme(t.value)}
                  className={cn(
                    "flex flex-col items-center gap-1.5 rounded-xl border p-3 text-xs font-medium transition-colors",
                    theme === t.value
                      ? "border-primary/50 bg-primary/10 text-brand-green-strong"
                      : "hover:bg-accent",
                  )}
                >
                  <t.icon className="size-4" />
                  {t.label}
                </button>
              ))}
            </div>
          </Section>

          <Section label="Preferred language" icon={Languages}>
            <div className="flex flex-wrap gap-2">
              {LANGUAGES.map((l) => (
                <button
                  key={l}
                  onClick={() => setLanguage(l)}
                  className={cn(
                    "rounded-full border px-3 py-1.5 text-xs font-medium transition-colors",
                    language === l ? "border-primary/50 bg-primary/10 text-brand-green-strong" : "hover:bg-accent",
                  )}
                >
                  {l}
                </button>
              ))}
            </div>
            <p className="mt-1.5 text-[11px] text-muted-foreground">
              The assistant also auto-detects your language for each question.
            </p>
          </Section>

          <Section label="Model" icon={Cpu}>
            <div className="flex items-center justify-between rounded-xl border bg-muted/40 px-3 py-2.5">
              <div className="flex items-center gap-2 text-sm font-medium">
                <span className="flex size-2 rounded-full bg-success" /> Gemini
              </div>
              <Check className="size-4 text-brand-green-strong" />
            </div>
          </Section>
        </div>
      </DialogContent>
    </Dialog>
  );
}

function Section({
  label,
  icon: Icon,
  children,
}: {
  label: string;
  icon?: typeof Sun;
  children: React.ReactNode;
}) {
  return (
    <div>
      <p className="mb-2 flex items-center gap-1.5 text-sm font-medium">
        {Icon ? <Icon className="size-4 text-muted-foreground" /> : null}
        {label}
      </p>
      {children}
    </div>
  );
}
