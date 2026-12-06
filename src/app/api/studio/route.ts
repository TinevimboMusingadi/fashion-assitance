import { NextResponse } from "next/server";
import { verifyAuthToken } from "@/lib/firebase/verify-token";
import { generateImage, saveGenerated } from "@/lib/studio/gemini-image";

export const maxDuration = 120;

const KINDS: Record<string, string> = {
  garment: "a single new garment, flat-lay on a plain light background, product-photo style, front view",
  outfit: "a complete new outfit styled on a faceless fashion mannequin, full length, studio lighting",
  techpack: "a technical fashion flat sketch of the garment, front and back views, clean line art on white, with small callout labels for seams, stitching and fabric",
};

/** Drip Studio: design a new garment or outfit from a text brief. */
export async function POST(request: Request) {
  const auth = await verifyAuthToken(request);
  if (!auth) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const { brief, kind } = (await request.json()) as { brief?: string; kind?: string };
  if (!brief?.trim() || brief.length > 600) {
    return NextResponse.json({ error: "Describe the design in under 600 characters" }, { status: 400 });
  }
  const what = KINDS[kind ?? "garment"] ?? KINDS.garment;
  try {
    const png = await generateImage(`Design ${what}. Brief from a tailor/designer: ${brief.trim()}. No text or logos unless asked.`);
    const imageUrl = await saveGenerated(auth.uid, `studio-${kind ?? "garment"}`, png);
    return NextResponse.json({ imageUrl });
  } catch (e) {
    return NextResponse.json({ error: e instanceof Error ? e.message : "Generation failed" }, { status: 502 });
  }
}
