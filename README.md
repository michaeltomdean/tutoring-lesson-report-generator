
# MTDLessonReportGenerator

A local AI-powered desktop application for transcribing
lesson recordings and generating professional tutoring reports.

## Features

- Audio and video transcription
- Automatic language detection
- Optional speaker diarization
- Local GGUF language model
- Editable transcripts
- Custom report instructions
- Branded PDF reports
- Centralised Python configuration

## Configuration

All application settings are defined in config.py.

Edit this file to change branding, application names,
business information, colours, model parameters and PDF settings.

## Installation

Python 3.10 or newer is required.

Create a virtual environment:

    python -m venv .venv

Activate the environment on Windows:

    .venv\Scripts\activate

Install the application:

    pip install -e .

For optional speaker diarization:

    pip install -e ".[diarization]"

For development dependencies:

    pip install -e ".[dev]"

## Models

Place a compatible GGUF model in:

    models/model.gguf

Alternatively, change LLM_MODEL_PATH in config.py.

Whisper downloads its selected model on first use.

## Branding

Place your business logo in:

    assets/logo.png

Place your application icon in:

    assets/icon.png

## Running

    python main.py

Alternatively:

    mtd-lesson-report-generator

## Speaker diarization

Set the HUGGINGFACE_TOKEN environment variable and ensure
that your account has access to the configured pyannote model.

Speaker labels are estimates, not verified identities.

