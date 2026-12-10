"""Make docs/img/how-it-works.gif: half a minute on how BitaBu works, from the demo's real outputs and view.

    bitabu demo                       # in a scratch folder: the invented bakery, fixed dates
    python scripts/how_it_works_gif.py --demo <scratch>/bitabu-demo --view <folder of view screenshots>

The terminal scenes run the real commands on the demo (`git log`, `bitabu stale`, `bitabu context`) and draw what they
print; nothing is typed by hand except the captions. The view scenes are screenshots of `bitabu graph` on the same
demo, taken in a browser (PNG files, shown in name order). Needs Pillow and ffmpeg on the PATH; it is a tool for the
README, not part of BitaBu.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 960, 540
BG = (11, 14, 20)
PANEL = (21, 26, 35)
BAR = (33, 40, 52)
TEXT = (214, 219, 228)
DIM = (128, 138, 155)
BLUE = (102, 170, 255)
AMBER = (232, 170, 70)
RED = (240, 96, 96)
GREEN = (120, 200, 120)
FPS = 12
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for candidate in (FONTS / name, Path("/usr/share/fonts/truetype/dejavu") / "DejaVuSansMono.ttf"):
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default(size)


MONO = font("consola.ttf", 15)
MONO_B = font("consolab.ttf", 15)
SANS = font("segoeui.ttf", 22)
SANS_B = font("segoeuib.ttf", 22)
TITLE = font("segoeuib.ttf", 40)
SMALL = font("segoeui.ttf", 17)


def run(repo: Path, *args: str) -> list[str]:
    """What the command prints, stderr first (bitabu reports progress there), as a terminal would show it."""
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    out = subprocess.run(list(args), cwd=repo, capture_output=True, text=True, encoding="utf-8", env=env, check=True)
    return (out.stderr + out.stdout).rstrip("\n").splitlines()


def squeeze(lines: list[str]) -> list[str]:
    """No two blank lines in a row."""
    return [ln for i, ln in enumerate(lines) if ln.strip() or (i and lines[i - 1].strip())]


def color_of(line: str) -> tuple:
    s = line.strip()
    if s.startswith("$ "):
        return GREEN
    if s.startswith("- checkout/2") or "lines changed" in s:
        return RED
    if s.endswith(":") and not s.startswith("-"):
        return AMBER
    if s.startswith("- [x]") or s.startswith("- [ ]"):
        return BLUE
    return TEXT


def wrap(line: str, width: int = 104) -> list[str]:
    if len(line) <= width:
        return [line]
    indent = " " * (len(line) - len(line.lstrip()) + 2)
    out, rest = [], line
    while len(rest) > width:
        cut = rest.rfind(" ", 0, width)
        cut = cut if cut > len(indent) else width
        out.append(rest[:cut])
        rest = indent + rest[cut:].lstrip()
    return out + [rest]


def terminal(caption: str, lines: list[str], title: str = "bitabu-demo", highlight: str | None = None) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((32, 20), caption, font=SANS_B, fill=TEXT)
    top = 66
    d.rounded_rectangle((24, top, W - 24, H - 20), 10, fill=PANEL)
    d.rounded_rectangle((24, top, W - 24, top + 30), 10, fill=BAR)
    d.rectangle((24, top + 20, W - 24, top + 30), fill=BAR)
    for i, c in enumerate(((237, 106, 94), (245, 191, 79), (98, 197, 84))):
        d.ellipse((40 + i * 20, top + 10, 50 + i * 20, top + 20), fill=c)
    d.text((W // 2, top + 15), title, font=SMALL, fill=DIM, anchor="mm")
    y = top + 44
    for line in lines:
        if y > H - 40:
            break
        bold = highlight is not None and highlight in line
        d.text((44, y), line, font=MONO_B if bold or line.startswith("$ ") else MONO, fill=color_of(line))
        y += 21
    return img


def typed(caption: str, before: list[str], command: str, output: list[str], **kw) -> list[tuple[Image.Image, float]]:
    """The command typed letter by letter, then its output line by line, then a pause to read it."""
    frames = []
    for i in range(0, len(command) + 1, 2):
        frames.append((terminal(caption, before + ["$ " + command[:i] + "▌"], **kw), 1 / FPS))
    shown = before + ["$ " + command]
    for line in output:
        shown = shown + [line]
        frames.append((terminal(caption, shown, **kw), 0.07))
    frames[-1] = (frames[-1][0], 3.6)
    return frames


def card(title: str, sub: str, foot: str = "") -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((W // 2, H // 2 - 40), title, font=TITLE, fill=TEXT, anchor="mm")
    y = H // 2 + 14
    for part in sub.split("\n"):
        d.text((W // 2, y), part, font=SANS, fill=DIM, anchor="mm")
        y += 32
    if foot:
        d.text((W // 2, H - 48), foot, font=SANS_B, fill=BLUE, anchor="mm")
    return img


def view_frame(path: Path, caption: str) -> Image.Image:
    shot = Image.open(path).convert("RGB")
    shot.thumbnail((W, H - 60))
    img = Image.new("RGB", (W, H), BG)
    img.paste(shot, ((W - shot.width) // 2, 56 + (H - 56 - shot.height) // 2))
    ImageDraw.Draw(img).text((32, 18), caption, font=SANS_B, fill=TEXT)
    return img


def scenes(demo: Path, view: Path) -> list[tuple[Image.Image, float]]:
    grep_cmd = "grep -F -e '- [' specs/checkout/tasks.md"
    tasks = run(demo, "grep", "-F", "-e", "- [", "specs/checkout/tasks.md")
    log_cmd = "git log --format='%h %ad %s' --date=short -- src/payments.py"
    log = run(demo, "git", "log", "--format=%h %ad %s", "--date=short", "--", "src/payments.py")
    stale = run(demo, "bitabu", "stale")
    context = run(demo, "bitabu", "context", "src/receipts.py")
    keep, on = [], False              # two of its sections; the ones left out are marked with "…"
    for ln in context:
        if ln.startswith(("Pitfalls", "Who knows")):
            if keep:
                keep += ["…", ""]
            on = True
        elif ln.endswith(":") or ln.startswith("Context for"):
            on = False
        if on:
            keep.append(ln)
    out = [(card("BitaBu", "your project's logbook on a Relate graph:\nthe spec, git and the decisions, joined by file"),
            2.5)]
    cap1 = "1. A task is ticked. Later its code changes. Nobody re-reads the task."
    out += typed(cap1, [], grep_cmd, tasks, highlight="2. Card payments")[:-1]
    out += typed(cap1, ["$ " + grep_cmd, *tasks, ""], log_cmd, log, highlight="4575df5")
    with tempfile.TemporaryDirectory() as tmp:          # the real output of a fresh `bitabu demo`, up to "Demo ready"
        made = run(Path(tmp), "bitabu", "demo")
        made = made[:next(i for i, ln in enumerate(made) if ln.startswith("Demo ready")) + 1] + ["…"]
    out += typed("2. bitabu build puts git, the spec and the log in one graph", [], "bitabu demo", made)
    out += typed("3. One question, one answer: which done tasks went stale, and which commit did it",
                 [], "bitabu stale", [w for ln in stale for w in wrap(ln)], highlight="lines changed")
    out += typed("4. Before an agent edits a file: what applies to it, and who knows it",
                 ["# the agent calls the MCP tool context_for; the same answer on the command line:"],
                 "bitabu context src/receipts.py", [w for ln in keep for w in wrap(ln)], title="agent: context_for")
    shots = sorted(view.glob("*.png"))
    for i, shot in enumerate(shots):
        out.append((view_frame(shot, "5. The view: two people on two machines, their stages, the stale task in red"),
                    2.0 if i < len(shots) - 1 else 3.2))
    out.append((card("BitaBu", "every person and every agent knows what is still true",
                     "github.com/joseahernandez0725/bitabu  ·  bitabu demo"), 3.5))
    return out


def make_gif(frames: list[tuple[Image.Image, float]], out: Path) -> None:
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        lines = []
        for i, (img, seconds) in enumerate(frames):
            img.save(tmp / f"{i:04d}.png")
            lines += [f"file '{i:04d}.png'", f"duration {seconds:.3f}"]
        lines.append(f"file '{len(frames) - 1:04d}.png'")     # the concat demuxer needs the last file twice
        (tmp / "list.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        common = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt")]
        subprocess.run(common + ["-vf", "fps=12,palettegen=max_colors=128:stats_mode=diff", str(tmp / "pal.png")],
                       check=True)
        subprocess.run(common + ["-i", str(tmp / "pal.png"), "-lavfi",
                                 "fps=12[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle", "-loop", "0",
                                 str(out)], check=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--demo", type=Path, required=True, help="the folder bitabu demo made")
    p.add_argument("--view", type=Path, required=True, help="folder with PNG screenshots of the demo's view")
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "docs/img/how-it-works.gif")
    args = p.parse_args()
    frames = scenes(args.demo.resolve(), args.view)
    make_gif(frames, args.out)
    print(f"{args.out}: {len(frames)} frames, {sum(s for _, s in frames):.0f} s, "
          f"{args.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
