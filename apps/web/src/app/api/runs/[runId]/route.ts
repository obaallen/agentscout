import { NextResponse } from "next/server";

import { prisma } from "@/lib/prisma";

type Context = { params: Promise<{ runId: string }> };

export async function GET(_request: Request, context: Context) {
  const { runId } = await context.params;
  const run = await prisma.run.findUnique({
    where: { id: runId },
    include: {
      companies: {
        include: {
          leads: true,
        },
      },
    },
  });

  if (!run) {
    return NextResponse.json({ error: "Run not found" }, { status: 404 });
  }

  const leads = run.companies
    .flatMap((company) =>
      company.leads.map((lead) => ({
        id: lead.id,
        companyId: company.id,
        companyName: company.name,
        domain: company.domain,
        industry: company.industry,
        sizeEstimate: company.sizeEstimate,
        score: lead.score,
        qualification: lead.qualification,
        accountSummary: lead.accountSummary,
        signals: lead.signals,
        targetRoles: lead.targetRoles,
        outreach: lead.outreach,
        confidenceNotes: lead.confidenceNotes,
        reviewNotes: lead.reviewNotes,
        rankOrder: lead.rankOrder,
      }))
    )
    .sort((a, b) => (b.score ?? 0) - (a.score ?? 0));

  return NextResponse.json({
    run: {
      id: run.id,
      status: run.status,
      error: run.error,
      createdAt: run.createdAt,
      updatedAt: run.updatedAt,
      input: run.input,
    },
    stats: {
      companiesFound: run.companies.length,
      leadsGenerated: leads.length,
      strongFitCount: leads.filter((lead) => lead.qualification === "strong_fit").length,
      avgScore:
        leads.length > 0
          ? Math.round(leads.reduce((acc, lead) => acc + (lead.score ?? 0), 0) / leads.length)
          : 0,
    },
    leads,
  });
}
