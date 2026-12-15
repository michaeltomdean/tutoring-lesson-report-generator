# Lesson Report Generator

**Turn a lesson recording into an editable transcript and a branded tutoring report.**

Built for MakeTheDifference Tutoring, the Lesson Report Generator gives tutors a single desktop workspace for reviewing what happened in a lesson and preparing a written record. Transcribe an audio or video file, correct the transcript, and use it to draft a report covering learning objectives, student understanding, homework, and next steps.

![Lesson Report Generator showing the recording controls, report instructions, and transcript and report tabs](assets/picture-of-application.png)

[Workflow](#workflow) · [System requirements](#system-requirements) · [Setup](#set-up-from-source) · [Models](#model-setup) · [Desktop builds](#desktop-builds) · [Configuration](#configuration-and-branding)

## Workflow

1. **Choose a lesson recording.** Click **Browse** to select an audio or video file. Leave the language on **Auto detect** or choose it explicitly. Enable **Identify speakers** to label who speaks when.
2. **Transcribe and review.** Click **Transcribe recording**. Review the **Transcript** tab and correct names, subject-specific terms, and anything the transcription missed.
3. **Set the report brief.** Edit **Report instructions** to match the lesson or the audience. The default brief asks for professional British English, evidence drawn from the transcript, and a clear indication when information is unavailable.
4. **Generate and edit.** Click **Generate report** to draft from the current transcript and instructions. Review and edit the result in the **Lesson Report** tab.
5. **Export a PDF.** Once both tabs contain text, click **Export PDF**. The default export includes the lesson report and transcript alongside the configured business branding.

### Review tutor and tutee roles

Tick **Identify speakers** or select a value in **Number of speakers** to enable identification before transcription. **Number of speakers** defaults to **2 — One-to-one lesson**. Choose **3** or **4** for additional participants, or **Automatic** if unsure. A fixed count of two can cause a third voice to be attributed to the tutor or tutee.

For two detected voices the local model samples exchanges twice with the labels reversed. If its choices are consistent, **Assign roles** preselects a suggestion. Check the excerpts and choose **Tutor**, **Tutee**, **Other** or **Unknown**. For additional voices or unclear suggestions, assign roles manually. Selecting **Generate report** also opens the review if needed.

After applying, use **Swap roles** to reverse Tutor and Tutee throughout the transcript. To correct one turn, edit its role heading directly. Keep the timestamp if shown, the speech on the next line and a blank line between turns. Split mixed turns manually. Regenerate the report after corrections.

**Tutee evidence** shows up to three selected short tutee turns from the current transcript. The default **What went well** section quotes the first selected turn or uses the missing-information fallback. Custom report instructions receive the evidence without forcing a quotation. Review the context for hints, mistakes and repeated answers before sharing. The app checks where the excerpt came from, but cannot verify independent understanding.

Leave **Identify speakers** off to use the original transcription and reporting workflow.

Transcription runs locally with Faster Whisper, and report generation runs locally with a GGUF model through llama.cpp. Internet access is needed to install dependencies and download any models you have yet to obtain.

## System requirements

These recommendations assume the 2.6 GB Qwen3.5-4B report model. Other GGUF models can change memory and storage needs.

| Component | What you need |
| --- | --- |
| Operating system | Desktop builds are available for macOS and Windows. To run on Linux, use the source setup below. |
| Processor and graphics | The app can run on the CPU. A compatible GPU is optional and can speed up longer lessons. See [Hardware acceleration](#hardware-acceleration). |
| Memory | **16 GB of RAM or unified memory recommended** for long lessons. This is a planning estimate, not a tested minimum. |
| Storage | Allow **10 GB free** for the download and installation, plus space for recordings and exports. The local macOS build occupies about 4 GB once installed. |
| Python | Desktop builds include Python. Running from source requires Python 3.10 or newer and the dependencies below. |

### Memory for long lessons

The app starts with a 32,768-token context and switches to 65,536 tokens when needed. Both limits include the transcript, instructions, chat formatting and up to 4,096 tokens for the report. A 55,000-token transcript leaves 6,440 tokens for instructions and formatting after reserving the report allowance.

On a 16 GB Apple Silicon Mac, the model weights and buffers together accounted for approximately **4.9 GB at 32k** and **7 GB at 64k** during initialisation. These figures exclude the rest of the app, macOS and other applications. Peak usage during a full-length report may be higher. If the lesson exceeds the 64k limit, shorten the transcript or generate separate reports for each part.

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

Desktop releases include the three models and run offline from the first launch. On macOS, copy the app from the DMG to Applications. On Windows, extract the whole ZIP before opening the app. **Identify speakers** is available when transcribing. Review its speaker labels alongside the transcript.

### Prepare a release

Install the build and speaker identification dependencies in the activated environment:

```bash
python -m pip install -e ".[dev,diarization]"
```

Stage these files in the project's `models/` directory before building:

| Component | Release files |
| --- | --- |
| Transcription | Download [Systran's Faster Whisper base model](https://huggingface.co/Systran/faster-whisper-base) into `models/faster-whisper-base/`. To use another Faster Whisper model, update `WHISPER_MODEL_NAME` in [config.py](config.py) and stage its files in the corresponding directory. |
| Speaker identification | Download the complete [pyannote Community-1 snapshot](https://huggingface.co/pyannote/speaker-diarization-community-1) into `models/speaker-diarization-community-1/`. The release maintainer accepts the model's access conditions and authenticates to download it. Keep the upstream model card and CC BY 4.0 attribution with the snapshot. |
| Report generation | Place an instruction-following GGUF licensed for redistribution at `models/model.gguf`. If you use a different name, update `LLM_MODEL_PATH` in [config.py](config.py) and keep it under `models/`. Include its license and attribution with the model. |

From the project folder, stage the two Hugging Face snapshots with the CLI:

```bash
hf download Systran/faster-whisper-base --local-dir models/faster-whisper-base
hf auth login
hf download pyannote/speaker-diarization-community-1 --local-dir models/speaker-diarization-community-1
```

Then build on the target operating system:

```bash
python build.py
```

The builder checks the staged models before compiling and copies them into the release under `dist/`. The same model files also work when you run from source. From source, Faster Whisper can still download its configured model when the local copy is absent.

The macOS app contains its own configuration, assets, and models. On Windows, run `build.bat` on the target Windows architecture and open `LessonReportGenerator.exe` inside the extracted `LessonReportGenerator` folder. Keep the EXE, `_internal/`, `config.py`, `assets/`, and `models/` together. Packaged copies start the recording and PDF dialogs in your Documents folder when it is available.

### Hardware acceleration

On Apple Silicon, transcription and speaker identification can use MPS, and report generation can offload model layers to Metal. The status line shows the backend while a task runs. Automatic selection falls back to CPU when the installed backend is unavailable.

On NVIDIA systems, CUDA acceleration requires the target machine’s NVIDIA driver plus CUDA-enabled builds of CTranslate2, PyTorch, and llama-cpp-python for the features you want to accelerate. Install those builds in the build environment before packaging. The standard Windows dependency installation may supply CPU builds. Verify on the target machine before distributing a CUDA-enabled release.

To force CPU in `config.py`, set `WHISPER_DEVICE = "cpu"`, `DIARIZATION_DEVICE = "cpu"`, and `LLM_GPU_LAYERS = 0`. The default `LLM_GPU_LAYERS = -1` offloads all layers where the backend permits it.

| Build option | Use |
| --- | --- |
| `--arch arm64` | Target Apple silicon on macOS. The default is the build environment's native architecture. |
| `--no-dmg` | Skip creating the macOS disk image. |
| `--no-zip` | Skip creating the ZIP archive. |

## Configuration and branding

[config.py](config.py) holds the application name, business details, interface colours, model settings, default report instructions, and PDF options. For macOS, edit this file before building. For Windows, the release also includes an editable copy alongside the EXE.

| File | Where it appears |
| --- | --- |
| [Application logo](assets/application-logo.png) | Desktop app icon and native icon embedded in macOS and Windows builds. Rebuild after replacing it to update the embedded icon. |
| [Business logo](assets/logo.png) | Application header and branded PDF exports. |
