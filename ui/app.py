"""Streamlit front end for maigret: search, run options, clickable history.

Each search runs maigret as a detached subprocess and is stored in its own
folder under reports/ui/<user>_<timestamp>/ (options.json, log.txt, maigret's
*_simple.json reports and, with AI on, *_ai.md). Because the process is
detached, clicking around the UI never interrupts a search; Cancel stops it.
Deleting a history entry moves its folder to reports/ui/.trash/.
Start with the `ui` salias.
"""

import html
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

REPO = Path(__file__).resolve().parent.parent
RUNS = REPO / "reports" / "ui"
TRASH = RUNS / ".trash"
VPN_PROXY = "socks5://10.200.0.2:1080"
LOG_TAIL = 40
PREFS = RUNS / "prefs.json"
DEFAULT_PREFS = {"follow": False, "all_sites": False, "cloudflare": False, "vpn": False,
                 "ai": True, "top_sites": 500}

st.set_page_config(page_title="maigret", page_icon=":material/person_search:", layout="wide")

INK, YELLOW, RED, PAGE = "#141414", "#f5c400", "#c8321f", "#f3f2ee"

# Material "directions_run" (Apache-2.0), animated while a search runs. Served as
# an <img> data URI because st.html strips inline <svg>.
RUNNER_PATH = (
    "M13.49 5.48c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm-3.6 13.9l1-4.4 2.1 2v6h2v-7.5"
    "l-2.1-2 .6-3c1.3 1.5 3.3 2.5 5.5 2.5v-2c-1.9 0-3.5-1-4.3-2.4l-1-1.6c-.4-.6-1-1-1.7-1"
    "-.3 0-.5.1-.8.1l-5.2 2.2v4.7h2v-3.4l1.8-.7-1.6 8.1-4.9-1-.4 2 7 1.4z"
)
RUNNER_IMG = (
    '<img alt="" width="30" height="30" src="data:image/svg+xml;utf8,'
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'>"
    f"<path fill='%23141414' d='{RUNNER_PATH}'/></svg>\">"
)

# The telephone directory: yellow edge band (sidebar), ink type, dot leaders,
# A–Z letter blocks, red only for state stamps. Archivo's width axis gives the
# condensed directory voice (font-variation-settings, since Streamlit's
# @font-face declares no font-stretch range).
CSS = """
<style>
::selection { background: YELLOW; color: INK; }
* { scrollbar-color: #b9b7ae transparent; scrollbar-width: thin; }
:focus-visible { outline: 2px solid INK; outline-offset: 2px; }
.cond { font-variation-settings: "wdth" 62; }
[data-testid="stHeaderActionElements"] { display: none; }
[data-testid="stHeader"] { background: transparent; height: 2.4rem; }
[data-testid="stMarkdownContainer"] code { color: INK; background: #fff; border: 1px solid #14141433; }

/* yellow edge band */
@media (min-width: 900px) {
  [data-testid="stSidebar"][data-collapsed="false"] { width: 360px !important; min-width: 360px; }
}
[data-testid="stSidebarHeader"] { height: 1rem; min-height: 1rem; padding: 0; }
.brand { font-variation-settings: "wdth" 62; font-weight: 900; font-size: 3.1rem; line-height: .86;
  letter-spacing: -.01em; border-bottom: 3px solid INK; padding-bottom: .55rem; color: INK; }
.brand span { display: block; font-variation-settings: "wdth" 100; font-size: .7rem; font-weight: 700;
  letter-spacing: .2em; margin-top: .55rem; line-height: 1.2; }
.label { font-size: .7rem; font-weight: 800; letter-spacing: .2em; color: INK;
  border-bottom: 1px solid INK; padding: 1rem 0 .25rem; }
.hint { font-size: .85rem; color: #3d3a2a; }

/* history listings: name …… detail, isolated ✕ */
.st-key-history { gap: 0; }
[class*="st-key-hrow_"] { gap: 0; border-bottom: 1px solid #14141440; }
[class*="st-key-h_"] button { background: transparent; border: 0; border-radius: 0; min-height: 0;
  padding: .5rem .45rem; color: INK; justify-content: flex-start; width: 100%; }
[class*="st-key-h_"] button:hover { background: #14141412; color: INK; }
[class*="st-key-h_"] button:focus-visible { outline: 2px solid INK; }
[class*="st-key-h_"] button > div, [class*="st-key-h_"] button > div > span,
[class*="st-key-h_"] [data-testid="stMarkdownContainer"] { width: 100%; justify-content: flex-start; }
[class*="st-key-hrow_"] [data-testid="stVerticalBlock"] { gap: 0; }
[class*="st-key-hrow_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; }
[class*="st-key-hrow_"] [data-testid="stColumn"]:first-child { flex: 1 1 auto; min-width: 0; width: auto; }
[class*="st-key-hrow_"] [data-testid="stColumn"]:last-child { flex: 0 0 2rem; min-width: 2rem; width: 2rem; }
[class*="st-key-h_"] button p { display: flex; align-items: baseline; gap: .3rem; width: 100%;
  margin: 0; font-size: .82rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
[class*="st-key-h_"] button p strong { order: -2; display: block; flex: 0 1 auto; min-width: 0; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; font-variation-settings: "wdth" 72; font-weight: 800;
  font-size: 1.12rem; }
[class*="st-key-h_"] button p::before { content: ""; order: -1; flex: 1; min-width: .25rem;
  border-bottom: 2px dotted currentColor; transform: translateY(-.3em); }
[class*="st-key-h_"] button p span { color: RED !important; background: none !important; border: 1.5px solid currentColor; padding: 0 .3rem;
  font-size: .62rem; font-weight: 800; letter-spacing: .12em; line-height: 1.5; }
[class*="st-key-h_"] [data-testid="stBaseButton-primary"],
[class*="st-key-h_"] [data-testid="stBaseButton-primary"]:hover { background: INK; color: YELLOW; }
[class*="st-key-h_"] button[data-testid="stBaseButton-primary"] p span { color: YELLOW !important; }
@media (max-width: 899px) {
  [class*="st-key-h_"] button p { flex-wrap: wrap; row-gap: .1rem; }
  [class*="st-key-h_"] button p strong { flex: 1 1 100%; text-align: left; }
  [class*="st-key-h_"] button p::before { display: none; }
}
[class*="st-key-x_"] button { opacity: .6; color: INK; }
[class*="st-key-x_"] button:hover:not(:disabled) { opacity: 1; color: RED; }
[class*="st-key-x_"] button:disabled { opacity: .15; }
.fbar { height: 2px; background: INK; margin: .15rem .45rem .4rem; }

/* search */
[data-testid="stMainBlockContainer"] { padding-top: 2.6rem; }
.st-key-q [data-testid="stTextInputRootElement"] { border: 2px solid INK; height: 3.1rem; background: #fff; }
.st-key-q input { font-size: 1.05rem; }
.st-key-q [data-testid="InputInstructions"] { display: none; }
.st-key-q input::placeholder { color: #6b6a64; opacity: 1; }
@media (min-width: 640px) { .st-key-q [data-testid="stTextInputRootElement"] { border-right: 0; } }
[data-testid="stDecoration"] { display: none; }
@media (max-width: 899px) { [data-testid="stMainBlockContainer"] { padding-top: 3.6rem; } }
.st-key-go button, .st-key-cancel button { height: 3.1rem; border: 2px solid INK; font-weight: 800;
  letter-spacing: .16em; text-transform: uppercase; }
.st-key-go button { background: INK; color: YELLOW; }
.st-key-go button:hover { background: #2b2b2b; color: YELLOW; border-color: INK; }
.st-key-cancel button { background: RED; color: #fff; border-color: RED; }
.st-key-cancel button:hover { background: #a82615; color: #fff; border-color: #a82615; }

/* running head */
.head { display: flex; align-items: flex-end; flex-wrap: wrap; gap: .4rem 1.2rem;
  border-bottom: 3px solid INK; padding: .6rem 0 .55rem; }
.head h1 { font-family: Archivo, sans-serif; font-variation-settings: "wdth" 62; font-weight: 900;
  font-size: clamp(2.8rem, 6vw, 5rem); line-height: .86; letter-spacing: -.01em; margin: 0; padding: 0;
  color: INK; overflow-wrap: anywhere; }
.head .meta { font-size: .85rem; padding-bottom: .35rem; color: #3b3a36; font-variant-numeric: tabular-nums; }
.guide { order: -1; flex-basis: 100%; text-align: right; margin-bottom: -.3rem; font-variation-settings: "wdth" 72; font-weight: 800;
  font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; }
.stamp { color: RED; border: 2px solid RED; font-weight: 800; letter-spacing: .14em; font-size: .7rem;
  padding: .12rem .45rem; margin-bottom: .45rem; }
.note { font-size: .9rem; margin: .6rem 0 0; color: #3b3a36; }

/* tabs */
[role="tablist"] { gap: 1.6rem; border-bottom: 1px solid INK; }
[data-testid="stTab"] { padding-bottom: .35rem; }
[data-testid="stTab"] p { font-weight: 700; font-size: .95rem; }
[data-testid="stTab"][aria-selected="true"] { box-shadow: inset 0 -4px INK; }

/* listings: the signature move */
.book { columns: 2 20rem; column-gap: 2.5rem; column-rule: 1px solid INK; padding-top: .3rem; }
.book section { break-inside: avoid-column; }
.letter { font-variation-settings: "wdth" 62; font-weight: 900; font-size: 1.9rem; line-height: 1;
  background: YELLOW; color: INK; display: inline-block; padding: .12rem .5rem .05rem; margin: 0 0 .25rem; }
.book section + section { margin-top: 1rem; }
.entry { break-inside: avoid; padding: .32rem 0; border-bottom: 1px solid #14141418; }
.line { display: flex; align-items: baseline; gap: .4rem; }
.line b { font-variation-settings: "wdth" 72; font-weight: 800; font-size: 1.12rem; white-space: nowrap; }
.line i { flex: 1; min-width: 1.5rem; border-bottom: 2px dotted INK; transform: translateY(-.3em); }
.line a { color: INK; text-decoration: none; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  max-width: 62%; font-size: .9rem; }
.line a:hover { text-decoration: underline; text-underline-offset: 3px; }
.line img { width: 22px; height: 22px; object-fit: cover; align-self: center; border: 1px solid INK; }
.sub { font-size: .8rem; color: #45433c; line-height: 1.35; margin-top: .1rem; }
.errs .entry .line i { border-bottom-style: dashed; opacity: .55; }
.errs .line span { font-size: .9rem; white-space: normal; }

/* AI analysis */
[data-testid="stTabs"] [data-testid="stMarkdownContainer"] h4,
[data-testid="stTabs"] [data-testid="stMarkdownContainer"] h5,
[data-testid="stTabs"] [data-testid="stMarkdownContainer"] h6 {
  font-variation-settings: "wdth" 72; font-weight: 800; border-bottom: 1px solid INK; padding-bottom: .15rem; }
[data-testid="stTabs"] [data-testid="stMarkdownContainer"] p { max-width: 75ch; }

/* empty state */
.empty { padding: 3rem 0 0; max-width: 46rem; }
.empty h2 { font-family: Archivo, sans-serif; font-variation-settings: "wdth" 62; font-weight: 900;
  font-size: clamp(3rem, 7vw, 5.5rem); line-height: .86; margin: 0 0 1rem; padding: 0; color: INK; }
.empty p { font-size: 1.05rem; max-width: 34rem; }

/* running */
.runner { display: flex; align-items: center; gap: 1rem; padding: .9rem 1.1rem; margin-top: 1rem;
  border: 2px solid INK; background: #fff; }
.runner-figure { position: relative; width: 48px; height: 40px; overflow: hidden; background: YELLOW; }
.runner-figure img { position: absolute; left: 9px; top: 3px;
  animation: runner-stride .42s cubic-bezier(.16, 1, .3, 1) infinite alternate; }
.runner-figure::after { content: ""; position: absolute; left: 0; right: 0; bottom: 3px; height: 2px;
  background: repeating-linear-gradient(90deg, INK 0 6px, transparent 6px 12px);
  animation: runner-ground .5s linear infinite; }
.runner-text { line-height: 1.3; }
.runner-text b { font-variation-settings: "wdth" 72; font-weight: 800; font-size: 1.15rem; }
.runner-text span { color: #45433c; font-size: .9rem; }
@keyframes runner-stride { from { transform: translateY(0) rotate(-3deg); }
                           to   { transform: translateY(-3px) rotate(4deg); } }
@keyframes runner-ground { to { background-position: -12px 0; } }
@media (prefers-reduced-motion: reduce) {
  .runner-figure img, .runner-figure::after { animation: none; }
}
</style>
"""
for _k, _v in (("INK", INK), ("YELLOW", YELLOW), ("RED", RED), ("PAGE", PAGE)):
    CSS = CSS.replace(_k, _v)
st.html(CSS)


# ── helpers ──────────────────────────────────────────────────────────────

def salias(func: str) -> tuple[bool, str]:
    """Run a helper from .salias_f (flaresolverr_up, llm_up) — one source of truth."""
    r = subprocess.run(["fish", "-c", f"source ./.salias_f; {func}"],
                       cwd=REPO, capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def ignore_ids() -> list[str]:
    f = REPO / ".maigret_ignore"
    if not f.exists():
        return []
    lines = (ln.strip() for ln in f.read_text().splitlines())
    return [ln for ln in lines if ln and not ln.startswith("#")]


def build_command(usernames: list[str], opts: dict, out_dir: Path) -> list[str]:
    cmd = [sys.executable, "-m", "maigret", *usernames,
           "--dns-resolver", "threaded", "-J", "simple", "-fo", str(out_dir),
           "--no-color", "--no-progressbar"]
    if opts["follow"]:
        for i in ignore_ids():
            cmd += ["--ignore-ids", i]
    else:
        cmd.append("--no-recursion")
    cmd += ["-a"] if opts["all_sites"] else ["--top-sites", str(opts["top_sites"])]
    if opts["cloudflare"]:
        cmd.append("--cloudflare-bypass")
    if opts["vpn"]:
        cmd += ["--proxy", VPN_PROXY]
    if opts["ai"]:
        cmd.append("--ai")
    return cmd


def read_meta(run_dir: Path) -> dict:
    f = run_dir / "options.json"
    try:
        return json.loads(f.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def write_meta(run_dir: Path, meta: dict) -> None:
    (run_dir / "options.json").write_text(json.dumps(meta, indent=2))


def fmt_time(stamp: str, out: str) -> str:
    try:
        return datetime.strptime(stamp, "%Y%m%d-%H%M%S").strftime(out)
    except (TypeError, ValueError):
        return ""


def start_search(usernames: list[str], opts: dict) -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = re.sub(r"[^A-Za-z0-9._-]", "_", usernames[0])
    RUNS.mkdir(parents=True, exist_ok=True)
    out_dir, n = RUNS / f"{slug}_{stamp}", 1
    while out_dir.exists():  # two searches in the same second
        n += 1
        out_dir = RUNS / f"{slug}_{stamp}-{n}"
    out_dir.mkdir()

    notes = []
    with st.status("Preparing…") as status:
        if opts["cloudflare"]:
            status.update(label="Starting FlareSolverr…")
            ok, msg = salias("flaresolverr_up")
            if not ok:
                opts["cloudflare"] = False
                notes.append(f"Cloudflare bypass skipped: {msg or 'FlareSolverr is not available.'}")
        if opts["ai"]:
            status.update(label="Starting the local model (llama.cpp)…")
            ok, msg = salias("llm_up")
            if not ok:
                notes.append(f"The local model is not available, so AI analysis may fail. {msg}")
        status.update(label="Starting search…", state="complete")

    cmd = build_command(usernames, opts, out_dir)
    log = open(out_dir / "log.txt", "w", encoding="utf-8")
    # Own session: survives Streamlit reruns, and Cancel can kill the whole group.
    proc = subprocess.Popen(cmd, cwd=REPO, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True)
    log.close()
    write_meta(out_dir, {"usernames": usernames, "options": opts, "started": stamp,
                         "command": cmd[1:], "notes": notes, "pid": proc.pid})
    st.session_state.job = {"proc": proc, "dir": str(out_dir)}
    st.session_state.selected = str(out_dir)


def finish_job(cancelled: bool = False) -> None:
    job = st.session_state.pop("job", None)
    if not job:
        return
    proc, run_dir = job["proc"], Path(job["dir"])
    if cancelled and proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
    meta = read_meta(run_dir)
    meta.pop("pid", None)
    meta["exit_code"] = proc.returncode
    meta["cancelled"] = cancelled
    write_meta(run_dir, meta)
    st.session_state.selected = str(run_dir)


def phase(log: str) -> str:
    if "Analysing the data with AI" in log:
        return "Writing the AI analysis"
    if "Generating report" in log or "Short text report" in log:
        return "Compiling the report"
    m = re.findall(r"Checking username (\S+) on", log)
    return f"Checking sites for {m[-1]}" if m else "Starting maigret"


def plain(text: str) -> str:
    """Some sites return bios as HTML; show text only."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def ai_markdown(text: str) -> str:
    """Model output uses single newlines between 'Field: value' lines and top-level
    headings; keep the lines apart and demote headings below the page title."""
    text = re.sub(r"^(#{1,3}) ", lambda m: "#" * (len(m.group(1)) + 3) + " ", text, flags=re.M)
    return re.sub(r"(?<=\S)\n(?!\n|\s*[-*] |#)", "  \n", text)


def load_accounts(run_dir: Path) -> list[dict]:
    rows = []
    for f in sorted(run_dir.glob("report_*_simple.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for site, entry in data.items():
            s = entry.get("status") or {}
            ids = s.get("ids") or {}
            rows.append({
                "Image": ids.get("image", ""),
                "Site": site,
                "Searched": s.get("username") or entry.get("username", ""),
                "Profile": s.get("url") or entry.get("url_user", ""),
                "Name": ids.get("fullname", ""),
                "Handle": ids.get("username", ""),
                "Location": ids.get("location") or ids.get("country", ""),
                "Bio": plain(ids.get("bio") or ids.get("description", "")),
                "Created": ids.get("created_at", ""),
            })
    return rows


def esc(text) -> str:
    return html.escape(str(text or ""), quote=True)


def md_escape(text: str) -> str:
    """Usernames go into button labels, which Streamlit renders as markdown."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|~<>:$])", r"\\\1", text)


def short_url(url: str) -> str:
    return re.sub(r"^https?://(www\.)?", "", url or "").rstrip("/")


def listings_html(rows: list[dict], show_searched: bool) -> str:
    """Accounts as directory listings: Site …… profile, grouped under A–Z blocks."""
    groups: dict[str, list[str]] = {}
    for r in sorted(rows, key=lambda r: r["Site"].lower()):
        first = r["Site"][:1].upper()
        letter = first if first.isalpha() else "#"
        url = r["Profile"] if r["Profile"].startswith(("http://", "https://")) else ""
        link = (f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(short_url(url))}</a>'
                if url else "")
        img = r["Image"] if r["Image"].startswith("https://") else ""
        avatar = f'<img src="{esc(img)}" alt="" loading="lazy">' if img else ""
        sub = [r["Name"], r["Location"], r["Created"] and f"since {r['Created'][:10]}"]
        if show_searched:
            sub.insert(0, f"for {r['Searched']}")
        sub_line = " · ".join(esc(x) for x in sub if x)
        groups.setdefault(letter, []).append(
            f'<div class="entry"><div class="line"><b>{esc(r["Site"])}</b><i></i>{link}{avatar}</div>'
            + (f'<div class="sub">{sub_line}</div>' if sub_line else "") + "</div>")
    body = "".join(f'<section><div class="letter">{k}</div>{"".join(v)}</section>'
                   for k, v in sorted(groups.items()))
    return f'<div class="book">{body}</div>'


def errors_html(errs: list[str]) -> str:
    rows = []
    for e in errs:
        head, _, rest = e.partition(":")
        if not rest:
            head, rest = e, ""
        rows.append(f'<div class="entry"><div class="line"><b>{esc(head.strip())}</b><i></i>'
                    f'<span>{esc(rest.strip())}</span></div></div>')
    return f'<div class="book errs"><section>{"".join(rows)}</section></div>'


def pid_alive(pid) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
    except (OSError, ValueError):
        return False
    cmdline = Path(f"/proc/{pid}/cmdline")
    return cmdline.exists() and b"maigret" in cmdline.read_bytes()


def run_state(run_dir: Path, meta: dict) -> str:
    job = st.session_state.get("job")
    if job and job["dir"] == str(run_dir):
        return "running"
    if meta.get("cancelled"):
        return "cancelled"
    if "exit_code" not in meta:
        # Started from another browser tab and still going?
        return "running elsewhere" if pid_alive(meta.get("pid")) else "unfinished"
    return "failed" if meta["exit_code"] else "done"


def delete_run(run_dir: Path) -> None:
    """Move a run to reports/ui/.trash (recoverable), never rm."""
    if run_dir.parent != RUNS:
        return
    TRASH.mkdir(exist_ok=True)
    shutil.move(str(run_dir), str(TRASH / run_dir.name))
    if st.session_state.get("selected") == str(run_dir):
        st.session_state.pop("selected")


# ── live progress (re-runs itself every second while a search is active) ──

@st.fragment(run_every=1.0)
def progress_panel() -> None:
    job = st.session_state.get("job")
    if not job:
        return
    proc, run_dir = job["proc"], Path(job["dir"])
    if proc.poll() is not None:
        finish_job()
        st.rerun(scope="app")
    log = (run_dir / "log.txt").read_text(encoding="utf-8", errors="replace")
    users = " · ".join(read_meta(run_dir).get("usernames", []))
    st.html(f'<div class="runner"><div class="runner-figure">{RUNNER_IMG}</div>'
            f'<div class="runner-text"><b>Searching {esc(users)}</b><br>'
            f'<span>{esc(phase(log))}…</span></div></div>')
    tail = "\n".join(log.splitlines()[-LOG_TAIL:])
    st.code(tail or "Waiting for output…", language=None, height=260, wrap_lines=True)


# ── results ──────────────────────────────────────────────────────────────

def show_run(run_dir: Path) -> None:
    meta = read_meta(run_dir)
    state = run_state(run_dir, meta)
    opts = meta.get("options", {})
    users = meta.get("usernames") or [run_dir.name.rsplit("_", 1)[0]]
    rows = [] if state == "running" else load_accounts(run_dir)

    flags = [label for key, label in (("follow", "follow usernames"), ("cloudflare", "Cloudflare bypass"),
                                       ("vpn", "VPN"), ("ai", "AI analysis")) if opts.get(key)]
    sites = "all sites" if opts.get("all_sites") else f"top {opts.get('top_sites', '?')} sites"
    started = fmt_time(meta.get("started"), "%a %d %b %Y, %H:%M")
    found = [] if state == "running" else [f"{len(rows)} account{'s' * (len(rows) != 1)}"]
    stamp, note = {
        "running elsewhere": ("RUNNING", "Still running in another browser tab."),
        "cancelled": ("CANCELLED", "Cancelled before it finished; the listings may be incomplete."),
        "unfinished": ("UNFINISHED", "This search stopped before it finished; the listings may be incomplete."),
        "failed": ("FAILED", f"maigret exited with code {meta.get('exit_code')}. The Log tab has the details."),
    }.get(state, ("", ""))
    sites_sorted = sorted((r["Site"] for r in rows), key=str.lower)
    guide = (f'<div class="guide">{esc(sites_sorted[0])} – {esc(sites_sorted[-1])}</div>'
             if len(sites_sorted) > 1 else "")
    st.html(f'<div class="head">{guide}<h1>{esc(" · ".join(users))}</h1>'
            + (f'<span class="stamp">{stamp}</span>' if stamp else "")
            + f'<div class="meta">{esc(" · ".join([started, sites, *flags, *found]))}</div></div>'
            + (f'<p class="note">{esc(note)}</p>' if note else ""))

    if state == "running":
        progress_panel()
        return
    for n in meta.get("notes", []):
        st.warning(n, icon=":material/info:")

    ai = sorted(run_dir.glob("report_*_ai.md"))
    log_f = run_dir / "log.txt"
    log = log_f.read_text(encoding="utf-8", errors="replace") if log_f.exists() else ""
    errs = [ln[4:] for ln in log.splitlines()
            if ln.startswith("[!]") and "full list of sites" not in ln]
    show_searched = len({r["Searched"] for r in rows}) > 1

    tabs = st.tabs([f"Listings ({len(rows)})", "Table", "AI analysis", f"Errors ({len(errs)})", "Log"])
    with tabs[0]:
        if not rows:
            st.html('<p class="note">No accounts listed for this username.</p>')
        else:
            st.html(listings_html(rows, show_searched))
    with tabs[1]:
        if not rows:
            st.html('<p class="note">No accounts listed for this username.</p>')
        else:
            df = pd.DataFrame(rows)
            if not show_searched:
                df = df.drop(columns=["Searched"])
            st.dataframe(
                df, hide_index=True, width="stretch",
                column_config={
                    "Image": st.column_config.ImageColumn("", width="small"),
                    "Profile": st.column_config.LinkColumn("Profile"),
                    "Bio": st.column_config.TextColumn("Bio", width="large"),
                },
            )
    with tabs[2]:
        if ai:
            st.markdown(ai_markdown(ai[0].read_text(encoding="utf-8")))
        elif opts.get("ai"):
            st.html('<p class="note">AI analysis was on but produced nothing. The Log tab shows why.</p>')
        else:
            st.html('<p class="note">AI analysis was off for this search. '
                    'Tick Local AI analysis in the sidebar before searching.</p>')
    with tabs[3]:
        if errs:
            st.html(errors_html(errs))
        else:
            st.html('<p class="note">No sites reported errors for this search.</p>')
    with tabs[4]:
        st.code(log or "(no log)", language=None, wrap_lines=True)


# ── sidebar: options + history ───────────────────────────────────────────

running = "job" in st.session_state

with st.sidebar:
    st.html('<div class="brand">maigret<span>LOOK UP A USERNAME</span></div>'
            '<div class="label">OPTIONS</div>')
    if "opt_ai" not in st.session_state:  # first run of this browser session: restore saved options
        try:
            saved = json.loads(PREFS.read_text())
        except (OSError, json.JSONDecodeError):
            saved = {}
        for k, v in DEFAULT_PREFS.items():
            st.session_state[f"opt_{k}"] = type(v)(saved.get(k, v))
    for k in DEFAULT_PREFS:  # keep hidden widgets' values (Top sites under "All sites") alive
        st.session_state[f"opt_{k}"] = st.session_state[f"opt_{k}"]
    opts = {
        "follow": st.checkbox("Follow found usernames", disabled=running, key="opt_follow",
                              help="Also search usernames found on profiles; skips IDs in .maigret_ignore"),
        "all_sites": st.checkbox("All sites (slow)", disabled=running, key="opt_all_sites"),
        "top_sites": st.session_state.opt_top_sites,
        "cloudflare": st.checkbox("Cloudflare bypass", disabled=running, key="opt_cloudflare",
                                  help="Uses FlareSolverr and starts it if needed"),
        "vpn": st.checkbox("Through VPN Revolver", disabled=running, key="opt_vpn", help=VPN_PROXY),
        "ai": st.checkbox("Local AI analysis", disabled=running, key="opt_ai",
                          help="llama.cpp via :8892; applies its preset if needed"),
    }
    if not opts["all_sites"]:
        opts["top_sites"] = st.number_input("Top sites", 50, 5000, step=50, disabled=running,
                                            key="opt_top_sites")
    prefs = {k: st.session_state[f"opt_{k}"] for k in DEFAULT_PREFS}
    if st.session_state.get("_saved_prefs") != prefs:
        PREFS.parent.mkdir(parents=True, exist_ok=True)
        PREFS.write_text(json.dumps(prefs, indent=2))
        st.session_state._saved_prefs = prefs

    st.html('<div class="label">HISTORY</div>')
    runs = sorted((p for p in RUNS.iterdir() if p.is_dir() and not p.name.startswith(".")),
                  key=lambda p: read_meta(p).get("started") or p.name.rsplit("_", 1)[-1],
                  reverse=True) if RUNS.exists() else []
    if not runs:
        st.html('<p class="hint">Your searches will be listed here.</p>')
    entries = []
    for r in runs:
        m = read_meta(r)
        state = run_state(r, m)
        n_found = None if state != "done" else len(load_accounts(r))
        entries.append((r, m, state, n_found))
    most = max([n for *_, n in entries if n] or [1])
    with st.container(key="history", gap=None):
        for r, m, state, n_found in entries:
            users = " ".join(m.get("usernames") or [r.name.rsplit("_", 1)[0]])
            stamp = {"running": "RUNNING", "running elsewhere": "RUNNING", "cancelled": "CANCELLED",
                     "unfinished": "UNFINISHED", "failed": "FAILED"}.get(state)
            started = m.get("started") or ""
            today = started.startswith(datetime.now().strftime("%Y%m%d"))
            when = fmt_time(started, "%H:%M" if today else "%b %d")
            detail = f":red[{stamp}] {when}" if stamp else f"{n_found} found · {when}"
            with st.container(key=f"hrow_{r.name}", gap=None):
                c1, c2 = st.columns([9, 1], gap=None, vertical_alignment="center")
                if c1.button(f"**{md_escape(users)}** {detail}", key=f"h_{r.name}", width="stretch",
                             type="primary" if st.session_state.get("selected") == str(r) else "secondary"):
                    st.session_state.selected = str(r)
                    st.rerun()
                if c2.button("", key=f"x_{r.name}", icon=":material/close:", type="tertiary",
                             help="Delete this search (moved to reports/ui/.trash)",
                             disabled=state.startswith("running")):
                    delete_run(r)
                    st.rerun()
                if n_found:
                    c1.html(f'<div class="fbar" style="width:{max(4, round(100 * n_found / most))}%"></div>')


# ── main: search + selected result ───────────────────────────────────────

with st.form("search", border=False):
    c1, c2 = st.columns([5, 1], gap=None)
    query = c1.text_input("Username", placeholder="Username or handle",
                          label_visibility="collapsed", disabled=running, key="q")
    # The Search button becomes Cancel while a search runs, and flips back when it ends.
    if running:
        go = False
        cancel = c2.form_submit_button("Cancel", key="cancel", icon=":material/stop_circle:", width="stretch")
    else:
        cancel = False
        go = c2.form_submit_button("Search", key="go", type="primary", width="stretch")

if cancel:
    finish_job(cancelled=True)
    st.rerun()
if go:
    users = query.split()
    if not users:
        st.html('<p class="note">Type a username or handle first.</p>')
    else:
        start_search(users, dict(opts))
        st.rerun()

selected = st.session_state.get("selected")
if selected and Path(selected).is_dir():
    show_run(Path(selected))
else:
    st.html('<div class="empty"><h2>Look someone up.</h2>'
            '<p>Type a username or handle above and press Search. Separate several with spaces. '
            'Every search is kept in the yellow column on the left; open one to read its listings again.</p></div>')
