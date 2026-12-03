
import config


class SpeakerDiarizationService:

    def __init__(
        self,
        token=None,
        model_name=config.DIARIZATION_MODEL_NAME,
    ):
        from pyannote.audio import Pipeline

        token = token or config.get_huggingface_token()

        if not token:
            raise RuntimeError(
                "A Hugging Face access token is required."
            )

        self.pipeline = Pipeline.from_pretrained(
            model_name,
            token=token,
        )

        if self.pipeline is None:
            raise RuntimeError(
                "Could not load the diarization pipeline."
            )

    def assign_speakers(self, audio_file, segments):

        result = self.pipeline(str(audio_file))

        annotation = getattr(
            result,
            "speaker_diarization",
            result,
        )

        speaker_turns = []

        for turn, _, speaker in annotation.itertracks(
            yield_label=True
        ):
            speaker_turns.append({
                "start": float(turn.start),
                "end": float(turn.end),
                "speaker": str(speaker),
            })

        updated_segments = []

        for segment in segments:

            best_label = config.DEFAULT_SPEAKER_LABEL
            best_overlap = 0.0

            for turn in speaker_turns:

                overlap = max(
                    0.0,
                    min(segment["end"], turn["end"])
                    - max(segment["start"], turn["start"]),
                )

                if overlap > best_overlap:
                    best_overlap = overlap
                    best_label = turn["speaker"]

            updated_segments.append({
                **segment,
                "speaker": config.SPEAKER_LABELS.get(
                    best_label,
                    best_label,
                ),
            })

        return updated_segments
