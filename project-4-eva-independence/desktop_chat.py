"""Windows desktop conversation window for Slobodna EVA.

Uses Tkinter, the existing Project 4 SQLite memory, and the local Ollama model.
Speech recognition is an optional, explicitly installed offline Whisper add-on.
"""
from __future__ import annotations

import argparse
import threading
import uuid
from pathlib import Path

from eva_core import MemoryStore, ModelClient
from chat_service import (
    DEFAULT_BASE_URL,
    DEFAULT_MEMORY_DB,
    DEFAULT_MODEL,
    build_chat_messages,
    model_is_available,
    validate_local_ollama_url,
)
from voice_input import OfflineVoiceInput


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Open the Slobodna EVA desktop chat.")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--memory-db", type=Path, default=DEFAULT_MEMORY_DB)
    parser.add_argument("--voice-model", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        base_url = validate_local_ollama_url(args.base_url)
    except ValueError as exc:
        parser.error(str(exc))

    try:
        import tkinter as tk
        from tkinter import messagebox, scrolledtext, ttk
    except ImportError:
        print("Ova Python instalacija nema Tkinter. Instaliraj Python s Tcl/Tk podrškom.")
        return 2

    class EVAChatWindow:
        def __init__(self, root):
            self.root = root
            self.root.title("EVA — Slobodna EVA")
            self.root.geometry("1040x760")
            self.root.minsize(720, 520)
            self.root.configure(bg="#212121")
            self.store = MemoryStore(args.memory_db)
            self.client = ModelClient("ollama", base_url, args.model, timeout=180)
            self.session_id = "desktop_" + uuid.uuid4().hex[:16]
            self.busy = False
            self.voice = OfflineVoiceInput(args.voice_model) if args.voice_model else OfflineVoiceInput()
            self.recording = False
            self._build()
            self.root.after(150, self._check_model)

        def _build(self):
            header = tk.Frame(self.root, bg="#171717", height=58)
            header.pack(fill="x")
            header.pack_propagate(False)
            tk.Label(
                header, text="EVA", bg="#171717", fg="#f4f4f4",
                font=("Segoe UI", 16, "bold")
            ).pack(side="left", padx=(22, 8), pady=12)
            tk.Label(
                header, text="Slobodna EVA  ·  lokalni razgovor",
                bg="#171717", fg="#a7a7a7", font=("Segoe UI", 10)
            ).pack(side="left", pady=16)
            self.status = tk.Label(
                header, text="Provjeravam lokalni model…",
                bg="#171717", fg="#b8b8b8", font=("Segoe UI", 9)
            )
            self.status.pack(side="right", padx=20)

            self.transcript = scrolledtext.ScrolledText(
                self.root, wrap="word", state="disabled",
                bg="#212121", fg="#ececec", insertbackground="#ffffff",
                relief="flat", borderwidth=0, padx=24, pady=20,
                font=("Segoe UI", 11), spacing1=5, spacing3=10,
            )
            self.transcript.pack(fill="both", expand=True, padx=0, pady=0)
            self.transcript.tag_configure("user", foreground="#ffffff", background="#343541",
                                          lmargin1=18, lmargin2=18, rmargin=18,
                                          spacing1=12, spacing3=12)
            self.transcript.tag_configure("eva", foreground="#eeeeee", background="#2b2b2b",
                                          lmargin1=18, lmargin2=18, rmargin=18,
                                          spacing1=12, spacing3=12)
            self.transcript.tag_configure("system", foreground="#f0c674",
                                          lmargin1=12, lmargin2=12, rmargin=12)

            composer_shell = tk.Frame(self.root, bg="#212121")
            composer_shell.pack(fill="x", padx=24, pady=(8, 18))
            composer = tk.Frame(
                composer_shell, bg="#303030", highlightthickness=1,
                highlightbackground="#505050", highlightcolor="#777777"
            )
            composer.pack(fill="x")
            self.input = tk.Text(
                composer, height=3, wrap="word", undo=True,
                bg="#303030", fg="#f2f2f2", insertbackground="#ffffff",
                relief="flat", borderwidth=0, padx=14, pady=12,
                font=("Segoe UI", 11),
            )
            self.input.pack(side="left", fill="both", expand=True)
            self.input.bind("<Return>", self._on_enter)
            self.input.bind("<Shift-Return>", self._on_shift_enter)
            controls = tk.Frame(composer, bg="#303030")
            controls.pack(side="right", padx=8, pady=8, anchor="s")
            self.mic_button = tk.Button(
                controls, text="🎙", command=self._toggle_microphone,
                bg="#444444", fg="#ffffff", activebackground="#555555",
                activeforeground="#ffffff", relief="flat", width=4,
                font=("Segoe UI Emoji", 13), cursor="hand2",
            )
            self.mic_button.pack(side="left", padx=(0, 7))
            self.send_button = tk.Button(
                controls, text="Pošalji", command=self._send,
                bg="#f2f2f2", fg="#171717", activebackground="#dddddd",
                relief="flat", padx=14, pady=8, cursor="hand2",
                font=("Segoe UI", 10, "bold"),
            )
            self.send_button.pack(side="left")
            tk.Label(
                composer_shell,
                text="Enter — pošalji  ·  Shift+Enter — novi red  ·  Govor se obrađuje lokalno",
                bg="#212121", fg="#888888", font=("Segoe UI", 8)
            ).pack(anchor="center", pady=(7, 0))
            self.input.focus_set()

        def _append(self, speaker, content, tag):
            self.transcript.configure(state="normal")
            label = "Ti" if speaker == "user" else ("EVA" if speaker == "eva" else "Obavijest")
            self.transcript.insert("end", label + "\n", "system" if tag == "system" else tag)
            self.transcript.insert("end", content.strip() + "\n\n", tag)
            self.transcript.configure(state="disabled")
            self.transcript.see("end")

        def _check_model(self):
            def worker():
                available = model_is_available(base_url, args.model)
                self.root.after(0, lambda: self._model_status(available))
            threading.Thread(target=worker, daemon=True).start()

        def _model_status(self, available):
            if available:
                self.status.configure(text="Model spreman · " + args.model, fg="#8fce9b")
                if not self.transcript.get("1.0", "end-1c").strip():
                    self._append("system", "Pozdrav! Ja sam EVA. Razgovor koristi lokalni model i memoriju Projekta 4.", "system")
            else:
                self.status.configure(text="Ollama/model nije dostupan", fg="#e6a09a")
                self._append(
                    "system",
                    "Ne mogu pronaći lokalni model. Provjeri je li Ollama pokrenuta i je li model "
                    + args.model + " već instaliran. Aplikacija neće preuzimati modele.",
                    "system",
                )

        def _on_enter(self, event):
            self._send()
            return "break"

        def _on_shift_enter(self, event):
            self.input.insert("insert", "\n")
            return "break"

        def _send(self):
            if self.busy:
                return
            text = self.input.get("1.0", "end-1c").strip()
            if not text:
                return
            if self.recording:
                self._append("system", "Zaustavi snimanje mikrofona prije slanja.", "system")
                return
            self.input.delete("1.0", "end")
            self._append("user", text, "user")
            try:
                self.store.add_message(self.session_id, "user", text)
                messages = build_chat_messages(self.store, self.session_id)
            except Exception as exc:
                self._append("system", "Pogreška pri spremanju poruke: " + str(exc), "system")
                return
            self.busy = True
            self.send_button.configure(state="disabled", text="…")
            self.status.configure(text="EVA razmišlja…", fg="#d8c58a")

            def worker():
                try:
                    answer = self.client.chat(messages)
                    self.store.add_message(self.session_id, "assistant", answer)
                    self.root.after(0, lambda: self._reply(answer, None))
                except Exception as exc:
                    self.root.after(0, lambda error=str(exc): self._reply("", error))
            threading.Thread(target=worker, daemon=True).start()

        def _reply(self, answer, error):
            self.busy = False
            self.send_button.configure(state="normal", text="Pošalji")
            if error:
                self.status.configure(text="Pogreška modela", fg="#e6a09a")
                self._append(
                    "system",
                    "Lokalni model nije vratio odgovor: " + error
                    + "\nPoruka je sačuvana u ovoj sesiji; možeš pokušati ponovno.",
                    "system",
                )
            else:
                self.status.configure(text="Povezano · " + args.model, fg="#8fce9b")
                self._append("eva", answer, "eva")
            self.input.focus_set()

        def _toggle_microphone(self):
            if self.busy:
                return
            if not self.recording:
                try:
                    self.voice.start()
                except Exception as exc:
                    messagebox.showerror("Mikrofon nije dostupan", str(exc), parent=self.root)
                    return
                self.recording = True
                self.mic_button.configure(text="■", bg="#9b3d3d")
                self.status.configure(text="Snimanje… pritisni ■ za završetak", fg="#e6c58a")
                return

            self.recording = False
            self.mic_button.configure(text="…", state="disabled")
            self.status.configure(text="Pretvaram govor u tekst lokalno…", fg="#d8c58a")

            def worker():
                try:
                    transcript = self.voice.stop_and_transcribe()
                    self.root.after(0, lambda: self._voice_result(transcript, None))
                except Exception as exc:
                    self.root.after(0, lambda error=str(exc): self._voice_result("", error))
            threading.Thread(target=worker, daemon=True).start()

        def _voice_result(self, transcript, error):
            self.mic_button.configure(text="🎙", state="normal", bg="#444444")
            if error:
                self.status.configure(text="Glasovni unos nije uspio", fg="#e6a09a")
                messagebox.showerror("Glasovni unos", error, parent=self.root)
            else:
                existing = self.input.get("1.0", "end-1c").strip()
                if existing:
                    self.input.insert("end", " ")
                self.input.insert("end", transcript)
                self.status.configure(text="Govor pretvoren u tekst · provjeri pa pošalji", fg="#8fce9b")
                self.input.focus_set()

    root = tk.Tk()
    EVAChatWindow(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
