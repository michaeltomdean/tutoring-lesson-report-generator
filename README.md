# Lesson Report Generator

**Turn a lesson recording into an editable transcript and a branded tutoring report.**

Built for MakeTheDifference Tutoring, the Lesson Report Generator gives tutors a single desktop workspace for reviewing what happened in a lesson and preparing a written record. Transcribe an audio or video file, correct the transcript, and use it to draft a report covering learning objectives, student understanding, homework, and next steps.

![Lesson Report Generator showing the recording controls, report instructions, and transcript and report tabs](assets/picture-of-application.png)

[Workflow](#workflow) · [Setup](#set-up-from-source) · [Models](#model-setup) · [Desktop builds](#desktop-builds) · [Configuration](#configuration-and-branding)

## Workflow

1. **Choose a lesson recording.** Click **Browse** to select an audio or video file. Leave the language on **Auto detect** or choose it explicitly. Enable **Identify speakers** if you have configured optional speaker diarization.
2. **Transcribe and review.** Click **Transcribe recording**. Review the **Transcript** tab and correct names, subject-specific terms, and anything the transcription missed.
3. **Set the report brief.** Edit **Report instructions** to match the lesson or the audience. The default brief asks for professional British English, evidence drawn from the transcript, and a clear indication when information is unavailable.
4. **Generate and edit.** Click **Generate report** to draft from the current transcript and instructions. Review and edit the result in the **Lesson Report** tab.
5. **Export a PDF.** Once both tabs contain text, click **Export PDF**. The default export includes the lesson report and transcript alongside the configured business branding.

Transcription runs locally with Faster Whisper, and report generation runs locally with a GGUF model through llama.cpp. Internet access is needed to install dependencies and download any models you have yet to obtain.

## Set up from source

Run these commands from the project directory with **Python 3.10 or newer**.

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

After setting up the models below, launch the app from the activated environment. Either command opens the same desktop window.

```bash
python main.py
# Or use the installed entry point
mtd-lesson-report-generator
```

## Model setup

| Component | What you need |
| --- | --- |
| **Transcription** | Faster Whisper downloads the configured model on first use. The default is `base`. Change `WHISPER_MODEL_NAME` in [config.py](config.py) to select a different model. |
| **Report generation** | Place a compatible instruction-following GGUF model at `models/model.gguf`. Set `LLM_MODEL_PATH` in [config.py](config.py) if your file has a different name or location. |
| **Speaker diarization** | Optional. Install the extra dependencies and configure Hugging Face access as described below. |

### Optional speaker diarization

```bash
python -m pip install -e ".[diarization]"
```

Ensure your Hugging Face account has access to the configured pyannote model. Set the `HUGGINGFACE_TOKEN` environment variable before launching the app, then select **Identify speakers** when transcribing. Speaker labels are estimates and should be reviewed alongside the transcript.

## Desktop builds

Build on the platform you intend to distribute to. Use macOS for the `.app` and DMG, and Windows for the `.exe` distribution.

```bash
python -m pip install -e ".[dev]"
python build.py
```

The builder writes the distribution and archives to `dist/`. It converts the shared application logo into a native icon for the macOS bundle or Windows executable. On macOS, open `LessonReportGenerator.app` inside the `LessonReportGenerator-macOS` folder. On Windows, open `LessonReportGenerator.exe` inside the `LessonReportGenerator` folder. Keep the executable or bundle alongside the supplied `config.py` and `assets/` directory.

| Build option | Use |
| --- | --- |
| `--include-models` | Copy the contents of the project's `models/` directory into the distribution. Otherwise, supply the GGUF model separately in the distributed `models/` folder. |
| `--diarization` | Include speaker diarization support. Install build dependencies with `python -m pip install -e ".[dev,diarization]"` first. |
| `--arch arm64` | Target Apple silicon on macOS. The default is the build environment's native architecture. |
| `--no-dmg` | Skip creating the macOS disk image. |
| `--no-zip` | Skip creating the ZIP archive. |

## Configuration and branding

[config.py](config.py) holds the application name, business details, interface colours, model settings, default report instructions, and PDF options. For a packaged release, edit the copy supplied alongside the application.

| File | Where it appears |
| --- | --- |
| [Application logo](assets/application-logo.png) | Desktop app icon and native icon embedded in macOS and Windows builds. Rebuild after replacing it to update the embedded icon. |
| [Business logo](assets/logo.png) | Application header and branded PDF exports. |
