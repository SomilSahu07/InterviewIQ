"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, Square, Trash2 } from "lucide-react";

interface Recording {
  url: string;
  blob: Blob;
  seconds: number;
}

export default function VoiceAnswer({
  onTranscript,
  onBusy,
}: {
  onTranscript: (text: string, seconds: number) => void;
  onBusy: (busy: boolean) => void;
}) {
  const [clip, setClip] = useState<Recording | null>(null);
  const [phase, setPhase] = useState<
    "idle" | "starting" | "recording" | "uploading"
  >("idle");
  const [elapsed, setElapsed] = useState(0);
  const [message, setMessage] = useState("");
  const recorder = useRef<MediaRecorder | null>(null);
  const mounted = useRef(false);
  const began = useRef(0);
  const ended = useRef(0);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      const current = recorder.current;
      if (current?.state === "recording") current.stop();
      current?.stream.getTracks().forEach((track) => track.stop());
    };
  }, []);
  useEffect(
    () => () => {
      if (clip) URL.revokeObjectURL(clip.url);
    },
    [clip],
  );
  useEffect(() => {
    if (phase !== "recording") return;
    const timer = window.setInterval(
      () => setElapsed(Math.floor((performance.now() - began.current) / 1000)),
      250,
    );
    return () => window.clearInterval(timer);
  }, [phase]);

  async function record() {
    setMessage("");
    setPhase("starting");
    onBusy(true);
    let stream: MediaStream | undefined;
    try {
      if (
        !navigator.mediaDevices?.getUserMedia ||
        typeof MediaRecorder === "undefined"
      ) {
        throw Error(
          "Recording is unavailable in this browser. You can type your answer below.",
        );
      }
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!mounted.current) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      const mimeType = [
        "audio/webm;codecs=opus",
        "audio/mp4",
        "audio/ogg;codecs=opus",
      ].find((type) => MediaRecorder.isTypeSupported(type));
      const current = new MediaRecorder(
        stream,
        mimeType ? { mimeType } : undefined,
      );
      recorder.current = current;
      const chunks: Blob[] = [];
      ended.current = 0;
      current.ondataavailable = (event) => {
        if (event.data.size) chunks.push(event.data);
      };
      current.onstop = () => {
        current.stream.getTracks().forEach((track) => track.stop());
        if (!mounted.current) return;
        const blob = new Blob(chunks, { type: current.mimeType });
        if (blob.size) {
          setClip({
            blob,
            url: URL.createObjectURL(blob),
            seconds: Math.max(
              0.01,
              ((ended.current || performance.now()) - began.current) / 1000,
            ),
          });
        } else
          setMessage("The recording was empty. Try again or type your answer.");
        setPhase("idle");
        onBusy(false);
      };
      current.onerror = () => {
        current.stream.getTracks().forEach((track) => track.stop());
        if (mounted.current) {
          setMessage(
            "The microphone stopped responding. You can type your answer.",
          );
          setPhase("idle");
          onBusy(false);
        }
      };
      current.stream.getTracks().forEach((track) =>
        track.addEventListener("ended", () => {
          ended.current = performance.now();
          if (current.state === "recording") current.stop();
        }),
      );
      began.current = performance.now();
      setElapsed(0);
      current.start(1000);
      setPhase("recording");
    } catch (error) {
      stream?.getTracks().forEach((t) => t.stop());
      if (mounted.current) {
        setMessage(
          error instanceof DOMException && error.name === "NotAllowedError"
            ? "Microphone access was denied. Allow access in the browser or type your answer."
            : error instanceof Error
              ? error.message
              : "Could not start the microphone.",
        );
        setPhase("idle");
        onBusy(false);
      }
    }
  }
  async function transcribe() {
    if (!clip) return;
    setPhase("uploading");
    onBusy(true);
    setMessage("");
    try {
      const data = new FormData();
      data.set("file", clip.blob, "answer");
      data.set("duration_seconds", String(clip.seconds));
      const response = await fetch("/api/v1/voice", {
        method: "POST",
        body: data,
      });
      const body = await response.json();
      if (!response.ok)
        throw Error(
          typeof body.detail === "string"
            ? body.detail
            : "Transcription failed. You can type your answer.",
        );
      if (mounted.current) {
        onTranscript(body.transcript, clip.seconds);
        setMessage("Transcript added. Review it before submitting.");
      }
    } catch (e) {
      if (mounted.current)
        setMessage(
          e instanceof Error ? e.message : "Transcription is unavailable.",
        );
    } finally {
      if (mounted.current) {
        setPhase("idle");
        onBusy(false);
      }
    }
  }
  return (
    <div className="iv-voice">
      <strong>Voice answer</strong>
      {phase === "recording" ? (
        <button
          type="button"
          onClick={() => {
            ended.current = performance.now();
            recorder.current?.stop();
          }}
        >
          <Square size={15} />
          Stop recording · {elapsed}s
        </button>
      ) : (
        !clip && (
          <button type="button" disabled={phase !== "idle"} onClick={record}>
            <Mic size={15} />
            {phase === "starting" ? "Waiting for microphone…" : "Record answer"}
          </button>
        )
      )}
      {clip && (
        <>
          <audio controls src={clip.url} aria-label="Replay your recording" />
          <small>
            {clip.seconds.toFixed(1)} seconds captured. Transcription sends this
            recording to OpenAI.
          </small>
          <div className="iv-buttons">
            <button
              type="button"
              disabled={phase !== "idle"}
              onClick={transcribe}
            >
              {phase === "uploading"
                ? "Transcribing…"
                : "Transcribe with OpenAI"}
            </button>
            <button
              type="button"
              disabled={phase !== "idle"}
              onClick={() => {
                setClip(null);
                setMessage("");
              }}
            >
              <Trash2 size={15} />
              Delete recording
            </button>
          </div>
        </>
      )}
      {message && <p role="status">{message}</p>}
    </div>
  );
}
