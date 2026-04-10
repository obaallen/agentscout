import { RunStatus } from "@prisma/client";
import { NextResponse } from "next/server";
import { z } from "zod";

import { prisma } from "@/lib/prisma";
import { triggerWorker } from "@/lib/worker";

const createRunSchema = z.object({
  productDescription: z.string().min(8),
  targetCustomerProfile: z.string().min(8),
  industryOrNiche: z.string().min(2),
  constraints: z.string().optional(),
});

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const input = createRunSchema.parse(body);

    const run = await prisma.run.create({
      data: {
        status: RunStatus.queued,
        input,
      },
    });

    try {
      await triggerWorker(run.id);
    } catch (error) {
      await prisma.run.update({
        where: { id: run.id },
        data: { status: RunStatus.failed, error: error instanceof Error ? error.message : "Trigger failed" },
      });
      throw error;
    }

    return NextResponse.json({ runId: run.id }, { status: 201 });
  } catch (error) {
    if (error instanceof z.ZodError) {
      return NextResponse.json({ error: "Invalid input", details: error.issues }, { status: 400 });
    }
    return NextResponse.json({ error: error instanceof Error ? error.message : "Unknown error" }, { status: 500 });
  }
}
