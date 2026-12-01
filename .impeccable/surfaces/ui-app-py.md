---
version: 1
slug: "ui-app-py"
primary_target: "ui/app.py"
related_targets: []
---

# Surface: maigret Streamlit UI (ui/app.py)

Mode: Operate. Single screen: sidebar (options, history) and main area (search, open run with tabs).
Audience/job: the owner researching another person's handle; start a search, leave it running, read which accounts exist and the local AI summary.
Constraints: Streamlit 1.67 only (theme in .streamlit/config.toml + injected CSS + st.html listings; no inline SVG via st.html). Keep every existing behavior: detached search, Search/Cancel flip, ✕ delete to trash, running indicator, tabs.
Quality bar: Hostlore (~/work/divergent-projects/hostlore) — committed shell colour, confident type, finished details.

## Direction contract

THESIS: Looking someone up the way everyone once did, in the book. Refuses the dark hacker console and the grey SaaS dashboard.
OWN-WORLD: Directory yellow (#f5c400) owns the whole sidebar; ink #141414; neutral page grey #f3f2ee with white input/data surfaces; one red #c8321f for state stamps only. Archivo at condensed widths (62–75) for brand, running head and listing names; Archivo normal width for body. Hairline ink rules, square corners, dotted leaders.
STORY: The user sees the handle as a running head, reads accounts as directory listings (site …… profile), opens AI analysis for the summary, and returns to any past search from the yellow history column.
FIRST VIEWPORT: Left 360px yellow sidebar: "maigret" condensed black wordmark over a 3px ink rule, OPTIONS checkboxes, HISTORY listings with dot leaders, found count, red stamps for UNFINISHED/CANCELLED, a hairline bar sized to found count, isolated ✕. Main: full-width search field with black SEARCH button (flips to red CANCEL while running), handle as ~76px condensed running head over a 3px rule with run meta, tabs Listings · Table · AI analysis · Errors · Log, listings in two columns under yellow A–Z letter blocks.
FORM: Telephone directory (white/yellow pages); position 5 of 7 on my ordered list; seed:ab12e7d5a4e9b7da. Signature move: accounts as dot-leader directory listings under A–Z letter blocks. Raises: isolated ✕ (dev console), stamped states (ticket wallet), three-value hairline discipline (centre rail), found-count bar (labanotation), solid vs dashed rule for found vs blocked (emission rail), open run owns the main area (video feed).
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
