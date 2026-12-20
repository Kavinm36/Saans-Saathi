"""Cut the terminal scene, compose every scene at 1080p and export the final video."""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD, FINAL = ROOT / "video/build", ROOT / "video/final"
VIDEO = FINAL / "saans-saathi-demo.mp4"
FADE, LEAD, TAIL, ZOOM = 9, 0.4, 0.7, 0.15  # FADE is in frames (0.3 s)
X264 = ["-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-preset", "veryfast"]
COLOUR = "scale=out_color_matrix=bt709:out_range=tv,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709"
TITLES = {1: "The rule changes overnight", 2: "Orders set the stage, not the AQI", 3: "Vehicle check: can Ramesh drive today?",
          4: "Ask in Hindi", 5: "It corrects you", 6: "Built on AWS", 7: "The live AWS stack", 8: "Measured accuracy"}
# Source seconds of video/raw/c7.mp4 to keep: each command, then its full output.
# Left out: idle time, mouse selections and the clipboard pop-up. (from, to, subtitle it belongs to)
TERMINAL = [(7.0, 8.5, 0), (8.7, 12.3, 0), (21.9, 22.9, 1), (23.1, 25.6, 1), (32.0, 34.4, 2), (34.7, 37.5, 2)]


def ffmpeg(*args):
    run = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", *map(str, args)], cwd=BUILD, capture_output=True, text=True, encoding="utf-8")
    if run.returncode:
        raise SystemExit(run.stderr[-3000:])
    return run.stderr


def voice(n):
    return json.loads((BUILD / f"narration/v{n}.json").read_text())


def lengths(v):
    ends = v["marks"][1:] + [v["duration"]]
    return [end - start for start, end in zip(v["marks"], ends)]


def scene(n):
    if n != 7:
        return json.loads((BUILD / f"s{n}.json").read_text())
    v = voice(7)
    at = [LEAD + m - v["marks"][0] for m in v["marks"]]
    return {"total": at[-1] + lengths(v)[-1] + TAIL, "at": at, "zooms": []}


def terminal(s):
    """Fit each command and its output to the subtitle that describes it, by holding or trimming still frames."""
    bounds = [0, *s["at"][1:], s["total"]]
    parts = []
    for i in range(3):
        (a, b, _), (c, d, _) = [t for t in TERMINAL if t[2] == i]
        room = bounds[i + 1] - bounds[i]
        command = min(b - a, 1.5)
        parts += [(a, b, command), (c, d, room - command)]
    graph = "".join(
        f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=20,trim=0:{want:.3f},setpts=PTS-STARTPTS,fps=30[p{i}];"
        for i, (a, b, want) in enumerate(parts))
    graph += "".join(f"[p{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}[v]"
    ffmpeg("-i", "../raw/c7.mp4", "-filter_complex", graph, "-map", "[v]", *X264, "-crf", 12, "s7.mp4")


def zoompan(zooms, total):
    """One weight per zoom, eased in and out; the weights move the centre to the element."""
    weights = []
    for z in zooms:
        ease = lambda t: f"(st(0,clip((it-{t:.3f})/0.8,0,1))*0+ld(0)*ld(0)*(3-2*ld(0)))"
        weights.append((f"({ease(z['from'])}-{ease(z.get('to', total + 9))})", 10 + z["y"] * 976))
    amount = "+".join(w for w, _ in weights)
    centre = "540+" + "+".join(f"{w}*{y - 540:.1f}" for w, y in weights)
    return f"zoompan=z='1+{ZOOM}*({amount})':x='iw/2-iw/zoom/2':y='({centre})*2-ih/zoom/2':d=1:fps=30:s=1920x1080"


def compose(n, s):
    v, total = voice(n), s["total"]
    # Layers are mixed in RGB (gbrp), so every source keeps the same paper colour.
    args = ["-i", "s7.mp4"] if n == 7 else ["-f", "concat", "-i", f"s{n}.txt"]
    if n <= 5:
        args += ["-i", "overlay/device.png"]
        graph = (f"color=0xF6F3EC:s=3840x2160:r=30:d={total},format=gbrp[bg];[0:v]fps=30,scale=902:1952:flags=lanczos,format=gbrp[phone];"
                 f"[1:v]scale=3840:2160[dev];[bg][phone]overlay=1469:20:format=gbrp[a];[a][dev]overlay=format=gbrp[b];"
                 f"[b]{zoompan(s['zooms'], total) if s['zooms'] else 'scale=1920:1080'}[c0]")
    elif n == 7:
        graph = f"color=0xF6F3EC:s=1920x1080:r=30:d={total},format=gbrp[bg];[0:v]scale=1694:900:flags=lanczos,format=gbrp[t];[bg][t]overlay=113:80:format=gbrp[c0]"
    else:
        graph = "[0:v]fps=30,format=gbrp[c0]"
    last = "c0"
    pngs = [(f"label{n}", 0, total + 1)] if n not in (6, 8) else []
    for i, (start, spoken) in enumerate(zip(s["at"], lengths(v))):
        end = s["at"][i + 1] if i + 1 < len(s["at"]) else total
        pngs.append((f"v{n}-{i}", start, min(end, start + spoken + 0.3)))
    for i, (name, start, end) in enumerate(pngs, 1):
        args += ["-i", f"overlay/{name}.png"]
        source = args.count("-i") - 1
        graph += f";[{last}][{source}:v]overlay=format=gbrp:enable='gte(t,{start:.3f})*lt(t,{end:.3f})'[c{i}]"
        last = f"c{i}"
    ffmpeg(*args, "-filter_complex", graph + f";[{last}]fps=30,{COLOUR},format=yuv420p[v]", "-map", "[v]", "-t", total, *X264, "-crf", 12, f"c{n}.mp4")


def count(name):
    return int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", BUILD / name]))


def piece(n, kind, frames):
    """A scene without its fades, or the fade into the next scene. One xfade chain would buffer whole scenes in memory."""
    name, end = f"p{n}-{kind}.mp4", frames[n]
    if kind == "body":
        graph = f"[0:v]trim=start_frame={FADE if n > 1 else 0}:end_frame={end - FADE if n < 8 else end},setpts=PTS-STARTPTS[v]"
        args = ["-i", f"c{n}.mp4"]
    else:
        args = ["-i", f"c{n}.mp4", "-i", f"c{n + 1}.mp4"]
        graph = (f"[0:v]trim=start_frame={end - FADE},setpts=PTS-STARTPTS[a];[1:v]trim=end_frame={FADE},setpts=PTS-STARTPTS[b];"
                 f"[a][b]blend=all_expr='A*(1-(N+1)/{FADE + 1})+B*(N+1)/{FADE + 1}'[v]")
    ffmpeg(*args, "-filter_complex", graph, "-map", "[v]", *X264, "-crf", 20, "-video_track_timescale", 15360, name)
    return name


def main(composed=False):
    FINAL.mkdir(parents=True, exist_ok=True)
    scenes = {n: scene(n) for n in range(1, 9)}
    if not composed:
        terminal(scenes[7])
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(compose, scenes.keys(), scenes.values()))

    frames = {n: count(f"c{n}.mp4") for n in scenes}
    starts, clock = {}, 0
    for n in scenes:
        starts[n] = clock / 30
        clock += frames[n] - FADE
    total = (clock + FADE) / 30
    assert total <= 178, f"too long: {total:.1f} s"

    # Voice: each subtitle's audio goes where the scene asked for it; unbroken runs stay in one piece.
    args, graph, pieces = [], "", 0
    for n, s in scenes.items():
        args += ["-i", f"narration/v{n}.mp3"]
        v, first = voice(n), 0
        size = lengths(v)
        for i in range(len(size)):
            if i + 1 < len(size) and abs(s["at"][i + 1] - s["at"][i] - size[i]) < 0.002:
                continue
            begin, end = v["marks"][first], v["marks"][i] + size[i]
            delay = round((starts[n] + s["at"][first]) * 1000)
            graph += f"[{n - 1}:a]atrim={begin:.3f}:{end:.3f},asetpts=PTS-STARTPTS,aresample=48000,adelay={delay}[a{pieces}];"
            pieces, first = pieces + 1, i + 1
    graph += "".join(f"[a{i}]" for i in range(pieces)) + f"amix=inputs={pieces}:normalize=0,apad[m]"
    ffmpeg(*args, "-filter_complex", graph, "-map", "[m]", "-t", total, "voice.wav")
    measured = re.search(r'"input_i" : "([-.\d]+)"', ffmpeg("-i", "voice.wav", "-af", "loudnorm=print_format=json", "-f", "null", "-"))[1]
    level = f"volume={-16 - float(measured):.2f}dB,alimiter=limit=0.84:level=false"  # -16 LUFS, peaks under -1.5 dB

    with ThreadPoolExecutor(4) as pool:
        parts = list(pool.map(lambda job: piece(*job), [(n, kind, frames) for n in scenes for kind in ("body", "fade") if (n, kind) != (8, "fade")]))
    (BUILD / "parts.txt").write_text("".join(f"file '{name}'\n" for name in parts))
    # -ac 2: ffmpeg 9.1 hangs on mono AAC at 192k
    ffmpeg("-f", "concat", "-i", "parts.txt", "-i", "voice.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", level,
           "-ac", 2, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", total, VIDEO)

    (FINAL / "check").mkdir(exist_ok=True)
    chapters = []
    for n, s in scenes.items():
        print(f"{n}  starts {starts[n]:6.1f}  length {s['total']:5.1f}  voice {voice(n)['duration']:5.1f}")
        chapters.append(f"{int(starts[n]) // 60}:{int(starts[n]) % 60:02d} {TITLES[n]}")
        for j, part in enumerate((0.4, 0.85), 1):
            ffmpeg("-ss", starts[n] + part * s["total"], "-i", VIDEO, "-frames:v", 1, FINAL / f"check/{n}-{j}.png")
    (FINAL / "youtube.txt").write_text("\n".join([
        "Saans Saathi: GRAP rules you can trust | AWS Winter Hacks", "",
        "Delhi-NCR's air-pollution (GRAP) rules can change overnight. Saans Saathi tells you what is allowed today, in Hindi or English, and shows the exact CAQM order.",
        "A rules engine decides vehicle verdicts; Amazon Bedrock only explains, and every quote is checked word for word against the source page.",
        "Built on AWS by Gururaghav K K and Kavin for AWS × WeMakeDevs Winter Hacks. Narration voice generated with Amazon Polly.", "",
        "Live app: https://main.d2oi249xkrdm8y.amplifyapp.com",
        "Code: https://github.com/Kavinm36/Saans-Saathi", "", "Chapters", *chapters, ""]), encoding="utf-8")
    print(f"total {total:.2f} s, {VIDEO.stat().st_size / 1e6:.1f} MB, {VIDEO}")


if __name__ == "__main__":
    main(composed="--composed" in sys.argv)  # --composed: keep the scenes and only redo the export
