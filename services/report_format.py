import re

import config


def plain_report_line(line):
    """Remove unsupported markup while retaining the report text."""
    line = re.sub(r"\*\*([^*\n]+)\*\*|__([^_\n]+)__",
                  lambda match: (match[1] or match[2]).strip(), line)
    line = re.sub(r"\*([^*\n]+)\*|(?<!\w)_([^_\n]+)_(?!\w)",
                  lambda match: (match[1] or match[2]).strip(), line)
    line = re.sub(r"^`{3,}.*$", "", line.strip())
    line = re.sub(r"(?<!`)`([^`]+)`(?!`)", r"\1", line)
    line = re.sub(
        r"\$\$([^$]+)\$\$|\$([^$]+)\$",
        lambda match: _plain_math(match[1] or match[2]),
        line,
    )
    line = line.replace("⁻¹", "^(-1)").translate(
        str.maketrans({"−": "-", "≤": "<=", "≥": ">=", "×": "x", "÷": "/"})
    )
    return re.sub(r"^[-*+•]\s+", "- ", line)


def _plain_math(expression):
    expression = re.sub(r"\\overline\{([^{}]+)\}", r"\1 (\1 recurring)", expression)
    while fraction := re.search(r"\\(?:d|t)?frac\{([^{}]+)\}\{([^{}]+)\}", expression):
        numerator, denominator = fraction.groups()
        expression = (
            expression[:fraction.start()]
            + f"({numerator} / {denominator})"
            + expression[fraction.end():]
        )
    for command, replacement in (
        (r"\\div\b", " / "),
        (r"\\times\b", " x "),
        (r"\\leq?\b", " <= "),
        (r"\\geq?\b", " >= "),
        (r"\\circ\b", " degrees"),
    ):
        expression = re.sub(command, replacement, expression)
    return " ".join(expression.split())


def report_editor_text(report, *, tutor_name="", tutee_name=""):
    """Prepare generated text for copying from the report editor."""
    lines = (
        re.sub(r"^#{1,6}\s+", "", plain_report_line(line))
        for line in report.splitlines()
        if not line.lstrip().startswith(("```", "~~~"))
    )
    return re.sub(
        r"\b(?:the|my)\s+(tutor|tutee|student|learner)\b",
        lambda match: (
            (tutor_name if match[1].casefold() == "tutor" else tutee_name)
            or match[0]
        ),
        "\n".join(lines).strip(),
        flags=re.IGNORECASE,
    )


def format_default_report(report):
    """Keep the default report in the configured section layout."""
    headings = {
        heading.split(". ", 1)[1].casefold(): heading
        for heading in config.REPORT_SECTION_HEADINGS
    }
    sections = {heading: [] for heading in config.REPORT_SECTION_HEADINGS}
    preamble = []
    body = preamble
    for line in report.splitlines():
        line = plain_report_line(line)
        heading = re.sub(r"^(?:#+\s*|\d+[.)]\s*)+", "", line).rstrip(":").strip()
        if section := headings.get(heading.casefold()):
            body = sections[section]
        elif line:
            is_bullet = line.startswith("- ")
            line = line.removeprefix("- ")
            if is_bullet and body and body[-1][-1] not in ".!?:;":
                body[-1] += "."
            body.append(line)

    if not any(sections.values()):
        sections[config.REPORT_SECTION_HEADINGS[0]] = [
            line for line in preamble
            if not re.match(
                r"^(?:#+\s*|(?:professional\s+)?(?:tutoring\s+)?lesson report\b"
                r"|(?:date|subject|student|tutee|tutor)\s*:)",
                line,
                re.IGNORECASE,
            )
        ]

    return "\n\n".join(
        f"{heading}\n{' '.join(lines) or config.REPORT_MISSING_INFORMATION}"
        for heading, lines in sections.items()
    )
