"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { useAuth } from "@/lib/firebase/auth-context";
import Link from "next/link";

const WS_URL =
  typeof window !== "undefined"
    ? (process.env.NEXT_PUBLIC_INTERACTIVE_AGENT_WS || "").replace(
        /^http:/,
        "ws:"
      ).replace(/^https:/, "wss:")
    : "";

export default function LiveAgentPage() {
  const { user, token } = useAuth();
  const [connected, setConnected] = useState(false);
  const [transcript, setTranscript] = useState<{ role: string; text: string }[]>(
    []
  );
  const [screenshotB64, setScreenshotB64] = useState<string | null>(null);
  const [micOn, setMicOn] = useState(false);
  const [transcriptOpenOnMobile, setTranscriptOpenOnMobile] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const screenshotImgRef = useRef<HTMLImageElement | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const nextPlayTimeRef = useRef(0);
  const lastAudioSentRef = useRef<number | null>(null);
  const lastTranscriptRef = useRef<number | null>(null);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (processorRef.current) {
      try {
        processorRef.current.disconnect();
      } catch {
        // ignore
      }
      processorRef.current = null;
    }
    setConnected(false);
    setMicOn(false);
  }, []);

  useEffect(() => {
    return () => disconnect();
  }, [disconnect]);

  const playAudio = useCallback((base64Data: string) => {
    const ctx = audioContextRef.current;
    if (!ctx) return;
    try {
      const bytes = Uint8Array.from(atob(base64Data), (c) => c.charCodeAt(0));
      const buffer = ctx.createBuffer(1, bytes.length / 2, 24000);
      const channel = buffer.getChannelData(0);
      const view = new DataView(bytes.buffer);
      for (let i = 0; i < channel.length; i++)
        channel[i] = view.getInt16(i * 2, true) / 32768;
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.connect(ctx.destination);
      const now = ctx.currentTime;
      const start = Math.max(now, nextPlayTimeRef.current);
      source.start(start);
      nextPlayTimeRef.current = start + buffer.duration;
    } catch {
      // ignore decode/play errors
    }
  }, []);

  const connect = useCallback(() => {
    if (!WS_URL) {
      setTranscript((t) => [
        ...t,
        {
          role: "system",
          text: "NEXT_PUBLIC_INTERACTIVE_AGENT_WS is not set. Configure the backend URL.",
        },
      ]);
      return;
    }
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      const connectUrl =
        typeof window !== "undefined"
          ? `${window.location.origin}/dashboard`
          : "http://localhost:3000/dashboard";
      ws.send(JSON.stringify({ type: "connect", url: connectUrl }));
      if (token) ws.send(JSON.stringify({ type: "auth", token }));
    };

    ws.onclose = () => {
      wsRef.current = null;
      setConnected(false);
      setMicOn(false);
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === "audio" && msg.data) playAudio(msg.data);
        if (msg.type === "transcription" && msg.text?.trim())
          setTranscript((t) => {
            lastTranscriptRef.current = Date.now();
            const role = (msg.role === "user" ? "user" : "model") as "user" | "model";
            const text = String(msg.text).trim().replace(/\s+/g, " ");
            if (!text) return t;
            if (t.length > 0 && t[t.length - 1].role === role) {
              const prev = t[t.length - 1].text;
              const noSpace =
                !prev ||
                /[\s.!?,;:]$/.test(prev) ||
                /^[.!?,;:]/.test(text);
              const joined = noSpace ? prev + text : prev + " " + text;
              return t.slice(0, -1).concat([
                { role, text: joined.replace(/\s+/g, " ").trim() },
              ]);
            }
            return [...t, { role, text }];
          });
        if (msg.type === "screenshot" && msg.data)
          setScreenshotB64(msg.data);
      } catch {
        // ignore
      }
    };
  }, [token, playAudio]);

  const toggleMic = useCallback(() => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    if (micOn) {
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
      processorRef.current?.disconnect();
      processorRef.current = null;
      setMicOn(false);
      return;
    }
    const ctx = audioContextRef.current || new AudioContext({ sampleRate: 16000 });
    audioContextRef.current = ctx;
    navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
      streamRef.current = stream;
      const source = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);
      processor.onaudioprocess = (e) => {
        if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN)
          return;
        const input = e.inputBuffer.getChannelData(0);
        const pcm = new Int16Array(input.length);
        for (let i = 0; i < input.length; i++)
          pcm[i] = Math.max(-32768, Math.min(32767, input[i] * 32768));
        const b64 = btoa(
          String.fromCharCode(...new Uint8Array(pcm.buffer))
        );
        wsRef.current.send(JSON.stringify({ type: "audio", data: b64 }));
        lastAudioSentRef.current = Date.now();
      };
      source.connect(processor);
      processor.connect(ctx.destination);
      processorRef.current = processor;
      setMicOn(true);
    }).catch(() => {
      setTranscript((t) => [
        ...t,
        { role: "system", text: "Microphone access denied." },
      ]);
    });
  }, [micOn]);

  useEffect(() => {
    const id = window.setInterval(() => {
      const lastAudio = lastAudioSentRef.current;
      const lastTx = lastTranscriptRef.current;
      if (!lastAudio) return;
      const now = Date.now();
      if (now - lastAudio > 10000 && (!lastTx || now - lastTx > 10000)) {
        setTranscript((t) => [
          ...t,
          {
            role: "system",
            text:
              "Network might be slow right now; responses from the agent can be delayed.",
          },
        ]);
        lastAudioSentRef.current = null;
      }
    }, 4000);
    return () => window.clearInterval(id);
  }, []);

  return (
    <div className="min-h-[100dvh] bg-background px-3 py-4 sm:px-4 sm:py-6">
      <div className="mx-auto max-w-6xl">
        <div className="overflow-hidden rounded-2xl border border-border/60 bg-card/90 shadow-xl backdrop-blur-md">
          <header className="flex flex-wrap items-center justify-between gap-3 border-b border-border/40 px-4 py-3">
            <div className="flex items-center gap-3">
              <Link
                href="/dashboard"
                className="text-sm text-muted hover:text-foreground"
              >
                ← Dashboard
              </Link>
              <h1 className="text-lg font-semibold text-foreground">
                Interactive agent
              </h1>
            </div>
            <div className="flex items-center gap-2">
              {!connected ? (
                <button
                  type="button"
                  onClick={connect}
                  className="rounded-lg bg-foreground px-4 py-2 text-sm font-medium text-background hover:bg-foreground/90"
                >
                  Connect
                </button>
              ) : (
                <>
                  <button
                    type="button"
                    onClick={toggleMic}
                    className={`rounded-lg border px-4 py-2 text-sm font-medium ${
                      micOn
                        ? "border-green-500/60 bg-green-500/10 text-green-600"
                        : "border-border text-muted hover:text-foreground"
                    }`}
                  >
                    Mic {micOn ? "On" : "Off"}
                  </button>
                  <button
                    type="button"
                    onClick={disconnect}
                    className="rounded-lg border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-card"
                  >
                    Disconnect
                  </button>
                </>
              )}
            </div>
          </header>

          <main className="flex flex-col md:flex-row">
            <section className="flex min-h-[50vh] flex-1 flex-col border-b border-border/40 p-4 md:min-h-[60vh] md:border-b-0 md:border-r md:border-border/40">
              <h2 className="mb-2 text-sm font-medium text-foreground">
                Browser view
              </h2>
              <div className="flex min-h-[40vh] flex-1 overflow-hidden rounded-lg border border-border/70 bg-background md:min-h-[55vh]">
                {screenshotB64 ? (
                  <img
                    ref={screenshotImgRef}
                    src={`data:image/jpeg;base64,${screenshotB64}`}
                    alt="Agent browser"
                    className="h-full w-full cursor-pointer object-contain"
                    onClick={(e) => {
                      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN)
                        return;
                      const img = e.currentTarget;
                      const w = img.clientWidth || 1;
                      const h = img.clientHeight || 1;
                      const nw = img.naturalWidth || 1;
                      const nh = img.naturalHeight || 1;
                      const scale = Math.min(w / nw, h / nh);
                      const cw = nw * scale;
                      const ch = nh * scale;
                      const left = (w - cw) / 2;
                      const top = (h - ch) / 2;
                      const localX = e.nativeEvent.offsetX - left;
                      const localY = e.nativeEvent.offsetY - top;
                      const x = Math.round(
                        Math.max(0, Math.min(999, (localX / cw) * 999))
                      );
                      const y = Math.round(
                        Math.max(0, Math.min(999, (localY / ch) * 999))
                      );
                      const isTypeClick = e.altKey || e.shiftKey;
                      if (isTypeClick) {
                        const text = window.prompt(
                          "Enter text to type at this location:"
                        );
                        if (!text) return;
                        try {
                          wsRef.current.send(
                            JSON.stringify({ type: "type_text_at", x, y, text })
                          );
                        } catch {
                          // ignore
                        }
                        return;
                      }
                      try {
                        wsRef.current.send(
                          JSON.stringify({ type: "click_at", x, y })
                        );
                      } catch {
                        // ignore
                      }
                    }}
                  />
                ) : (
                  <div className="flex h-full min-h-[200px] w-full items-center justify-center text-sm text-muted">
                    {connected
                      ? "Waiting for screenshot…"
                      : "Connect to start"}
                  </div>
                )}
              </div>
            </section>

            <section className="flex w-full flex-col md:w-80 md:min-w-[320px] md:flex-shrink-0">
              <button
                type="button"
                onClick={() => setTranscriptOpenOnMobile((v) => !v)}
                className="flex w-full items-center justify-between border-b border-border/40 px-4 py-3 text-left text-sm font-medium text-foreground md:hidden"
              >
                Transcript
                <span className="text-muted">
                  {transcriptOpenOnMobile ? "▼" : "▶"}
                </span>
              </button>
              <h2 className="mb-2 hidden border-b border-border/40 px-4 pt-4 text-sm font-medium text-foreground md:block md:border-b-0">
                Transcript
              </h2>
              <div
                className={`flex-1 overflow-y-auto p-3 text-sm md:!block ${
                  transcriptOpenOnMobile ? "block max-h-[45vh]" : "hidden"
                }`}
              >
                {transcript.length === 0 ? (
                  <p className="text-muted">
                    {connected
                      ? "Speak or use the agent. Transcript will appear here."
                      : "Click Connect and allow the microphone to talk to the agent."}
                  </p>
                ) : (
                  transcript.map((entry, i) => (
                    <p
                      key={i}
                      className={
                        entry.role === "user"
                          ? "text-foreground"
                          : entry.role === "system"
                            ? "text-amber-600"
                            : "text-muted"
                      }
                    >
                      {entry.role === "user" && "You: "}
                      {entry.role === "model" && "Agent: "}
                      {entry.text}
                    </p>
                  ))
                )}
              </div>
            </section>
          </main>
        </div>
      </div>
    </div>
  );
}
