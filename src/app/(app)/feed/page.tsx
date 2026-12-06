"use client";

import { useEffect, useMemo, useState } from "react";
import { useAuth } from "@/lib/firebase/auth-context";
import { AppNav } from "@/components/app-nav";

interface Item {
  id: string;
  name: string;
  category: string;
  color: string;
  imageUrl: string;
  occasion?: string[];
  style?: string[];
  tags?: string[];
}

const VIBES = ["work", "date night", "street", "party", "weekend", "formal", "minimal", "vintage"];

export default function FeedPage() {
  const { token } = useAuth();
  const [items, setItems] = useState<Item[]>([]);
  const [filter, setFilter] = useState("all");
  const [open, setOpen] = useState<Item | null>(null);
  const [vibes, setVibes] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    fetch("/api/catalog", { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => setItems(Array.isArray(d) ? d : []));
  }, [token]);

  const chips = useMemo(() => ["all", ...Array.from(new Set(items.map((i) => i.category)))], [items]);
  const shown = filter === "all" ? items : items.filter((i) => i.category === filter);

  function close() { setOpen(null); setVibes([]); setResult(null); setError(null); }

  async function style() {
    if (!open) return;
    setBusy(true); setResult(null); setError(null);
    try {
      const res = await fetch("/api/feed/style", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ itemId: open.id, tags: vibes }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Something went wrong");
      setResult(data.imageUrl);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
    } finally { setBusy(false); }
  }

  return (
    <div className="min-h-screen">
      <AppNav active="/feed" />
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <div className="mb-5 flex flex-wrap items-center gap-2">
          {chips.map((c) => (
            <button key={c} onClick={() => setFilter(c)}
              className={`rounded-full border px-3.5 py-1.5 text-xs capitalize ${filter === c ? "border-foreground bg-foreground text-background" : "border-border text-silver hover:border-silver/50"}`}>
              {c}
            </button>
          ))}
        </div>
        <div className="columns-2 gap-4 sm:columns-3 lg:columns-4 xl:columns-5">
          {shown.map((it) => (
            <button key={it.id} onClick={() => setOpen(it)} className="group mb-4 block w-full break-inside-avoid overflow-hidden rounded-2xl border border-border bg-card text-left transition-transform hover:-translate-y-0.5">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={it.imageUrl} alt={it.name} loading="lazy" className="w-full object-cover" />
              <div className="p-3">
                <p className="truncate text-sm font-medium">{it.name}</p>
                <div className="mt-1.5 flex flex-wrap gap-1">
                  {[...(it.occasion ?? []), ...(it.style ?? [])].slice(0, 3).map((t) => (
                    <span key={t} className="rounded-full bg-accent/60 px-2 py-0.5 text-[10px] text-silver">{t}</span>
                  ))}
                </div>
              </div>
            </button>
          ))}
        </div>
        {items.length === 0 && <p className="py-20 text-center text-sm text-muted">Your feed fills up as you add clothes to your wardrobe.</p>}
      </main>

      {open && (
        <div className="fixed inset-0 z-30 flex items-center justify-center bg-black/70 p-4" onClick={close}>
          <div className="grid max-h-[92vh] w-full max-w-4xl grid-cols-1 gap-0 overflow-hidden rounded-2xl border border-border bg-card sm:grid-cols-2" onClick={(e) => e.stopPropagation()}>
            <div className="relative bg-black">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={result ?? open.imageUrl} alt={open.name} className="h-full max-h-[92vh] w-full object-contain" />
              {busy && (
                <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/60">
                  <div className="h-6 w-6 animate-spin rounded-full border-2 border-border border-t-foreground" />
                  <span className="text-sm text-silver">Styling you…</span>
                </div>
              )}
            </div>
            <div className="flex flex-col gap-4 overflow-y-auto p-6">
              <div>
                <h2 className="text-lg font-semibold">{open.name}</h2>
                <p className="text-xs capitalize text-muted">{open.category} · {open.color}</p>
              </div>
              <div>
                <p className="mb-2 text-xs font-medium text-silver">Tag the vibe</p>
                <div className="flex flex-wrap gap-2">
                  {VIBES.map((v) => (
                    <button key={v} onClick={() => setVibes((p) => (p.includes(v) ? p.filter((x) => x !== v) : [...p, v]))}
                      className={`rounded-full border px-3 py-1.5 text-xs ${vibes.includes(v) ? "border-foreground bg-foreground text-background" : "border-border text-silver hover:border-silver/50"}`}>
                      #{v.replace(" ", "")}
                    </button>
                  ))}
                </div>
              </div>
              <button onClick={style} disabled={busy}
                className="rounded-xl bg-foreground px-4 py-3 text-sm font-semibold text-background disabled:opacity-50">
                {busy ? "Generating…" : "Style me in this"}
              </button>
              {error && <p className="text-xs text-red-400">{error}</p>}
              {result && <p className="text-xs text-muted">Generated from your profile photo and this piece.</p>}
              <button onClick={close} className="mt-auto self-start text-xs text-muted hover:text-foreground">Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
