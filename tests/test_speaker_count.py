import sys
from unittest.mock import Mock

import pytest

from services.speaker_service import SpeakerDiarizationService


@pytest.mark.parametrize("count", [None, 2, 3, 4])
def test_count_preserved_on_cpu_retry(monkeypatch, count):
    monkeypatch.setitem(sys.modules, "faster_whisper.audio", Mock())
    monkeypatch.setitem(sys.modules, "torch", Mock())
    service = SpeakerDiarizationService.__new__(SpeakerDiarizationService)
    service.automatic = True
    service.device = "mps"
    service.pipeline = Mock()
    output = Mock()
    output.speaker_diarization.itertracks.return_value = []
    service.pipeline.side_effect = [RuntimeError("GPU failed"), output]

    service.assign_speakers("lesson.wav", [{"start": 0, "end": 1}], num_speakers=count)

    assert service.device == "cpu"
    assert [call.kwargs["num_speakers"] for call in service.pipeline.call_args_list] == [count, count]
