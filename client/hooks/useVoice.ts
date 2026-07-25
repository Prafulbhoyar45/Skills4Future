"use client";

import * as React from "react";
import type { ChatLanguage } from "@/store";

/**
 * Browser-native voice (Web Speech API) — no paid cloud provider.
 *   • STT via SpeechRecognition / webkitSpeechRecognition
 *   • TTS via speechSynthesis
 * Language-aware for English / Hindi / Gujarati. Everything degrades gracefully: if the browser
 * does not support an API, the corresponding capability reports `supported: false` and the UI shows
 * a fallback instead of pretending to work. No speech is ever fabricated.
 */

export const VOICE_BCP47: Record<ChatLanguage, string> = {
  en: "en-US",
  hi: "hi-IN",
  gu: "gu-IN",
};

// Minimal typings for the Web Speech API (not in the standard DOM lib).
interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  start(): void;
  stop(): void;
  abort(): void;
  onresult: ((e: unknown) => void) | null;
  onerror: ((e: unknown) => void) | null;
  onend: (() => void) | null;
}
type RecognitionCtor = new () => SpeechRecognitionLike;

function recognitionCtor(): RecognitionCtor | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as {
    SpeechRecognition?: RecognitionCtor;
    webkitSpeechRecognition?: RecognitionCtor;
  };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null;
}

export interface VoiceSupport {
  stt: boolean;
  tts: boolean;
}

export function useVoiceSupport(): VoiceSupport {
  const [support, setSupport] = React.useState<VoiceSupport>({ stt: false, tts: false });
  React.useEffect(() => {
    setSupport({
      stt: recognitionCtor() != null,
      tts: typeof window !== "undefined" && "speechSynthesis" in window,
    });
  }, []);
  return support;
}

// ---------------- Speech-to-text ----------------
export function useSpeechToText(language: ChatLanguage) {
  const support = useVoiceSupport();
  const [listening, setListening] = React.useState(false);
  const [transcript, setTranscript] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const recRef = React.useRef<SpeechRecognitionLike | null>(null);
  const finalRef = React.useRef("");

  const stop = React.useCallback(() => {
    try {
      recRef.current?.stop();
    } catch {
      /* ignore */
    }
    setListening(false);
  }, []);

  const start = React.useCallback(
    (onFinal?: (text: string) => void) => {
      const Ctor = recognitionCtor();
      if (!Ctor) {
        setError("Speech recognition is not supported in this browser.");
        return;
      }
      setError(null);
      finalRef.current = "";
      setTranscript("");
      const rec = new Ctor();
      rec.lang = VOICE_BCP47[language] ?? "en-US";
      rec.continuous = false;
      rec.interimResults = true;
      rec.onresult = (e: unknown) => {
        const ev = e as { results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> };
        let interim = "";
        for (let i = 0; i < ev.results.length; i++) {
          const res = ev.results[i];
          if (!res) continue;
          const text = res[0]?.transcript ?? "";
          if (res.isFinal) finalRef.current += text;
          else interim += text;
        }
        setTranscript((finalRef.current + interim).trim());
      };
      rec.onerror = (e: unknown) => {
        const err = (e as { error?: string }).error;
        if (err && err !== "no-speech" && err !== "aborted") setError(`Voice error: ${err}`);
        setListening(false);
      };
      rec.onend = () => {
        setListening(false);
        const finalText = finalRef.current.trim();
        if (finalText && onFinal) onFinal(finalText);
      };
      recRef.current = rec;
      try {
        rec.start();
        setListening(true);
      } catch {
        setError("Could not start the microphone.");
      }
    },
    [language],
  );

  React.useEffect(() => () => stop(), [stop]);

  return { supported: support.stt, listening, transcript, error, start, stop };
}

// ---------------- Text-to-speech ----------------
export function useTextToSpeech() {
  const support = useVoiceSupport();
  const [speaking, setSpeaking] = React.useState(false);
  const [paused, setPaused] = React.useState(false);

  const pickVoice = React.useCallback((lang: string): SpeechSynthesisVoice | undefined => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return undefined;
    const voices = window.speechSynthesis.getVoices();
    const prefix = lang.split("-")[0] ?? lang;
    return voices.find((v) => v.lang === lang) ?? voices.find((v) => v.lang.startsWith(prefix));
  }, []);

  const cancel = React.useCallback(() => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    setSpeaking(false);
    setPaused(false);
  }, []);

  const speak = React.useCallback(
    (text: string, language: ChatLanguage = "en") => {
      if (!support.tts || !text.trim()) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      const lang = VOICE_BCP47[language] ?? "en-US";
      u.lang = lang;
      const v = pickVoice(lang);
      if (v) u.voice = v;
      u.onend = () => {
        setSpeaking(false);
        setPaused(false);
      };
      u.onerror = () => {
        setSpeaking(false);
        setPaused(false);
      };
      setSpeaking(true);
      setPaused(false);
      window.speechSynthesis.speak(u);
    },
    [support.tts, pickVoice],
  );

  const pause = React.useCallback(() => {
    if (support.tts && window.speechSynthesis.speaking && !window.speechSynthesis.paused) {
      window.speechSynthesis.pause();
      setPaused(true);
    }
  }, [support.tts]);

  const resume = React.useCallback(() => {
    if (support.tts && window.speechSynthesis.paused) {
      window.speechSynthesis.resume();
      setPaused(false);
    }
  }, [support.tts]);

  React.useEffect(() => () => cancel(), [cancel]);

  return { supported: support.tts, speaking, paused, speak, pause, resume, cancel };
}
