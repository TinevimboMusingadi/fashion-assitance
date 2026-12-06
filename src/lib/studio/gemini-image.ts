import { GoogleGenAI } from "@google/genai";
import { mkdir, writeFile } from "fs/promises";
import { join } from "path";
import { DEMO } from "@/lib/demo";
import { uploadFile } from "@/lib/storage/gcs-client";

export interface InlineImage { data: string; mime: string }

/** Calls Gemini image generation and returns the first image as a Buffer. */
export async function generateImage(
  prompt: string,
  refs: InlineImage[] = [],
  aspectRatio = "3:4",
): Promise<Buffer> {
  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) throw new Error("GEMINI_API_KEY is not set");
  const ai = new GoogleGenAI({ apiKey });
  const response = await ai.models.generateContent({
    model: "gemini-3.1-flash-image-preview",
    contents: [
      { text: prompt },
      ...refs.map((r) => ({ inlineData: { mimeType: r.mime, data: r.data } })),
    ],
    config: { responseModalities: ["TEXT", "IMAGE"], imageConfig: { aspectRatio, imageSize: "1K" } },
  });
  const parts = response.candidates?.[0]?.content?.parts ?? [];
  for (const p of parts) {
    if (p.inlineData?.data) return Buffer.from(p.inlineData.data, "base64");
  }
  throw new Error("The model returned no image");
}

/** Saves a generated image (local data/ in demo mode, GCS otherwise); returns a viewable URL. */
export async function saveGenerated(uid: string, prefix: string, png: Buffer): Promise<string> {
  const filename = `${prefix}-${Date.now()}.png`;
  if (DEMO) {
    const dir = join(process.cwd(), "data", "generated");
    await mkdir(dir, { recursive: true });
    await writeFile(join(dir, filename), png);
    return `/api/image?path=${encodeURIComponent(`generated/${filename}`)}`;
  }
  const { storagePath } = await uploadFile(uid, "generated", filename, png, "image/png");
  return `/api/image?path=${encodeURIComponent(storagePath)}`;
}
