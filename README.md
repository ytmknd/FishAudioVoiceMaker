# Fish Audio Voice Maker

A lightweight desktop GUI for generating text-to-speech (TTS) audio using the [Fish Audio](https://fish.audio) API. Browse available voices, filter by language, tune speed and volume, and export the result as MP3 or WAV — all from a simple cross-platform interface built with [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter).

## Features

- **Voice browser** — fetch and search the Fish Audio voice library, with language filtering and a "my voices only" toggle
- **Speech synthesis** — generate audio from any text using a selected voice
- **Prosody controls** — adjust playback speed (0.5x–2.0x) and volume (-20dB to +20dB)
- **Flexible output** — export as MP3 or WAV, with a custom filename and output folder
- **Built-in playback** — play the last generated file directly from the app
- **Persistent settings** — API key, voice, language, and output preferences are saved locally between sessions
- **Light/dark theme** toggle

## Requirements

- Python 3.13+
- A [Fish Audio](https://fish.audio) API key

## Installation & Usage

### macOS / Linux

```bash
./run.sh
```

### Windows

```bat
run.bat
```

Either script will create a local virtual environment (`.venv`), install dependencies from `requirements.txt` on first run, and launch the app.

Alternatively, set up manually:

```bash
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

## Getting started

1. Launch the app and enter your Fish Audio API key.
2. Click **"Get voice list"** to load available voices (optionally filter by language code, e.g. `ja` for Japanese, or restrict to your own cloned voices).
3. Select a voice, enter your text, and adjust speed/volume as needed.
4. Choose an output format, filename, and destination folder.
5. Click **"Generate speech"** to synthesize and save the audio file.

Settings can be saved via **"Save settings"** so your API key and preferences persist across sessions (stored in `~/.fish_audio_voice_maker/config.json`).

## Project structure

```
.
├── main.py         # Entry point
├── app.py          # CustomTkinter GUI application
├── tts.py          # Fish Audio API integration (voice listing & synthesis)
├── settings.py     # Local settings persistence
├── requirements.txt
├── run.sh          # macOS/Linux launcher
└── run.bat         # Windows launcher
```

## Tech stack

- [fish-audio-sdk](https://pypi.org/project/fish-audio-sdk/) — official Fish Audio API client
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — modern Tkinter-based UI toolkit

## License

This project is licensed under the [MIT License](LICENSE).
