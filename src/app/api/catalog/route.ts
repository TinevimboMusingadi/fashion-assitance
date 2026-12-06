import { NextResponse } from "next/server";
import { verifyAuthToken } from "@/lib/firebase/verify-token";
import { getUserWardrobe } from "@/lib/indexing/engine";
import { DEMO } from "@/lib/demo";
import { readFile } from "fs/promises";
import { join } from "path";

export async function GET(request: Request) {
  const auth = await verifyAuthToken(request);
  if (!auth) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  if (DEMO) {
    const raw = await readFile(join(process.cwd(), "data", "catalog.json"), "utf-8");
    return NextResponse.json(JSON.parse(raw));
  }
  const catalog = await getUserWardrobe(auth.uid);
  return NextResponse.json(catalog);
}
