"""Build the silent voice-over video from reports/video_script.md.

Run from the project root:  .venv/bin/python video/build_video.py
Outputs: video/BurnSmart_Video_silent.mp4, video/voiceover_cues.srt, video/voiceover_script.md,
and video/build/ (intermediate files + one mid-segment frame per segment for checking).
"""
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.config import REPORTS_DIR  # noqa: E402

VIDEO_DIR = ROOT / "video"
BUILD = VIDEO_DIR / "build"
OUT = VIDEO_DIR / "BurnSmart_Video_silent.mp4"
PPTX = ROOT / "slides" / "BurnSmart_Presentation.pptx"
SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
W, H, FPS = 1920, 1080, 30
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]

# Code rows, in script order: (file, first line, last line, {highlighted line: text it must contain}).
# The "must contain" text makes the build fail loudly if the source files drift from these line numbers.
CODE = [
    ("src/data_prep.py", 37, 41, {39: 'on="User_ID"'}),
    ("src/data_prep.py", 50, 65, {59: "* 100", 60: "* 60", 61: "Avg_BPM", 63: ".lower()"}),
    ("src/data_prep.py", 64, 84, {64: 'out["source"] = source', 71: "drop_duplicates", 75: "dropna",
                                  78: "between", 79: "Calories", 80: "df[ok]"}),
    ("src/train.py", 262, 270, {265: "train_test_split", 266: 'stratify=df["source"]', 267: "test_indices.csv"}),
    ("src/train.py", 39, 46, {42: "ColumnTransformer", 43: "OneHotEncoder", 44: "StandardScaler", 45: "])"}),
    ("src/train.py", 30, 36, {32: "LinearRegression", 33: "DecisionTree", 34: "RandomForest", 35: "XGBoost"}),
    ("src/train.py", 262, 278, {273: "no_src", 274: "WITHOUT source"}),
]


def parse_script():
    rows = []
    for line in (REPORTS_DIR / "video_script.md").read_text().splitlines():
        m = re.match(r"\|\s*(\d+):(\d\d)–(\d+):(\d\d)\s*\|(.*)\|(.*)\|\s*$", line)
        if not m:
            continue
        a, b = int(m[1]) * 60 + int(m[2]), int(m[3]) * 60 + int(m[4])
        sp = re.match(r"\s*\*\*(\w+):\*\*\s*(.*)", m[6])
        rows.append({"start": a, "end": b, "dur": b - a, "screen": m[5].strip(),
                     "speaker": sp[1], "say": sp[2].strip()})
    assert len(rows) == 18, f"expected 18 script rows, got {len(rows)}"
    assert all(r1["end"] == r2["start"] for r1, r2 in zip(rows, rows[1:])), "script rows must be contiguous"
    for i in range(7):
        assert rows[i]["screen"].startswith(f"Slide {i + 1}"), rows[i]["screen"]
    for r, (f, *_rest) in zip(rows[7:14], CODE):
        assert f in r["screen"], (f, r["screen"])
    assert all(r["screen"].startswith("App") for r in rows[14:]), "last 4 rows must be the app demo"
    return rows


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True)


def still_segment(png, dur, out):
    ff("-loop", "1", "-i", png, "-frames:v", dur * FPS, "-vf", f"scale={W}:{H},fps={FPS}", *ENC, out)


# ---------- slides ----------
def render_slides():
    import pymupdf
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", BUILD, PPTX],
                   check=True, capture_output=True)
    doc = pymupdf.open(BUILD / f"{PPTX.stem}.pdf")
    pngs = []
    for i, page in enumerate(doc, 1):
        # per-axis zoom: a single zoom rounds the 16:9 page to 1920x1081
        pix = page.get_pixmap(matrix=pymupdf.Matrix(W / page.rect.width, (H - 0.01) / page.rect.height), alpha=False)
        assert (pix.width, pix.height) == (W, H), (pix.width, pix.height)
        pngs.append(BUILD / f"slide{i}.png")
        pix.save(pngs[-1])
    return pngs


# ---------- code ----------
def render_code(path, first, last, hl, out):
    from PIL import Image, ImageDraw, ImageFont
    from pygments import highlight
    from pygments.formatters import ImageFormatter
    from pygments.lexers import PythonLexer

    lines = (ROOT / path).read_text().splitlines()
    assert last - first + 1 <= 25, f"{path}:{first}-{last} is more than 25 lines"
    for n, must in hl.items():
        assert must in lines[n - 1], f"{path}:{n} no longer contains {must!r}: {lines[n - 1]!r}"
    code = "\n".join(lines[first - 1:last]) + "\n"
    for size in (34, 30, 26, 24, 22):  # biggest font that fits the frame; never below 22px
        fmt = ImageFormatter(style="monokai", font_name="Menlo", font_size=size, line_numbers=True, line_number_chars=len(str(last)) + 1,
                             line_number_start=first, hl_lines=[n - first + 1 for n in hl],
                             hl_color="#4a4b3c", line_number_bg="#272822", line_number_fg="#75715e",
                             line_number_separator=False, image_pad=28, line_pad=10)
        tmp = BUILD / "code_tmp.png"
        tmp.write_bytes(highlight(code, PythonLexer(), fmt))
        img = Image.open(tmp).convert("RGB")
        if img.width <= W - 60 and img.height <= H - 140:
            break
    else:
        raise SystemExit(f"{path}:{first}-{last} does not fit at 22px")
    canvas = Image.new("RGB", (W, H), "#272822")
    bar = 86
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, W, bar], fill="#1b1c17")
    d.rectangle([0, bar - 4, W, bar], fill="#F08A24")
    font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 36)
    d.text((48, bar // 2 - 2), f"{path}   ·   lines {first}–{last}", font=font, fill="#f8f8f2", anchor="lm")
    canvas.paste(img, ((W - img.width) // 2, bar + (H - bar - img.height) // 2))
    canvas.save(out)
    return size


# ---------- demo ----------
APP_URL = "http://localhost:8501"


def record_demo():
    """Record the 4 demo rows in one browser session; return (video path, [(start, end)] per row)."""
    from playwright.sync_api import sync_playwright

    server = subprocess.Popen([ROOT / ".venv/bin/streamlit", "run", "app/app.py", "--server.headless", "true",
                               "--server.port", "8501", "--browser.gatherUsageStats", "false"],
                              cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(APP_URL, timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise SystemExit("Streamlit did not start on port 8501")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": W, "height": H}, color_scheme="light",
                                      record_video_dir=str(BUILD / "rec"), record_video_size={"width": W, "height": H})
            page = ctx.new_page()
            t0 = time.monotonic()
            now = lambda: time.monotonic() - t0  # noqa: E731
            pause = page.wait_for_timeout

            def slider(label, target, step_ms=170):
                knob = page.locator('[data-testid="stSlider"]', has_text=label).locator('input[type="range"]')
                for _ in range(3):
                    cur = round(float(knob.input_value()))
                    if cur == target:
                        return
                    key = "ArrowRight" if target > cur else "ArrowLeft"
                    for _ in range(abs(target - cur)):
                        knob.press(key)
                        pause(step_ms)
                    pause(400)
                raise SystemExit(f"could not set {label} to {target}")

            def predict(expect_note=False):
                page.get_by_role("button", name="Predict").click()
                page.get_by_text("Estimated calories burned").wait_for()
                if expect_note:
                    page.get_by_text("Few training examples exist").wait_for()

            def session(name, settle_ms=1200):
                page.get_by_text(name, exact=True).click()
                page.get_by_text("Slider ranges match").wait_for()
                pause(settle_ms)

            page.goto(APP_URL)
            page.get_by_role("button", name="Predict").wait_for()
            pause(2000)
            spans = []

            s = now()  # row 1: lab, 20 min, 100 bpm
            session("Short cardio session (lab data)")
            slider("Workout duration", 20)
            pause(600)
            slider("Average heart rate", 100)
            pause(900)
            predict()
            pause(3500)
            spans.append((s, now()))

            s = now()  # row 2: gym, 75 min, 140 bpm
            session("Gym session")
            slider("Workout duration", 75)
            pause(500)
            slider("Average heart rate", 140)
            pause(800)
            predict()
            pause(3000)
            spans.append((s, now()))

            s = now()  # row 3: lab, 28 min -> note
            session("Short cardio session (lab data)", settle_ms=500)  # 8 s slot: reach the note by mid-row
            slider("Workout duration", 28, step_ms=110)
            pause(300)
            predict(expect_note=True)
            pause(2500)
            spans.append((s, now()))

            s = now()  # row 4: Model comparison tab, slow scroll
            page.get_by_role("tab", name="Model comparison").click()
            page.get_by_text("Test-set results").wait_for()
            pause(1500)
            page.mouse.move(W / 2, H / 2)
            for _ in range(40):
                page.mouse.wheel(0, 70)
                pause(160)
            pause(1000)
            spans.append((s, now()))

            video = Path(page.video.path())
            ctx.close()  # finalises the recording
            browser.close()
        return video, spans
    finally:
        server.terminate()
        server.wait(timeout=10)


def demo_segment(video, start, end, dur, out):
    """Cut [start, end] from the recording; pad with the last frame (never speed up), cap at dur."""
    ff("-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", video,
       "-vf", f"fps={FPS},scale={W}:{H},tpad=stop_mode=clone:stop_duration={dur}",
       "-frames:v", dur * FPS, *ENC, out)


# ---------- text outputs ----------
def ts(sec, srt=True):
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d},000" if srt else f"{sec // 60}:{sec % 60:02d}"


def write_cues(rows):
    plain = lambda s: re.sub(r"[*`]", "", s)  # noqa: E731
    srt = [f"{i}\n{ts(r['start'])} --> {ts(r['end'])}\n{r['speaker']}: {plain(r['say'])}\n"
           for i, r in enumerate(rows, 1)]
    (VIDEO_DIR / "voiceover_cues.srt").write_text("\n".join(srt))
    md = ["# BurnSmart: voice-over teleprompter", "",
          "Generated from `reports/video_script.md` by `video/build_video.py`. "
          "Play `BurnSmart_Video_silent.mp4` and read each line when its time comes up.", "",
          "| Time | Speaker | Say | On screen |", "|---|---|---|---|"]
    md += [f"| {ts(r['start'], False)}–{ts(r['end'], False)} | **{r['speaker']}** | {r['say']} | {r['screen']} |"
           for r in rows]
    (VIDEO_DIR / "voiceover_script.md").write_text("\n".join(md) + "\n")


# ---------- verify ----------
def probe(path, *entries):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", *entries, str(path)],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def verify(rows, segs):
    print("\nrow  expected  actual  ok   on screen")
    ok_all = True
    for i, (r, seg) in enumerate(zip(rows, segs), 1):
        actual = float(probe(seg, "-show_entries", "format=duration")["format"]["duration"])
        ok = abs(actual - r["dur"]) <= 0.5
        ok_all &= ok
        print(f"{i:>3}  {r['dur']:>8.2f}  {actual:>6.2f}  {'yes' if ok else 'NO ':3}  {r['screen'][:60]}")
        mid = r["start"] + r["dur"] / 2
        ff("-ss", f"{mid}", "-i", OUT, "-frames:v", 1, BUILD / f"check_{i:02d}.png")
    info = probe(OUT, "-show_streams", "-show_format")
    kinds = [s["codec_type"] for s in info["streams"]]
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    total = float(info["format"]["duration"])
    errors = subprocess.run(["ffmpeg", "-v", "error", "-i", str(OUT), "-f", "null", "-"],
                            capture_output=True, text=True).stderr.strip()
    print(f"\nstreams: {kinds}  size: {v['width']}x{v['height']}  fps: {v['r_frame_rate']}")
    print(f"total: {total:.2f} s ({int(total // 60)}:{total % 60:05.2f})  file: {OUT.stat().st_size / 1e6:.1f} MB")
    print(f"decode errors: {errors or 'none'}")
    checks = {"durations within 0.5 s": ok_all, "no audio stream": "audio" not in kinds,
              "1920x1080 @ 30 fps": (v["width"], v["height"], v["r_frame_rate"]) == (W, H, "30/1"),
              "total 4:20-4:40": 260 <= total <= 280, "no decode errors": not errors}
    for k, val in checks.items():
        print(f"  [{'PASS' if val else 'FAIL'}] {k}")
    print(f"mid-segment frames: {BUILD}/check_NN.png")
    return all(checks.values())


def main():
    rows = parse_script()
    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir(parents=True)
    write_cues(rows)
    segs = [BUILD / f"seg_{i:02d}.mp4" for i in range(1, len(rows) + 1)]

    for png, r, seg in zip(render_slides(), rows[:7], segs[:7]):
        still_segment(png, r["dur"], seg)
    for i, (spec, r, seg) in enumerate(zip(CODE, rows[7:14], segs[7:14]), 8):
        png = BUILD / f"code_{i:02d}.png"
        size = render_code(*spec, png)
        print(f"code row {i}: {spec[0]}:{spec[1]}-{spec[2]} at {size}px")
        still_segment(png, r["dur"], seg)
    video, spans = record_demo()
    for i, ((s, e), r, seg) in enumerate(zip(spans, rows[14:], segs[14:]), 15):
        flag = "  (over: end trimmed)" if e - s > r["dur"] else ""
        print(f"demo row {i}: recorded {e - s:.1f} s for a {r['dur']} s slot{flag}")
        demo_segment(video, s, e, r["dur"], seg)

    (BUILD / "concat.txt").write_text("".join(f"file '{s.name}'\n" for s in segs))
    ff("-f", "concat", "-safe", 0, "-i", BUILD / "concat.txt", "-c", "copy", "-an", "-movflags", "+faststart", OUT)
    sys.exit(0 if verify(rows, segs) else 1)


if __name__ == "__main__":
    main()
