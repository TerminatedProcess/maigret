"""Streamlit front end for maigret: search, run options, clickable history.

Each search runs maigret as a subprocess and is stored in its own folder
under reports/ui/<user>_<timestamp>/ (options.json, log.txt, maigret's
*_simple.json reports and, with AI on, *_ai.md). Start with the `ui` salias.
"""

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

REPO = Path(__file__).resolve().parent.parent
RUNS = REPO / "reports" / "ui"
VPN_PROXY = "socks5://10.200.0.2:1080"
LOG_TAIL = 60

st.set_page_config(page_title="maigret", page_icon="🔎", layout="wide")


# ── helpers ──────────────────────────────────────────────────────────────

def salias(func: str) -> tuple[bool, str]:
    """Run a helper from .salias_f (flaresolverr_up, llm_up) — one source of truth."""
    r = subprocess.run(
        ["fish", "-c", f"source ./.salias_f; {func}"],
        cwd=REPO, capture_output=True, text=True,
    )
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
    if opts["all_sites"]:
        cmd.append("-a")
    else:
        cmd += ["--top-sites", str(opts["top_sites"])]
    if opts["cloudflare"]:
        cmd.append("--cloudflare-bypass")
    if opts["vpn"]:
        cmd += ["--proxy", VPN_PROXY]
    if opts["ai"]:
        cmd.append("--ai")
    return cmd


def run_search(usernames: list[str], opts: dict) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = re.sub(r"[^A-Za-z0-9._-]", "_", usernames[0])
    out_dir = RUNS / f"{slug}_{stamp}"
    out_dir.mkdir(parents=True)

    status = st.status(f"Searching {' '.join(usernames)}…", expanded=True)
    notes = []
    if opts["cloudflare"]:
        status.write("Checking FlareSolverr…")
        ok, msg = salias("flaresolverr_up")
        if not ok:
            opts["cloudflare"] = False
            notes.append(f"Cloudflare bypass skipped: {msg or 'FlareSolverr not available'}")
    if opts["ai"]:
        status.write("Checking local LLM (llama.cpp)…")
        ok, msg = salias("llm_up")
        if not ok:
            notes.append(f"Local LLM not available — AI analysis may fail: {msg}")
    for n in notes:
        status.warning(n)

    cmd = build_command(usernames, opts, out_dir)
    meta = {"usernames": usernames, "options": opts, "started": stamp,
            "command": cmd[1:], "notes": notes}
    (out_dir / "options.json").write_text(json.dumps(meta, indent=2))

    box = status.empty()
    lines: list[str] = []
    with open(out_dir / "log.txt", "w", encoding="utf-8") as log:
        proc = subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
        for line in proc.stdout:
            log.write(line)
            lines.append(line.rstrip())
            box.code("\n".join(lines[-LOG_TAIL:]), language=None)
        proc.wait()
    meta["exit_code"] = proc.returncode
    (out_dir / "options.json").write_text(json.dumps(meta, indent=2))
    status.update(label="Done" if proc.returncode == 0 else f"maigret exited with {proc.returncode}",
                  state="complete" if proc.returncode == 0 else "error", expanded=False)
    return out_dir


def load_accounts(run_dir: Path) -> list[dict]:
    rows = []
    for f in sorted(run_dir.glob("report_*_simple.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        for site, entry in data.items():
            st_ = entry.get("status") or {}
            ids = st_.get("ids") or {}
            rows.append({
                "Image": ids.get("image", ""),
                "Site": site,
                "Searched": st_.get("username") or entry.get("username", ""),
                "Profile": st_.get("url") or entry.get("url_user", ""),
                "Name": ids.get("fullname", ""),
                "Handle": ids.get("username", ""),
                "Location": ids.get("location") or ids.get("country", ""),
                "Bio": ids.get("bio") or ids.get("description", ""),
                "Created": ids.get("created_at", ""),
            })
    return rows


def run_summary(run_dir: Path) -> dict:
    meta_f = run_dir / "options.json"
    meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
    meta.setdefault("usernames", [run_dir.name.rsplit("_", 1)[0]])
    meta["count"] = len(load_accounts(run_dir))
    return meta


def show_run(run_dir: Path) -> None:
    meta = run_summary(run_dir)
    opts = meta.get("options", {})
    started = meta.get("started", "")
    try:
        started = datetime.strptime(started, "%Y%m%d-%H%M%S").strftime("%Y-%m-%d %H:%M")
    except ValueError:
        pass
    st.header(" · ".join(meta["usernames"]))
    flags = [k for k in ("follow", "cloudflare", "vpn", "ai") if opts.get(k)]
    sites = "all sites" if opts.get("all_sites") else f"top {opts.get('top_sites', '?')} sites"
    st.caption(f"{started} · {sites} · options: {', '.join(flags) or 'none'} · "
               f"{meta['count']} accounts")
    for n in meta.get("notes", []):
        st.warning(n)

    ai = sorted(run_dir.glob("report_*_ai.md"))
    tabs = st.tabs(["Accounts", "AI analysis", "Errors", "Log"])

    with tabs[0]:
        rows = load_accounts(run_dir)
        if not rows:
            st.info("No accounts found.")
        else:
            df = pd.DataFrame(rows)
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
            st.markdown(ai[0].read_text(encoding="utf-8"))
        elif opts.get("ai"):
            st.warning("AI analysis was requested but produced nothing — see the Log tab.")
        else:
            st.info("AI analysis was off for this search.")

    log_f = run_dir / "log.txt"
    log = log_f.read_text(encoding="utf-8", errors="replace") if log_f.exists() else ""
    with tabs[2]:
        errs = [ln for ln in log.splitlines()
                if ln.startswith("[!]") and "full list of sites" not in ln]
        if errs:
            for e in errs:
                st.write("⚠ " + e[4:])
        else:
            st.write("No error summary.")
    with tabs[3]:
        st.code(log or "(no log)", language=None)


# ── sidebar: options + history ───────────────────────────────────────────

with st.sidebar:
    st.subheader("Options")
    opts = {
        "follow": st.checkbox("Follow found usernames", help="runall: recursive search, skips IDs in .maigret_ignore"),
        "all_sites": st.checkbox("All sites (slow)"),
        "top_sites": 500,
        "cloudflare": st.checkbox("Cloudflare bypass", help="Uses FlareSolverr; starts it if needed"),
        "vpn": st.checkbox("Through VPN Revolver", help=VPN_PROXY),
        "ai": st.checkbox("Local AI analysis", value=True, help="llama.cpp via :8892; starts the preset if needed"),
    }
    if not opts["all_sites"]:
        opts["top_sites"] = st.number_input("Top sites", 50, 5000, 500, step=50)

    st.subheader("History")
    runs = sorted((p for p in RUNS.glob("*_*") if p.is_dir()), reverse=True) if RUNS.exists() else []
    if not runs:
        st.caption("No searches yet.")
    for r in runs:
        m = run_summary(r)
        try:
            when = datetime.strptime(m.get("started", ""), "%Y%m%d-%H%M%S").strftime("%m-%d %H:%M")
        except ValueError:
            when = ""
        label = f"{' '.join(m['usernames'])} · {m['count']} · {when}"
        if st.button(label, key=f"h_{r.name}", width="stretch",
                     type="primary" if st.session_state.get("selected") == str(r) else "secondary"):
            st.session_state.selected = str(r)
            st.rerun()


# ── main: search + selected result ───────────────────────────────────────

with st.form("search", border=False):
    c1, c2 = st.columns([5, 1])
    query = c1.text_input("Username", placeholder="handle (several: space-separated)",
                          label_visibility="collapsed")
    go = c2.form_submit_button("Search", type="primary", width="stretch")

if go:
    users = query.split()
    if not users:
        st.warning("Enter a username.")
    else:
        st.session_state.selected = str(run_search(users, dict(opts)))
        st.rerun()

if st.session_state.get("selected") and Path(st.session_state.selected).is_dir():
    show_run(Path(st.session_state.selected))
else:
    st.info("Search for a username, or pick a past search from History.")
