"use client";

import { useState } from "react";
import { useAuth } from "@/lib/firebase/auth-context";
import { AppNav } from "@/components/app-nav";

const KINDS = [
  { id: "garment", label: "New garment", hint: "Flat-lay product shot" },
  { id: "outfit", label: "Full outfit", hint: "Styled on a mannequin" },
  { id: "techpack", label: "Tech sketch", hint: "Front/back flat with callouts" },
];

const EXAMPLES = [
  "Oversized linen shirt in sage green with a mandarin collar and hidden buttons",
  "Wedding guest outfit: burnt orange wrap dress, gold accents, modest sleeves",
  "Patchwork denim jacket made from reclaimed jeans, cropped fit",
];

interface Design { id: number; url: string; brief: string; kind: string }

export default function StudioPage() {
  const { token } = useAuth();
  const [kind, setKind] = useState("garment");
  const [brief, setBrief] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [designs, setDesigns] = useState<Design[]>([]);
  const [active, setActive] = useState<Design | null>(null);

  async function generate() {
    if (!brief.trim()) return;
    setBusy(true); setError(null);
    try {
      const res = await fetch("/api/studio", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ brief, kind }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Something went wrong");
      const d = { id: Date.now(), url: data.imageUrl, brief, kind };
      setDesigns((p) => [d, ...p]);
      setActive(d);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally { setBusy(false); }
  }

  return (
    <div className="min-h-screen">
      <AppNav active="/studio" />
      <main className="mx-auto grid max-w-7xl gap-6 px-4 py-6 sm:px-6 lg:grid-cols-[380px_1fr]">
        <section className="flex flex-col gap-4">
          <div>
            <h1 className="text-xl font-semibold">Drip Studio</h1>
            <p className="mt-1 text-sm text-muted">Design new clothes and outfits from a brief. Built for tailors and designers.</p>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {KINDS.map((k) => (
              <button key={k.id} onClick={() => setKind(k.id)}
                className={`rounded-xl border p-3 text-left ${kind === k.id ? "border-foreground bg-card" : "border-border text-silver hover:border-silver/50"}`}>
                <p className="text-xs font-semibold">{k.label}</p>
                <p className="mt-0.5 text-[10px] text-muted">{k.hint}</p>
              </button>
            ))}
          </div>
          <textarea value={brief} onChange={(e) => setBrief(e.target.value)} rows={5} maxLength={600}
            placeholder="Describe fabric, cut, colour, occasion…"
            className="w-full resize-none rounded-xl border border-border bg-card p-3 text-sm outline-none focus:border-silver/60" />
          <div className="flex flex-wrap gap-2">
            {EXAMPLES.map((e) => (
              <button key={e} onClick={() => setBrief(e)} className="rounded-full border border-border px-3 py-1 text-[11px] text-silver hover:border-silver/50">
                {e.split(" ").slice(0, 4).join(" ")}…
              </button>
            ))}
          </div>
          <button onClick={generate} disabled={busy || !brief.trim()}
            className="rounded-xl bg-foreground px-4 py-3 text-sm font-semibold text-background disabled:opacity-40">
            {busy ? "Designing…" : "Generate design"}
          </button>
          {error && <p className="text-xs text-red-400">{error}</p>}
        </section>

        <section className="flex flex-col gap-4">
          <div className="relative flex min-h-[420px] items-center justify-center overflow-hidden rounded-2xl border border-border bg-card">
            {active ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={active.url} alt={active.brief} className="max-h-[70vh] w-auto object-contain" />
            ) : (
              <p className="text-sm text-muted">Your design appears here.</p>
            )}
            {busy && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/60">
                <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-foreground" />
                <span className="text-sm text-silver">Sketching your design…</span>
              </div>
            )}
          </div>
          {designs.length > 1 && (
            <div className="flex gap-3 overflow-x-auto">
              {designs.map((d) => (
                // eslint-disable-next-line @next/next/no-img-element
                <img key={d.id} src={d.url} alt={d.brief} onClick={() => setActive(d)}
                  className={`h-24 w-20 shrink-0 cursor-pointer rounded-lg border object-cover ${active?.id === d.id ? "border-foreground" : "border-border"}`} />
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
