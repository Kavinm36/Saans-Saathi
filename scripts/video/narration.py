"""Narration for the demo video: one subtitle per line, synthesised with Amazon Polly.

Writes video/build/narration/vN.txt (SSML), vN.mp3 and vN.json (duration, subtitle start times).
"""
import json
import re
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "video/build/narration"
REGION, VOICE, ENGINE = "ap-southeast-2", "Kajal", "neural"

# Each string is one subtitle. "|" at the end adds a 300 ms pause.
SEGMENTS = {
    1: [
        "Every winter, Delhi-NCR's air-pollution rules change, sometimes overnight.|",
        "Can I drive my car? Are schools online? Is construction allowed?|",
        "The answers are buried in official CAQM orders.|",
        "Saans Saathi answers them in seconds, in Hindi or English, and shows you the exact order.",
    ],
    2: [
        "Here's what most apps get wrong: the GRAP stage isn't set by today's AQI.|",
        "It's set by CAQM orders.|",
        "So we show both: the stage in force, with the order that set it,",
        "and the AQI as a trend.|",
        "And when the government feed is late, we show the data's age instead of faking it.",
    ],
    3: [
        "Ramesh drives a BS-IV diesel taxi in Noida.|",
        "Today, at Stage II, he's allowed.|",
        "But if Stage III is invoked, he isn't, so he can plan ahead.|",
        "This verdict never comes from the AI.|",
        "A deterministic rules engine, built from the official schedule and checked by hand, decides.",
        "The AI only explains.|",
        "And here's the exact clause, on page 24 of the order.",
    ],
    4: [
        "Now a parent asks in Hindi: are schools online today?|",
        "The answer: no GRAP action on schools is in force at Stage II.|",
        "Hybrid classes start only if Stage III is invoked.|",
        "Every quote is checked word for word against the source page before it's shown.",
    ],
    5: [
        "Try to trick it, and it corrects you with the facts.|",
        "Ask something outside its scope, and it tells you, instead of guessing.",
    ],
    6: [
        "It all runs serverless on AWS. Amplify hosts the app.|",
        "API Gateway and Lambda handle requests.|",
        "A Bedrock Knowledge Base on S3 Vectors searches the official orders,",
        "and Amazon Nova writes the explanation.|",
        "DynamoDB stores the stage in force, AQI readings and feedback,",
        "and EventBridge checks CPCB for new AQI data every 15 minutes.",
    ],
    7: [
        "Here's the real stack, deployed with AWS SAM.|",
        "The knowledge base is active, on S3 Vectors.|",
        "And a live API call returns the stage, the order date and the AQI.",
    ],
    8: [
        "We measured it. On 40 human-verified questions in Hindi and English,",
        "it scores 34 to 36 out of 40, up from 15 on our first run,",
        "with every quote verified against the source.|",
        "Saans Saathi: GRAP rules you can trust, with the order to prove it.",
    ],
}

# Applied in one pass, so a replacement is never itself replaced.
SPOKEN = {
    "Delhi-NCR": ("sub", "Delhi N C R"), "Saans Saathi": ("sub", "saans saathi"),
    "BS-IV": ("sub", "B S four"), "GRAP": ("sub", "grap"), "CAQM": ("sub", "C A Q M"),
    "CPCB": ("sub", "C P C B"), "AQI": ("sub", "A Q I"), "API": ("sub", "A P I"),
    "AWS": ("sub", "A W S"), "SAM": ("sub", "sam"), "AI": ("sub", "A I"),
    "S3": ("sub", "S three"), "DynamoDB": ("sub", "Dynamo D B"),
    "Stage III": ("word", "Stage three"), "Stage II": ("word", "Stage two"),
    "24": ("word", "twenty-four"), "40": ("word", "forty"), "34": ("word", "thirty-four"),
    "36": ("word", "thirty-six"), "15": ("word", "fifteen"),
}
PATTERN = re.compile(r"(?<!\w)(" + "|".join(sorted(SPOKEN, key=len, reverse=True)) + r")(?!\w)")


def speak(text):
    def swap(m):
        kind, value = SPOKEN[m[1]]
        return value if kind == "word" else f'<sub alias="{value}">{m[1]}</sub>'
    return PATTERN.sub(swap, text)


def ssml(lines):
    body = []
    for i, line in enumerate(lines):
        pause = ' <break time="300ms"/>' if line.endswith("|") else ""
        body.append(f'<mark name="{i}"/>{speak(line.rstrip("|"))}{pause}')
    return '<speak>\n' + "\n".join(body) + "\n</speak>"


def polly(script, target, *output):
    subprocess.run(["aws", "polly", "synthesize-speech", "--region", REGION, "--voice-id", VOICE,
                    "--engine", ENGINE, "--language-code", "en-IN", "--text-type", "ssml",
                    "--text", script, *output, str(target)], check=True, stdout=subprocess.DEVNULL)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total = 0
    for n, lines in SEGMENTS.items():
        text = ssml(lines)
        (OUT / f"v{n}.txt").write_text(text, encoding="utf-8")
        mp3, marked = OUT / f"v{n}.mp3", OUT / f"v{n}.marks"
        polly(text, mp3, "--output-format", "mp3", "--sample-rate", "24000")
        polly(text, marked, "--speech-mark-types", "ssml", "--output-format", "json")
        marks = [json.loads(row)["time"] / 1000 for row in marked.read_text().splitlines()]
        assert len(marks) == len(lines), (n, marks)
        duration = float(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)]))
        total += duration
        subs = [line.rstrip("|") for line in lines]
        (OUT / f"v{n}.json").write_text(json.dumps({"duration": duration, "marks": marks, "subs": subs}))
        print(f"v{n} {duration:6.2f}s  {marks}")
    print(f"total {total:.2f}s ({VOICE}, {ENGINE}, {REGION})")
    assert total <= 160, "tighten the wording: voice must be at most 2:40"


if __name__ == "__main__":
    main()
