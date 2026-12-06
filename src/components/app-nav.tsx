"use client";

const LINKS = [
  { href: "/dashboard", label: "Stylist" },
  { href: "/feed", label: "Feed" },
  { href: "/studio", label: "Drip Studio" },
  { href: "/wardrobe", label: "Wardrobe" },
];

export function AppNav({ active }: { active: string }) {
  return (
    <header className="sticky top-0 z-20 border-b border-border/60 bg-background/90 px-4 py-3 backdrop-blur sm:px-6">
      <div className="mx-auto flex max-w-7xl items-center justify-between">
        <a href="/dashboard" className="text-base font-semibold tracking-tight">Dripcheck</a>
        <nav className="flex items-center gap-2">
          {LINKS.map((l) => (
            <a
              key={l.href}
              href={l.href}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                l.href === active
                  ? "border-silver/60 bg-card text-foreground"
                  : "border-border text-silver hover:border-silver/40 hover:text-foreground"
              }`}
            >
              {l.label}
            </a>
          ))}
        </nav>
      </div>
    </header>
  );
}
