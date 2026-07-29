import os
import subprocess
import sys
import threading
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

from settings import Settings
from tts import get_available_voices, synthesize_speech


class FishAudioVoiceMakerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.settings = Settings()
        self.voices: list[dict] = []
        self.is_generating = False
        self.last_output_path: str | None = None
        self._saved_reference_id = ""

        self.title("Fish Audio Voice Maker")
        self.geometry("960x680")
        self.minsize(800, 580)

        ctk.set_appearance_mode(self.settings.get("theme"))
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._load_settings_to_ui()

    # ------------------------------------------------------------------ layout

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_content()
        self._build_statusbar()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 0))

        ctk.CTkLabel(
            header, text="Fish Audio Voice Maker",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left")

        self.theme_btn = ctk.CTkButton(
            header, text=self._theme_label(), width=90, command=self._toggle_theme
        )
        self.theme_btn.pack(side="right")

    def _build_content(self):
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=0)
        content.grid_rowconfigure(0, weight=1)

        self._build_text_panel(content)
        self._build_settings_panel(content)

    def _build_text_panel(self, parent):
        frame = ctk.CTkFrame(parent)
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame, text="テキスト", font=ctk.CTkFont(size=14, weight="bold")
        ).grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))

        self.text_input = ctk.CTkTextbox(frame, font=ctk.CTkFont(size=14))
        self.text_input.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 5))
        self.text_input.bind("<KeyRelease>", self._update_char_count)

        self.char_count_label = ctk.CTkLabel(frame, text="0 文字", text_color="gray")
        self.char_count_label.grid(row=2, column=0, sticky="e", padx=15, pady=(0, 10))

    def _build_settings_panel(self, parent):
        panel = ctk.CTkScrollableFrame(parent, width=290)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)

        self._build_api_section(panel)
        self._build_voice_section(panel)
        self._build_output_section(panel)
        self._build_action_buttons(panel)

    def _build_api_section(self, parent):
        self._section_label(parent, "Fish Audio 設定")

        ctk.CTkLabel(parent, text="APIキー").pack(anchor="w", padx=10, pady=(5, 2))
        self.key_entry = ctk.CTkEntry(parent, placeholder_text="Fish Audio APIキー", show="*")
        self.key_entry.pack(fill="x", padx=10, pady=(0, 8))

        self.self_only_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            parent, text="自分の音声のみ表示", variable=self.self_only_var,
        ).pack(anchor="w", padx=10, pady=(0, 8))

        self.load_voices_btn = ctk.CTkButton(
            parent, text="音声リストを取得", command=self._load_voices
        )
        self.load_voices_btn.pack(fill="x", padx=10, pady=(0, 5))

    def _build_voice_section(self, parent):
        self._section_label(parent, "音声設定")

        ctk.CTkLabel(parent, text="言語でフィルター").pack(anchor="w", padx=10, pady=(5, 2))
        self.lang_filter = ctk.CTkEntry(parent, placeholder_text="例: ja")
        self.lang_filter.pack(fill="x", padx=10, pady=(0, 5))
        self.lang_filter.bind("<Return>", lambda _: self._load_voices())

        ctk.CTkLabel(parent, text="音声").pack(anchor="w", padx=10, pady=(5, 2))
        self.voice_combo = ctk.CTkComboBox(
            parent, values=["（音声リストを取得してください）"], width=270
        )
        self.voice_combo.pack(fill="x", padx=10, pady=(0, 10))

        self.speed_slider, self.speed_label = self._slider_row(
            parent, "話速", 0.5, 2.0, self._format_speed, number_of_steps=30
        )
        self.volume_slider, self.volume_label = self._slider_row(
            parent, "音量", -20.0, 20.0, self._format_volume, number_of_steps=40
        )

    @staticmethod
    def _format_speed(v: float) -> str:
        return f"{v:.2f}x"

    @staticmethod
    def _format_volume(v: float) -> str:
        return f"{'+' if v >= 0 else ''}{v:.1f}dB"

    def _slider_row(self, parent, label: str, from_: float, to: float, formatter, number_of_steps: int):
        ctk.CTkLabel(parent, text=label).pack(anchor="w", padx=10, pady=(5, 2))
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(0, 5))

        value_label = ctk.CTkLabel(row, text=formatter(from_), width=60)

        def on_change(v, lbl=value_label):
            lbl.configure(text=formatter(float(v)))

        slider = ctk.CTkSlider(
            row, from_=from_, to=to, number_of_steps=number_of_steps, command=on_change
        )
        slider.pack(side="left", fill="x", expand=True)
        value_label.pack(side="right")

        return slider, value_label

    def _build_output_section(self, parent):
        self._section_label(parent, "出力設定")

        ctk.CTkLabel(parent, text="出力形式").pack(anchor="w", padx=10, pady=(5, 2))
        self.format_combo = ctk.CTkComboBox(parent, values=["mp3", "wav"], width=270)
        self.format_combo.pack(fill="x", padx=10, pady=(0, 8))

        ctk.CTkLabel(parent, text="ファイル名").pack(anchor="w", padx=10, pady=(0, 2))
        self.filename_entry = ctk.CTkEntry(parent, placeholder_text="output（省略時は日時）")
        self.filename_entry.pack(fill="x", padx=10, pady=(0, 8))

        ctk.CTkLabel(parent, text="出力フォルダ").pack(anchor="w", padx=10, pady=(0, 2))
        dir_row = ctk.CTkFrame(parent, fg_color="transparent")
        dir_row.pack(fill="x", padx=10, pady=(0, 5))
        self.dir_entry = ctk.CTkEntry(dir_row)
        self.dir_entry.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(dir_row, text="…", width=32, command=self._choose_dir).pack(
            side="right", padx=(5, 0)
        )

    def _build_action_buttons(self, parent):
        self._section_label(parent, "")

        self.generate_btn = ctk.CTkButton(
            parent, text="音声を生成", height=50,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self._generate,
        )
        self.generate_btn.pack(fill="x", padx=10, pady=(0, 6))

        self.play_btn = ctk.CTkButton(
            parent, text="▶  再生", height=36,
            fg_color="transparent", border_width=1,
            command=self._play_last,
        )
        self.play_btn.pack(fill="x", padx=10, pady=(0, 6))

        ctk.CTkButton(
            parent, text="設定を保存", height=36,
            fg_color="transparent", border_width=1,
            command=self._save_settings,
        ).pack(fill="x", padx=10, pady=(0, 10))

    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, height=36, fg_color="transparent")
        bar.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 10))

        self.status_label = ctk.CTkLabel(bar, text="準備完了", text_color="gray", anchor="w")
        self.status_label.pack(side="left", fill="x", expand=True)

        self.progress_bar = ctk.CTkProgressBar(bar, mode="indeterminate", width=200)

    def _section_label(self, parent, text: str):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=(15, 5))
        if text:
            ctk.CTkLabel(
                row, text=text,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=("gray40", "gray60"),
            ).pack(side="left")
        sep = ctk.CTkFrame(row, height=1, fg_color=("gray70", "gray30"))
        sep.pack(side="left", fill="x", expand=True, padx=(8 if text else 0, 0), pady=6)

    # ---------------------------------------------------------------- settings

    def _load_settings_to_ui(self):
        key = self.settings.get("api_key") or os.environ.get("FISH_API_KEY", "")
        self.key_entry.insert(0, key)
        self.self_only_var.set(bool(self.settings.get("self_only")))
        self.lang_filter.insert(0, self.settings.get("language"))
        self.dir_entry.insert(0, self.settings.get("output_dir"))
        self.format_combo.set(self.settings.get("output_format"))

        speed = self._parse_speed(self.settings.get("speed"))
        self.speed_slider.set(speed)
        self.speed_label.configure(text=self._format_speed(speed))

        volume = self._parse_volume(self.settings.get("volume"))
        self.volume_slider.set(volume)
        self.volume_label.configure(text=self._format_volume(volume))

        self._saved_reference_id = self.settings.get("reference_id")

    @staticmethod
    def _parse_speed(s: str) -> float:
        try:
            return float(s.rstrip("x"))
        except ValueError:
            return 1.0

    @staticmethod
    def _parse_volume(s: str) -> float:
        try:
            return float(s.replace("dB", "").replace("+", ""))
        except ValueError:
            return 0.0

    def _save_settings(self):
        voice = self._selected_voice()
        self.settings.set("api_key", self.key_entry.get().strip())
        self.settings.set("reference_id", voice["id"] if voice else "")
        self.settings.set("voice_title", voice["title"] if voice else "")
        self.settings.set("language", self.lang_filter.get().strip())
        self.settings.set("self_only", self.self_only_var.get())
        self.settings.set("output_dir", self.dir_entry.get().strip())
        self.settings.set("output_format", self.format_combo.get())
        self.settings.set("speed", self.speed_label.cget("text"))
        self.settings.set("volume", self.volume_label.cget("text"))
        self.settings.save()
        self._set_status("設定を保存しました", "green")

    # --------------------------------------------------------------- UI events

    def _update_char_count(self, _event=None):
        n = len(self.text_input.get("1.0", "end-1c"))
        self.char_count_label.configure(text=f"{n} 文字")

    def _theme_label(self) -> str:
        return "☀ ライト" if self.settings.get("theme") == "dark" else "☾ ダーク"

    def _toggle_theme(self):
        current = self.settings.get("theme")
        new = "light" if current == "dark" else "dark"
        ctk.set_appearance_mode(new)
        self.settings.set("theme", new)
        self.settings.save()
        self.theme_btn.configure(text=self._theme_label())

    def _choose_dir(self):
        folder = filedialog.askdirectory(initialdir=self.dir_entry.get() or os.path.expanduser("~"))
        if folder:
            self.dir_entry.delete(0, "end")
            self.dir_entry.insert(0, folder)

    def _set_status(self, msg: str, color: str = "gray"):
        self.status_label.configure(text=msg, text_color=color)

    # ---------------------------------------------------------- voice loading

    def _load_voices(self):
        key = self.key_entry.get().strip()
        if not key:
            messagebox.showwarning("入力エラー", "APIキーを入力してください。")
            return

        language = self.lang_filter.get().strip() or None
        self_only = self.self_only_var.get()

        self.load_voices_btn.configure(state="disabled", text="取得中…")
        self._set_status("音声リストを取得中…")

        def worker():
            try:
                voices, total = get_available_voices(key, language=language, self_only=self_only)
                self.after(0, self._on_voices_loaded, voices, total)
            except Exception as exc:
                self.after(0, self._on_voices_error, str(exc))

        threading.Thread(target=worker, daemon=True).start()

    def _on_voices_loaded(self, voices: list[dict], total: int):
        self.voices = voices
        self.load_voices_btn.configure(state="normal", text="音声リストを取得")

        labels = [self._voice_label(v) for v in voices]
        if not labels:
            labels = ["（音声が見つかりません）"]
        self.voice_combo.configure(values=labels)

        for v, label in zip(voices, labels):
            if v["id"] == self._saved_reference_id:
                self.voice_combo.set(label)
                break
        else:
            self.voice_combo.set(labels[0])

        suffix = f"（全 {total} 件中 {len(voices)} 件を表示）" if total > len(voices) else ""
        self._set_status(f"{len(voices)} 件の音声を取得しました{suffix}", "green")

    def _on_voices_error(self, error: str):
        self.load_voices_btn.configure(state="normal", text="音声リストを取得")
        self._set_status(f"エラー: {error}", "red")
        messagebox.showerror("取得エラー", f"音声リストの取得に失敗しました:\n{error}")

    @staticmethod
    def _voice_label(voice: dict) -> str:
        langs = ",".join(voice["languages"]) if voice["languages"] else "-"
        return f"{voice['title']} [{langs}] ({voice['id'][:8]})"

    def _selected_voice(self) -> dict | None:
        selected = self.voice_combo.get()
        for i, label in enumerate(self.voice_combo.cget("values")):
            if label == selected and i < len(self.voices):
                return self.voices[i]
        return None

    # ------------------------------------------------------------- generation

    def _generate(self):
        if self.is_generating:
            return

        text = self.text_input.get("1.0", "end-1c").strip()
        key = self.key_entry.get().strip()
        voice = self._selected_voice()
        output_dir = self.dir_entry.get().strip()
        output_format = self.format_combo.get() or "mp3"
        filename = self.filename_entry.get().strip() or datetime.now().strftime("voice_%Y%m%d_%H%M%S")

        if not text:
            messagebox.showwarning("入力エラー", "テキストを入力してください。")
            return
        if not key:
            messagebox.showwarning("入力エラー", "APIキーを入力してください。")
            return
        if not voice:
            messagebox.showwarning("入力エラー", "音声を選択してください。")
            return
        if not output_dir:
            messagebox.showwarning("入力エラー", "出力フォルダを選択してください。")
            return
        if not os.path.isdir(output_dir):
            messagebox.showwarning("入力エラー", f"出力フォルダが存在しません:\n{output_dir}")
            return

        output_path = os.path.join(output_dir, f"{filename}.{output_format}")
        speed = float(self.speed_slider.get())
        volume = float(self.volume_slider.get())

        self.is_generating = True
        self.generate_btn.configure(state="disabled", text="生成中…")
        self.progress_bar.pack(side="right")
        self.progress_bar.start()
        self._set_status("音声を生成中…")

        def worker():
            ok, msg = synthesize_speech(
                text=text, api_key=key, reference_id=voice["id"],
                output_path=output_path, speed=speed, volume=volume,
                audio_format=output_format,
            )
            self.after(0, self._on_generation_done, ok, msg, output_path)

        threading.Thread(target=worker, daemon=True).start()

    def _on_generation_done(self, ok: bool, msg: str, output_path: str):
        self.is_generating = False
        self.generate_btn.configure(state="normal", text="音声を生成")
        self.progress_bar.stop()
        self.progress_bar.pack_forget()

        if ok:
            self.last_output_path = output_path
            self._set_status(f"✓ 保存完了: {output_path}", "green")
        else:
            self._set_status(f"✗ {msg}", "red")
            messagebox.showerror("生成エラー", msg)

    def _play_last(self):
        if not self.last_output_path or not os.path.exists(self.last_output_path):
            messagebox.showinfo("情報", "先に音声を生成してください。")
            return

        if sys.platform == "darwin":
            subprocess.Popen(["afplay", self.last_output_path])
        elif sys.platform == "win32":
            os.startfile(self.last_output_path)
        else:
            subprocess.Popen(["xdg-open", self.last_output_path])
