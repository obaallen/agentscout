"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

export default function Home() {
  const router = useRouter();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    const formData = new FormData(event.currentTarget);
    const payload = {
      productDescription: String(formData.get("productDescription") || ""),
      targetCustomerProfile: String(formData.get("targetCustomerProfile") || ""),
      industryOrNiche: String(formData.get("industryOrNiche") || ""),
      constraints: String(formData.get("constraints") || ""),
    };

    const response = await fetch("/api/runs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    setIsSubmitting(false);

    if (!response.ok) {
      setError(body.error || "Could not create run");
      return;
    }
    router.push(`/runs/${body.runId}`);
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-6 px-6 py-8">
      <header className="rounded-3xl border border-white/10 bg-[#0f1115] p-8">
        <p className="text-xs uppercase tracking-[0.24em] text-cyan-300">Signal-aware AI SDR Copilot</p>
        <h1 className="mt-4 text-4xl font-semibold leading-tight text-white">Build a ranked lead list with account research and outreach drafts.</h1>
      </header>

      <section className="grid gap-6 lg:grid-cols-12">
        <article className="rounded-3xl border border-white/10 bg-[#121620] p-6 lg:col-span-8">
          <h2 className="text-xl font-semibold text-white">New Run</h2>
          <form onSubmit={onSubmit} className="mt-5 grid gap-4">
            <label className="grid gap-2">
              <span className="text-sm text-slate-300">Product description</span>
              <textarea required name="productDescription" className="h-28 rounded-xl border border-white/10 bg-[#0f1115] px-3 py-2 text-sm text-white outline-none focus:border-cyan-400" />
            </label>
            <label className="grid gap-2">
              <span className="text-sm text-slate-300">Target customer profile</span>
              <textarea required name="targetCustomerProfile" className="h-24 rounded-xl border border-white/10 bg-[#0f1115] px-3 py-2 text-sm text-white outline-none focus:border-cyan-400" />
            </label>
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="grid gap-2">
                <span className="text-sm text-slate-300">Industry or niche</span>
                <input required name="industryOrNiche" className="rounded-xl border border-white/10 bg-[#0f1115] px-3 py-2 text-sm text-white outline-none focus:border-cyan-400" />
              </label>
              <label className="grid gap-2">
                <span className="text-sm text-slate-300">Optional constraints</span>
                <input name="constraints" className="rounded-xl border border-white/10 bg-[#0f1115] px-3 py-2 text-sm text-white outline-none focus:border-cyan-400" />
              </label>
            </div>
            {error ? <p className="text-sm text-rose-400">{error}</p> : null}
            <button
              type="submit"
              disabled={isSubmitting}
              className="mt-2 w-fit rounded-xl bg-cyan-400 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? "Starting..." : "Start run"}
            </button>
          </form>
        </article>

        <aside className="rounded-3xl border border-white/10 bg-[#121620] p-6 lg:col-span-4">
          <h3 className="text-lg font-semibold text-white">V1 output</h3>
          <ul className="mt-4 space-y-2 text-sm text-slate-300">
            <li>20-50 matched companies</li>
            <li>Signals and account briefs</li>
            <li>Qualification and scoring</li>
            <li>Top-10 outreach drafts</li>
            <li>Reviewer confidence notes</li>
          </ul>
        </aside>
      </section>
    </main>
  );
}
