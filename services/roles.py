"""Local speaker suggestions and source-grounded lesson reporting."""

import re

import config

ROLES = ("Unknown", "Tutor", "Tutee", "Other")
HEADER = re.compile(r"(?P<time>\[\d+:\d\d:\d\d - \d+:\d\d:\d\d\] )?(?P<label>.+)")


def suggest_roles(model, segments, speakers):
    # Sample adjacent exchanges throughout the lesson, keeping inference bounded.
    starts = sorted({int(max(0, len(segments) - 8) * i / 3) for i in range(4)})
    task = (
        "Identify who teaches. Prioritise explanations, feedback and planning the next "
        "lesson. The learner may open with a question and ask for help. Never infer roles "
        "from order. Return only the tutor's exact label "
        f"({speakers[0]} or {speakers[1]}) or Unknown if unclear."
    )

    def predict(labels):
        sample = "\n…\n".join(
            "\n".join(
                f"{labels.get(s['speaker'], 'Unknown')}: {s['text'][:240]}"
                for s in segments[i : i + 8]
            )
            for i in starts
        )
        return (
            model.generate(task, sample, max_tokens=24, analysis=True)
            .strip()
            .removeprefix("Tutor:")
            .strip()
            .rstrip(".")
        )

    # A prediction that follows a label when the dialogue is swapped is unreliable.
    answer = predict(dict(zip(speakers, speakers)))
    swapped = dict(zip(speakers, reversed(speakers)))
    if answer not in speakers or predict(swapped) != swapped[answer]:
        return {}
    return {s: "Tutor" if s == answer else "Tutee" for s in speakers}


def parse_turns(text, labels=ROLES):
    turns = []
    for block in re.split(r"\n[ \t]*\n+", text.strip()):
        heading, _, speech = block.partition("\n")
        match = HEADER.fullmatch(heading.strip())
        if not match or match["label"] not in labels or not speech.strip():
            raise ValueError(
                "Check the transcript near “" + heading[:60] + "”. Keep a speaker heading "
                "above each turn and a blank line between turns."
            )
        if any(
            re.match(r"^\[\d+:\d\d:\d\d - ", line.strip()) or line.strip() in labels
            for line in speech.splitlines()
        ):
            raise ValueError("Separate each speaker turn with a blank line.")
        turns.append((match["time"] or "", match["label"], speech.strip()))
    return turns


def relabel(text, mapping):
    return "\n\n".join(
        f"{time}{mapping[label]}\n{speech}" for time, label, speech in parse_turns(text, mapping)
    )


def select_evidence(model, turns):
    # Resolve IDs against actual turns. Never accept generated quotations.
    candidates = {
        str(i): (time, " ".join(speech.split()))
        for i, (time, role, speech) in enumerate(turns, 1)
        if role == "Tutee" and len(speech) <= 320
    }
    if not candidates:
        return []
    answer = model.generate(
        "These are tutee utterances. Select up to three strong examples of reasoning, "
        "specific answers or asking for targeted help. Exclude acknowledgements and "
        "repetition. Return only comma-separated numeric IDs, or NONE.",
        "\n".join(f"{key}: {speech}" for key, (_, speech) in candidates.items()),
        max_tokens=48,
        analysis=True,
    )
    ids = dict.fromkeys(part.strip() for part in answer.split(","))
    return [candidates[key] for key in ids if key in candidates][:3]


def generate_with_roles(model, instruction, transcript, name, progress, status):
    turns = parse_turns(transcript)
    status("Checking tutee evidence…")
    evidence = select_evidence(model, turns)
    sources = "\n".join(f"{time}{speech}" for time, speech in evidence)
    guidance = (
        "\nTutor means I. Tutee is the learner. Other and Unknown cannot establish "
        "learner progress. Attribute demonstrations to me. Separate assisted attempts "
        "from independent answers. Check the surrounding dialogue before claiming "
        "understanding. Use the supplied name instead of he or she. Only include explicitly "
        "agreed plans. Keep success claims in What went well only. For achievements use only these "
        "tutee excerpts at the end of the transcript, if supported in context."
    )
    default = (
        instruction.partition("\n\nLesson participants:\n")[0] == config.DEFAULT_REPORT_INSTRUCTION
    )
    context = transcript + "\n\nSelected tutee excerpts:\n" + (sources or "None recorded.")
    report = model.generate(instruction + guidance, context, chunk_callback=progress)
    if default:
        # The local model can credit tutor demonstrations even with correct roles.
        # Ground the achievement section directly in the selected pupil's words.
        positive, following = config.REPORT_SECTION_HEADINGS[1:3]
        body = config.REPORT_MISSING_INFORMATION
        if evidence:
            quote = evidence[0][1]
            verb = "asked" if quote.endswith("?") else "said"
            body = f"{name} {verb}, “{quote}”"
        before, _, rest = report.partition("\n\n" + positive + "\n")
        _, separator, after = rest.partition("\n\n" + following + "\n")
        if separator:
            report = f"{before}\n\n{positive}\n{body}{separator}{after}"
    return report, sources
