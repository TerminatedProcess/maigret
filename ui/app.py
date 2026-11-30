"""Streamlit front end for maigret: search, run options, clickable history.

Each search runs maigret as a detached subprocess and is stored in its own
folder under reports/ui/<user>_<timestamp>/ (options.json, log.txt, maigret's
*_simple.json reports and, with AI on, *_ai.md). Because the process is
detached, clicking around the UI never interrupts a search; Cancel stops it.
Deleting a history entry moves its folder to reports/ui/.trash/.
Start with the `ui` salias.
"""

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

st.set_page_config(page_title="maigret", page_icon=":material/person_search:", layout="wide")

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
    f"<path fill='%238fb1ff' d='{RUNNER_PATH}'/></svg>\">"
)

st.html("""
<style>
::selection { background: #3a6bd655; color: #fff; }
* { scrollbar-color: #2c343e transparent; scrollbar-width: thin; }
[data-testid="stSidebar"] { min-width: 340px; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] > div,
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] > div { justify-content: flex-start; text-align: left; }
[data-testid="stSidebar"] h3 { font-size: .8rem; letter-spacing: .06em; text-transform: uppercase;
  color: #9aa4b2; margin: 1.2rem 0 .3rem; }
.runner { display: flex; align-items: center; gap: .9rem; padding: .9rem 1.1rem;
  border: 1px solid #262d36; border-radius: .5rem; background: #151a21; }
.runner-figure { position: relative; width: 44px; height: 34px; color: #8fb1ff; overflow: hidden; }
.runner-figure img { position: absolute; left: 7px; top: 0;
  animation: runner-stride .42s cubic-bezier(.16, 1, .3, 1) infinite alternate; }
.runner-figure::after { content: ""; position: absolute; left: 0; right: 0; bottom: 1px; height: 2px;
  background: repeating-linear-gradient(90deg, #3a6bd6 0 6px, transparent 6px 12px);
  animation: runner-ground .5s linear infinite; }
.runner-text { line-height: 1.35; }
.runner-text b { font-weight: 600; }
.runner-text span { color: #9aa4b2; font-size: .9rem; }
@keyframes runner-stride { from { transform: translateY(0) rotate(-3deg); }
                           to   { transform: translateY(-3px) rotate(4deg); } }
@keyframes runner-ground { to { background-position: -12px 0; } }
@media (prefers-reduced-motion: reduce) {
  .runner-figure img, .runner-figure::after { animation: none; }
}
</style>
""")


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
            f'<div class="runner-text"><b>Searching {users}</b><br>'
            f'<span>{phase(log)}…</span></div></div>')
    tail = "\n".join(log.splitlines()[-LOG_TAIL:])
    st.code(tail or "Waiting for output…", language=None, height=260)


# ── results ──────────────────────────────────────────────────────────────

def show_run(run_dir: Path) -> None:
    meta = read_meta(run_dir)
    state = run_state(run_dir, meta)
    opts = meta.get("options", {})
    users = meta.get("usernames") or [run_dir.name.rsplit("_", 1)[0]]
    st.title(" · ".join(users))

    flags = [label for key, label in (("follow", "follow usernames"), ("cloudflare", "Cloudflare bypass"),
                                       ("vpn", "VPN"), ("ai", "AI analysis")) if opts.get(key)]
    sites = "all sites" if opts.get("all_sites") else f"top {opts.get('top_sites', '?')} sites"
    st.caption(" · ".join([fmt_time(meta.get("started"), "%Y-%m-%d %H:%M"), sites, *flags]))

    if state == "running":
        progress_panel()
        return
    if state == "running elsewhere":
        st.info("This search is still running in another browser tab.", icon=":material/directions_run:")
    elif state == "cancelled":
        st.warning("This search was cancelled; results may be incomplete.", icon=":material/cancel:")
    elif state == "unfinished":
        st.warning("This search did not finish; results may be incomplete.", icon=":material/hourglass_disabled:")
    elif state == "failed":
        st.error(f"maigret exited with code {meta['exit_code']}. See the Log tab.", icon=":material/error:")
    for n in meta.get("notes", []):
        st.warning(n, icon=":material/info:")

    rows = load_accounts(run_dir)
    ai = sorted(run_dir.glob("report_*_ai.md"))
    log_f = run_dir / "log.txt"
    log = log_f.read_text(encoding="utf-8", errors="replace") if log_f.exists() else ""
    errs = [ln[4:] for ln in log.splitlines()
            if ln.startswith("[!]") and "full list of sites" not in ln]

    tabs = st.tabs([f"Accounts ({len(rows)})", "AI analysis", f"Errors ({len(errs)})", "Log"])
    with tabs[0]:
        if not rows:
            st.info("No accounts found for this username.", icon=":material/search_off:")
        else:
            show_searched = len({r["Searched"] for r in rows}) > 1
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
    with tabs[1]:
        if ai:
            st.markdown(ai_markdown(ai[0].read_text(encoding="utf-8")))
        elif opts.get("ai"):
            st.warning("AI analysis was on but produced nothing. Check the Log tab.", icon=":material/error:")
        else:
            st.info("AI analysis was off for this search. Turn on Local AI analysis in the sidebar.",
                    icon=":material/psychology:")
    with tabs[2]:
        if errs:
            st.markdown("\n".join(f"- {e}" for e in errs))
        else:
            st.write("No error summary for this search.")
    with tabs[3]:
        st.code(log or "(no log)", language=None)


# ── sidebar: options + history ───────────────────────────────────────────

running = "job" in st.session_state

with st.sidebar:
    st.subheader("Options")
    opts = {
        "follow": st.checkbox("Follow found usernames", disabled=running,
                              help="Also search usernames found on profiles; skips IDs in .maigret_ignore"),
        "all_sites": st.checkbox("All sites (slow)", disabled=running),
        "top_sites": 500,
        "cloudflare": st.checkbox("Cloudflare bypass", disabled=running,
                                  help="Uses FlareSolverr and starts it if needed"),
        "vpn": st.checkbox("Through VPN Revolver", disabled=running, help=VPN_PROXY),
        "ai": st.checkbox("Local AI analysis", value=True, disabled=running,
                          help="llama.cpp via :8892; applies its preset if needed"),
    }
    if not opts["all_sites"]:
        opts["top_sites"] = st.number_input("Top sites", 50, 5000, 500, step=50, disabled=running)

    st.subheader("History")
    runs = sorted((p for p in RUNS.iterdir() if p.is_dir() and not p.name.startswith(".")),
                  key=lambda p: read_meta(p).get("started") or p.name.rsplit("_", 1)[-1],
                  reverse=True) if RUNS.exists() else []
    if not runs:
        st.caption("Your searches will be listed here.")
    for r in runs:
        m = read_meta(r)
        state = run_state(r, m)
        users = " ".join(m.get("usernames") or [r.name.rsplit("_", 1)[0]])
        detail = {"running": "running…", "running elsewhere": "running in another tab",
                  "cancelled": "cancelled", "unfinished": "unfinished",
                  "failed": "failed"}.get(state, f"{len(load_accounts(r))} found")
        started = m.get("started") or ""
        today = started.startswith(datetime.now().strftime("%Y%m%d"))
        label = f"{users} · {detail} · {fmt_time(started, '%H:%M' if today else '%b %d')}"
        c1, c2 = st.columns([7, 1], gap="small", vertical_alignment="center")
        if c1.button(label, key=f"h_{r.name}", width="stretch",
                     type="primary" if st.session_state.get("selected") == str(r) else "secondary"):
            st.session_state.selected = str(r)
            st.rerun()
        if c2.button("", key=f"x_{r.name}", icon=":material/close:", type="tertiary",
                     help="Delete this search (moved to reports/ui/.trash)", disabled=state.startswith("running")):
            delete_run(r)
            st.rerun()


# ── main: search + selected result ───────────────────────────────────────

with st.form("search", border=False):
    c1, c2 = st.columns([5, 1])
    query = c1.text_input("Username", placeholder="Username or handle (separate several with spaces)",
                          label_visibility="collapsed", disabled=running)
    # The Search button becomes Cancel while a search runs, and flips back when it ends.
    if running:
        go = False
        cancel = c2.form_submit_button("Cancel", icon=":material/stop_circle:", width="stretch")
    else:
        cancel = False
        go = c2.form_submit_button("Search", type="primary", icon=":material/search:",
                                   width="stretch")

if cancel:
    finish_job(cancelled=True)
    st.rerun()
if go:
    users = query.split()
    if not users:
        st.warning("Enter a username to search.", icon=":material/edit:")
    else:
        start_search(users, dict(opts))
        st.rerun()

selected = st.session_state.get("selected")
if selected and Path(selected).is_dir():
    show_run(Path(selected))
else:
    st.info("Enter a username above to search. Past searches appear under History in the sidebar.",
            icon=":material/person_search:")
