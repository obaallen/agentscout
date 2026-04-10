"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

type RunResponse = {
  targetRoles?: {
    primaryRoles?: string[];
  } | null;
  outreach?: {
    coldEmail?: {
      body?: string;
    };
  } | null;
  run: {
    id: string;
    status: string;
    error: string | null;
  };
  stats: {
    companiesFound: number;
    leadsGenerated: number;
    strongFitCount: number;
    avgScore: number;
  };
  leads: Array<{
    id: string;
    companyName: string;
    domain: string;
    industry: string | null;
    sizeEstimate: string | null;
    score: number | null;
    qualification: string | null;
    accountSummary: string | null;
    targetRoles: RunResponse["targetRoles"];
    outreach: RunResponse["outreach"];
    confidenceNotes: string | null;
    reviewNotes: Record<string, unknown> | null;
  }>;
};

export default function RunDetailPage() {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;
  const [data, setData] = useState<RunResponse | null>(null);
  const [selectedLeadId, setSelectedLeadId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function poll() {
      const res = await fetch(`/api/runs/${runId}`, { cache: "no-store" });
      if (!res.ok || !active) return;
      const body = (await res.json()) as RunResponse;
      setData(body);
    }
    poll();
    const interval = setInterval(poll, 3000);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [runId]);

  const selectedLead = useMemo(
    () => data?.leads.find((lead) => lead.id === selectedLeadId) ?? data?.leads[0],
    [data?.leads, selectedLeadId]
  );

  if (!data) {
    return <main className="p-8 text-slate-200">Loading run...</main>;
  }

  const cards = [
    { label: "Companies found", value: data.stats.companiesFound },
    { label: "Leads generated", value: data.stats.leadsGenerated },
    { label: "Strong fit", value: data.stats.strongFitCount },
    { label: "Avg score", value: data.stats.avgScore },
  ];

  return (
    <main className="mx-auto min-h-screen w-full max-w-7xl px-6 py-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.2em] text-cyan-300">Run {data.run.id}</p>
          <h1 className="text-2xl font-semibold text-white">Signal-aware lead ranking</h1>
        </div>
        <Link href="/" className="rounded-lg border border-white/10 px-3 py-2 text-sm text-slate-200">
          New run
        </Link>
      </div>

      <section className="grid gap-4 md:grid-cols-4">
        {cards.map((card) => (
          <article key={card.label} className="rounded-2xl border border-white/10 bg-[#121620] p-4">
            <p className="text-xs uppercase text-slate-400">{card.label}</p>
            <p className="mt-2 text-2xl font-semibold text-white">{card.value}</p>
          </article>
        ))}
      </section>

      <section className="mt-6 grid gap-4 lg:grid-cols-12">
        <div className="rounded-2xl border border-white/10 bg-[#121620] p-4 lg:col-span-7">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">Ranked leads</h2>
            <span className="rounded-full bg-white/5 px-3 py-1 text-xs text-slate-300">Status: {data.run.status}</span>
          </div>
          <div className="space-y-2">
            {data.leads.map((lead) => (
              <button
                key={lead.id}
                onClick={() => setSelectedLeadId(lead.id)}
                className={`grid w-full grid-cols-[1.4fr_1fr_0.7fr] gap-3 rounded-xl border px-3 py-3 text-left text-sm ${
                  selectedLead?.id === lead.id ? "border-cyan-400 bg-cyan-500/10" : "border-white/10 bg-[#0f1115]"
                }`}
              >
                <div>
                  <p className="font-medium text-white">{lead.companyName}</p>
                  <p className="text-xs text-slate-400">{lead.domain}</p>
                </div>
                <p className="text-slate-300">{lead.qualification ?? "pending"}</p>
                <p className="text-right font-semibold text-cyan-300">{Math.round(lead.score ?? 0)}</p>
              </button>
            ))}
          </div>
        </div>

        <aside className="rounded-2xl border border-white/10 bg-[#121620] p-4 lg:col-span-5">
          <h2 className="text-lg font-semibold text-white">Lead drawer</h2>
          {selectedLead ? (
            <div className="mt-4 space-y-4 text-sm">
              <div>
                <p className="text-slate-400">Company</p>
                <p className="text-white">{selectedLead.companyName}</p>
                <p className="text-slate-500">{selectedLead.domain}</p>
              </div>
              <div>
                <p className="text-slate-400">Account summary</p>
                <p className="text-slate-200">{selectedLead.accountSummary ?? "Pending..."}</p>
              </div>
              <div>
                <p className="text-slate-400">Target roles</p>
                <p className="text-slate-200">{selectedLead.targetRoles?.primaryRoles?.join(", ") || "Pending..."}</p>
              </div>
              <div>
                <p className="text-slate-400">Cold email draft</p>
                <p className="text-slate-200">{selectedLead.outreach?.coldEmail?.body ?? "Pending..."}</p>
              </div>
              <div>
                <p className="text-slate-400">Confidence notes</p>
                <p className="text-slate-200">{selectedLead.confidenceNotes ?? "Pending..."}</p>
              </div>
            </div>
          ) : (
            <p className="mt-4 text-slate-400">No lead selected.</p>
          )}
        </aside>
      </section>
    </main>
  );
}
