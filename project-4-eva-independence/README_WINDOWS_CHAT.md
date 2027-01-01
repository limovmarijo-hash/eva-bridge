# EVA Windows chat window

The desktop chat is a lightweight Tkinter interface inspired by a modern chat
application. It uses the existing Project 4 local Ollama adapter and the
separate Project 4 SQLite database. It does not use ChatGPT, paid APIs, the
legacy EVA database, or arbitrary shell/tool execution.

## Start

From PowerShell:

```powershell
cd C:\Users\marij\EVA-Automation\Project4-SlobodnaEva
.\Start-EVA-Chat.ps1
```

The launcher accepts optional `-Model`, `-BaseUrl`, and `-MemoryDb`
parameters. Defaults are the existing local `qwen2.5:0.5b` model,
`http://127.0.0.1:11434`, and
`$HOME\.eva\project4-memory.sqlite3`.

The application checks the local Ollama model catalogue without loading or
downloading a model. Each window starts a separate conversation session;
messages are persisted in the Project 4 database. The model call runs on a
background thread so the window remains responsive.

## Optional Croatian voice input

Voice transcription is offline and uses the free Whisper tiny model on CPU.
It is optional; the keyboard chat works without voice packages.

To install voice support explicitly, run:

```powershell
.\Install-EVA-Voice.ps1
```

The installer asks before installing Python packages and asks separately
before downloading the Whisper tiny model. The model is stored under
`%LOCALAPPDATA%\EVA\voice-models\faster-whisper-tiny`. The app uses
`language="hr"` and `local_files_only=True`, so transcription never sends
audio to a cloud speech service and the app itself never downloads a model.

If Python package wheels are unavailable for the installed Python version,
the installer will report the failure; it does not change the existing Ollama
installation or model files.

## Controls

- Enter: send message.
- Shift+Enter: new line.
- Microphone: start recording; press the stop square to transcribe.
- Transcribed text is inserted into the composer for review; it is not sent
  automatically.

The first version is a foreground desktop window. It does not run as a
Windows service and does not change existing EVA activation automation.
