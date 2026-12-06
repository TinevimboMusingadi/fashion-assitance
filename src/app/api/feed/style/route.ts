import { NextResponse } from "next/server";
import { readFile } from "fs/promises";
import { join } from "path";
import { verifyAuthToken } from "@/lib/firebase/verify-token";
import { getUserWardrobe, getUserPersonPhotos } from "@/lib/indexing/engine";
import { downloadFile } from "@/lib/storage/gcs-client";
import { DEMO } from "@/lib/demo";
import { generateImage, saveGenerated, type InlineImage } from "@/lib/studio/gemini-image";

export const maxDuration = 120;

const mimeOf = (p: string) => (/\.(jpe?g)$/i.test(p) ? "image/jpeg" : "image/png");

/** Feed: the user tags an outfit with a vibe, then sees themselves wearing it. */
export async function POST(request: Request) {
  const auth = await verifyAuthToken(request);
  if (!auth) return NextResponse.json({ error: "Unauthorized" }, { status: 401 });

  const { itemId, tags } = (await request.json()) as { itemId?: string; tags?: string[] };
  if (!itemId) return NextResponse.json({ error: "itemId is required" }, { status: 400 });
  const vibe = (tags ?? []).filter((t) => typeof t === "string").slice(0, 5).join(", ") || "everyday";

  try {
    let item: { name: string; imageUrl: string; storagePath?: string } | undefined;
    let person: InlineImage;
    let itemImg: InlineImage;
    if (DEMO) {
      const catalog = JSON.parse(await readFile(join(process.cwd(), "data", "catalog.json"), "utf-8"));
      item = catalog.find((c: { id: string }) => c.id === itemId);
      if (!item) return NextResponse.json({ error: "Item not found" }, { status: 404 });
      const rel = decodeURIComponent(new URL(item.imageUrl, "http://x").searchParams.get("path") ?? "");
      itemImg = { data: (await readFile(join(process.cwd(), "data", rel))).toString("base64"), mime: mimeOf(rel) };
      person = { data: (await readFile(join(process.cwd(), "data", "me", "tineinblue.jpeg"))).toString("base64"), mime: "image/jpeg" };
    } else {
      const wardrobe = await getUserWardrobe(auth.uid);
      item = wardrobe.find((c) => c.id === itemId);
      const photos = await getUserPersonPhotos(auth.uid);
      if (!item?.storagePath) return NextResponse.json({ error: "Item not found" }, { status: 404 });
      if (!photos.length) return NextResponse.json({ error: "Upload a photo of yourself first" }, { status: 400 });
      const itemBuf = await downloadFile("wardrobes", item.storagePath);
      const personPath = (photos[0] as { path?: string; storagePath?: string }).storagePath ?? (photos[0] as { path: string }).path;
      const personBuf = await downloadFile("profiles", personPath);
      itemImg = { data: itemBuf.toString("base64"), mime: mimeOf(item.storagePath) };
      person = { data: personBuf.toString("base64"), mime: mimeOf(personPath) };
    }
    const png = await generateImage(
      `Photorealistic full-body fashion photo of the person in the first image wearing the clothing item in the second image (${item.name}), styled for a "${vibe}" look with complementary pieces. Preserve the person's face and body. Natural pose, clean background.`,
      [person, itemImg],
    );
    const imageUrl = await saveGenerated(auth.uid, "feed", png);
    return NextResponse.json({ imageUrl });
  } catch (e) {
    return NextResponse.json({ error: e instanceof Error ? e.message : "Generation failed" }, { status: 502 });
  }
}
