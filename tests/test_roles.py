from unittest.mock import Mock

import pytest

import config
from services.report_format import format_default_report
from services.roles import generate_with_roles, parse_turns, relabel, suggest_roles

TEXT = "[00:00:01 - 00:00:04] Speaker 1\nDivide by four.\n\nSpeaker 2\nI got six."


def test_correct_swapped_roles_and_preserve_edits():
    text = relabel(TEXT, {"Speaker 1": "Tutee", "Speaker 2": "Tutor"})
    corrected = relabel(text.replace("six", "seven"), {"Tutor": "Tutee", "Tutee": "Tutor"})
    assert parse_turns(corrected) == [
        ("[00:00:01 - 00:00:04] ", "Tutor", "Divide by four."),
        ("", "Tutee", "I got seven."),
    ]


@pytest.mark.parametrize("text", ["Tutee\nYes\nTutor\nGreat", "Speaker 1\nYes", "Tutor"])
def test_broken_headers(text):
    with pytest.raises(ValueError):
        parse_turns(text)


def test_suggestion_is_optional():
    model = Mock()
    model.generate.side_effect = [
        "Unknown",
        "Tutor: Speaker 2",
        "Speaker 1",
        "Speaker 2",
        "Speaker 2",
    ]
    speakers = ["Speaker 1", "Speaker 2"]
    assert not suggest_roles(model, [], speakers)
    assert suggest_roles(model, [], speakers) == {"Speaker 1": "Tutee", "Speaker 2": "Tutor"}
    assert not suggest_roles(model, [], speakers)


@pytest.mark.parametrize("ids, expected", [("1, 2, 99", "I got six."), ("1, 99", "")])
def test_excludes_tutor_and_invented_evidence(ids, expected):
    model = Mock()
    model.generate.side_effect = [
        ids,
        format_default_report("What went well\nSam divided by four."),
    ]
    report, sources = generate_with_roles(
        model,
        config.DEFAULT_REPORT_INSTRUCTION + "\n\nLesson participants:\nTutee: Sam",
        relabel(TEXT, {"Speaker 1": "Tutor", "Speaker 2": "Tutee"}),
        "Sam",
        None,
        Mock(),
    )
    assert sources == expected
    assert (expected or config.REPORT_MISSING_INFORMATION) in report
    assert "Sam divided" not in report
    assert "Divide by four" not in model.generate.call_args_list[0].args[1]


def test_custom_instructions_and_no_tutee():
    model = Mock()
    model.generate.return_value = "Custom output"
    assert generate_with_roles(model, "Custom", "Unknown\nExample", "Sam", None, Mock()) == (
        "Custom output",
        "",
    )
    model.generate.assert_called_once()
