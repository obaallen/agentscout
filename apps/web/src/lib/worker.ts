import crypto from "node:crypto";

export async function triggerWorker(runId: string): Promise<void> {
  const workerBaseUrl = process.env.WORKER_BASE_URL;
  const workerSharedSecret = process.env.WORKER_SHARED_SECRET;
  if (!workerBaseUrl || !workerSharedSecret) {
    throw new Error("Worker configuration missing");
  }

  const payload = JSON.stringify({ runId });
  const timestamp = Date.now().toString();
  const signature = crypto.createHmac("sha256", workerSharedSecret).update(`${timestamp}.${payload}`).digest("hex");

  const response = await fetch(`${workerBaseUrl}/runs/trigger`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "x-worker-timestamp": timestamp,
      "x-worker-signature": signature,
    },
    body: payload,
  });

  if (!response.ok) {
    const body = await response.text();
    throw new Error(`Worker trigger failed: ${response.status} ${body}`);
  }
}
