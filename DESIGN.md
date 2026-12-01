---
name: maigret
description: Look up a username the way everyone once did, in the book.
colors:
  directory-ink: "#141414"
  directory-yellow: "#f5c400"
  stamp-red: "#c8321f"
  stamp-red-deep: "#a82615"
  ink-hover: "#2b2b2b"
  page-grey: "#f3f2ee"
  data-white: "#ffffff"
  meta-grey: "#3b3a36"
  sub-grey: "#45433c"
  hint-on-yellow: "#3d3a2a"
  placeholder-grey: "#6b6a64"
typography:
  display:
    fontFamily: "Archivo, sans-serif"
    fontSize: "clamp(2.8rem, 6vw, 5rem)"
    fontWeight: 900
    lineHeight: 0.86
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 62"
  display-empty:
    fontFamily: "Archivo, sans-serif"
    fontSize: "clamp(3rem, 7vw, 5.5rem)"
    fontWeight: 900
    lineHeight: 0.86
    fontVariation: "'wdth' 62"
  wordmark:
    fontFamily: "Archivo, sans-serif"
    fontSize: "3.1rem"
    fontWeight: 900
    lineHeight: 0.86
    fontVariation: "'wdth' 62"
  lead:
    fontFamily: "Archivo, sans-serif"
    fontSize: "1.05rem"
    fontWeight: 400
  body-small:
    fontFamily: "Archivo, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 400
  meta:
    fontFamily: "Archivo, sans-serif"
    fontSize: "0.85rem"
    fontWeight: 400
  stamp:
    fontFamily: "Archivo, sans-serif"
    fontSize: "0.62rem"
    fontWeight: 800
    letterSpacing: "0.12em"
  headline:
    fontFamily: "Archivo, sans-serif"
    fontSize: "1.9rem"
    fontWeight: 900
    lineHeight: 1
    fontVariation: "'wdth' 62"
  title:
    fontFamily: "Archivo, sans-serif"
    fontSize: "1.12rem"
    fontWeight: 800
    fontVariation: "'wdth' 72"
  body:
    fontFamily: "Archivo, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    fontVariation: "'wdth' 100"
  caption:
    fontFamily: "Archivo, sans-serif"
    fontSize: "0.8rem"
    fontWeight: 400
    lineHeight: 1.35
  label:
    fontFamily: "Archivo, sans-serif"
    fontSize: "0.7rem"
    fontWeight: 800
    letterSpacing: "0.2em"
rounded:
  none: "0px"
spacing:
  leader: "0.4rem"
  row: "0.45rem"
  block: "1rem"
  gutter: "2.5rem"
components:
  button-search:
    backgroundColor: "{colors.directory-ink}"
    textColor: "{colors.directory-yellow}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    height: "3.1rem"
  button-search-hover:
    backgroundColor: "{colors.ink-hover}"
    textColor: "{colors.directory-yellow}"
  button-cancel:
    backgroundColor: "{colors.stamp-red}"
    textColor: "{colors.data-white}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    height: "3.1rem"
  button-cancel-hover:
    backgroundColor: "{colors.stamp-red-deep}"
    textColor: "{colors.data-white}"
  input-search:
    backgroundColor: "{colors.data-white}"
    textColor: "{colors.directory-ink}"
    rounded: "{rounded.none}"
    height: "3.1rem"
  history-row:
    backgroundColor: "{colors.directory-yellow}"
    textColor: "{colors.directory-ink}"
    typography: "{typography.title}"
    rounded: "{rounded.none}"
    padding: "0.5rem 0.45rem"
  history-row-selected:
    backgroundColor: "{colors.directory-ink}"
    textColor: "{colors.directory-yellow}"
  stamp:
    textColor: "{colors.stamp-red}"
    typography: "{typography.label}"
    rounded: "{rounded.none}"
    padding: "0.12rem 0.45rem"
  letter-block:
    backgroundColor: "{colors.directory-yellow}"
    textColor: "{colors.directory-ink}"
    typography: "{typography.headline}"
    rounded: "{rounded.none}"
    padding: "0.12rem 0.5rem 0.05rem"
  listing-entry:
    textColor: "{colors.directory-ink}"
    typography: "{typography.title}"
    padding: "0.32rem 0"
  runner-card:
    backgroundColor: "{colors.data-white}"
    textColor: "{colors.directory-ink}"
    rounded: "{rounded.none}"
    padding: "0.9rem 1.1rem"
---

# Design System: maigret

## Overview

**Creative North Star: "The Telephone Directory"**

Looking someone up the way everyone once did, in the book. The screen is a page of a white/yellow-pages directory: a yellow edge band (the sidebar) holds the brand and the history of past look-ups, and the main area is the open page, with the handle set as a condensed running head and every account found set as a directory listing, name, dot leader, number (here: profile link), under yellow A–Z letter blocks. It refuses both the dark hacker console and the grey SaaS dashboard.

Density is a directory's density: tight rows, hairline separators, two text columns divided by a column rule, no cards floating on shadows. Everything is flat ink on paper. Character comes from one variable typeface pushed across its width axis (condensed for names and heads, normal for reading), from rules of exactly three weights, and from one red that is only ever a rubber stamp.

The system lives inside Streamlit 1.67. Every visual decision is expressed through `.streamlit/config.toml` theme tokens, one injected `<style>` block in `ui/app.py`, and `st.html` markup. `st.html` strips inline `<svg>`, so any vector art must travel as an `<img>` data URI.

**Key Characteristics:**
- Yellow owns the whole sidebar; the page is a warm neutral grey; data and inputs sit on white.
- Archivo only, self-hosted, variable width: 62 for display, 72 for listing names, 100 for body.
- Three rule weights: hairline (1px), dotted/dashed leader (2px), heavy ink rule (3px).
- Square corners everywhere, no shadows.
- Red marks state (stamps) and the one destructive action (Cancel), nothing else.

## Colors

A printed-directory palette: black ink, directory yellow, newsprint grey, white stock, and one stamp red.

### Primary
- **Directory Ink** (`directory-ink`): all text, every rule and border, the Search button fill, the selected history row, focus outlines, the selection highlight's text. It is also Streamlit's `primaryColor`, `borderColor`, `textColor` and `linkColor`.
- **Directory Yellow** (`directory-yellow`): the whole sidebar background, A–Z letter blocks, the Table header band (`dataframeHeaderBackgroundColor`), the runner figure tile, the Search label on ink, text selection background.

### Secondary
- **Stamp Red** (`stamp-red`): state stamps (RUNNING, CANCELLED, UNFINISHED, FAILED) in the running head and history rows, the Cancel button, the ✕ delete control on hover. Streamlit's `redColor`.
- **Stamp Red Deep** (`stamp-red-deep`): Cancel hover only.

### Neutral
- **Page Grey** (`page-grey`): the main area background, the paper the directory page is printed on.
- **Data White** (`data-white`): input fields, the runner card, code blocks, data surfaces (`secondaryBackgroundColor`, `codeBackgroundColor`).
- **Ink Hover** (`ink-hover`): Search button hover, a lift of the ink fill.
- **Meta Grey** (`meta-grey`): running-head meta line and notes.
- **Sub Grey** (`sub-grey`): listing sub-lines (name · location · since) and runner phase text.
- **Hint on Yellow** (`hint-on-yellow`): the empty-history hint inside the yellow band.
- **Placeholder Grey** (`placeholder-grey`): search placeholder, full opacity.
- Ink transparencies stand in for lighter rules: `#14141440` history row separator, `#14141418` listing separator, `#14141433` inline code border, `#14141412` history row hover wash.

### Named Rules
**The Stamp Rule.** Red is a rubber stamp. It appears on state stamps, the Cancel button and the ✕ hover, and nowhere else: never on links, headings, counts or decoration.

**The Yellow Band Rule.** Yellow is a surface, not an accent. It fills the sidebar, letter blocks, the table header and the runner tile; it is never used for text on light grounds (only as text on ink).

## Typography

**Display Font:** Archivo (variable, self-hosted from `ui/static/fonts`, weights 100–900, with `sans-serif` fallback)
**Body Font:** Archivo at normal width
**Label/Mono Font:** Archivo for labels; code and logs use Streamlit's built-in monospace on white.

**Character:** One family doing the work of a directory's whole type case. Condensed black for running heads and the wordmark, semi-condensed extra-bold for listing names, normal width for reading. Width is set with `font-variation-settings: "wdth" N` because Streamlit's `@font-face` declares no `font-stretch` range.

### Hierarchy
- **Display** (900, wdth 62, `clamp(2.8rem, 6vw, 5rem)`, line-height 0.86): the running head (searched handle). Variants at the same voice: brand wordmark (3.1rem), empty-state headline (`clamp(3rem, 7vw, 5.5rem)`).
- **Headline** (900, wdth 62, 1.9rem, line-height 1): A–Z letter blocks.
- **Title** (800, wdth 72, 1.12rem): listing names, history row names, runner title (1.15rem), AI-analysis subheads (h4–h6 with a hairline under).
- **Body** (400, wdth 100, 15px base): links in listings (0.9rem), notes (0.9rem), meta (0.85rem, tabular numerals). AI-analysis paragraphs capped at 75ch.
- **Caption** (400, 0.8rem, line-height 1.35): listing sub-lines.
- **Label** (800, 0.7rem, letter-spacing 0.2em, uppercase): sidebar section labels (OPTIONS, HISTORY), brand tagline. Same voice at 0.62–0.7rem / 0.12–0.14em for stamps, 0.78rem / 0.14em wdth 72 for guide words, 0.16em for button labels.

### Named Rules
**The Width Axis Rule.** Hierarchy is carried by width and weight, not by size alone: 62 for heads, 72 for names, 100 for reading. Never use a second typeface.

**The Tabular Rule.** Counts, dates and times use `font-variant-numeric: tabular-nums` so history rows and meta lines align.

## Layout

Two zones. The sidebar is a fixed 360px yellow band at ≥900px (Streamlit's collapsible sidebar below that). The main area is Streamlit's wide layout, top padding 2.6rem (3.6rem under 900px to clear the header).

Main area order: the joined search unit (field 5 parts, button 1 part, no gap), the running head over a 3px ink rule, then tabs (Listings · Table · AI analysis · Errors · Log). Listings flow in CSS columns (`columns: 2 20rem`, 2.5rem gutter, 1px ink column rule), letter sections never break across columns. Below 640px the search field and button stack and the field regains its right border.

Rhythm is tight and row-based: 0.4rem between a name, its leader and its value; 0.32rem listing row padding; 0.45rem horizontal inset on history rows; 1rem above letter blocks and sidebar labels. The empty state caps at 46rem with body text at 34rem.

## Elevation & Depth

Flat. There are no shadows anywhere; the one `box-shadow` in the system is an inset 4px ink bar under the selected tab, used as a rule, not a lift. Depth is conveyed by surface change (yellow band, grey page, white data) and by rule weight.

### Named Rules
**The Three Rules Rule.** Separation uses exactly three ink weights: hairline 1px (labels, tabs baseline, column rule, row separators, avatar frames), 2px (leaders, input and button borders, stamps, runner card), and the 3px heavy rule (under the brand and the running head). Nothing in between, nothing heavier.

## Shapes

Square corners throughout (`baseRadius` and `buttonRadius` = none). Borders are ink. Leaders are 2px dotted ink, raised 0.3em to sit on the baseline; in the Errors tab the leader is dashed at 55% opacity, so solid-dotted means found and dashed means blocked. Avatars are 22px squares with a 1px ink frame, `object-fit: cover`. The found-count bar under each history row is a 2px ink line whose width is the run's found count relative to the largest (minimum 4%).

## Components

### Buttons
Blunt and printed: solid fills, ink borders, uppercase tracked labels.
- **Shape:** square (0px), 3.1rem tall, 2px border.
- **Search (primary):** ink fill, yellow uppercase label, 800 weight, 0.16em tracking. Hover lifts to Ink Hover.
- **Cancel:** replaces Search in the same slot while a search runs; Stamp Red fill, white label, Stamp Red Deep on hover. Carries Streamlit's Material `stop_circle` icon.
- **Focus:** 2px ink outline, 2px offset (global `:focus-visible`).

### Inputs / Fields
- **Search field:** white, 2px ink border, 3.1rem tall, 1.05rem text, joined flush to the Search button (right border removed at ≥640px). Streamlit's "press Enter" hint is hidden.
- **Sidebar controls:** Streamlit checkboxes and number input on the yellow band, themed through `[theme.sidebar]` (white secondary background, ink border).

### Navigation
- **Tabs:** 1.6rem apart over a 1px ink baseline; labels 700 at 0.95rem; the selected tab gets an inset 4px ink bar. No colour change.

### Brand Wordmark
"maigret" in Display voice (900, wdth 62, 3.1rem, line-height 0.86) over a 3px ink rule, with "LOOK UP A USERNAME" beneath it in Label voice at normal width.

### Sidebar Labels
OPTIONS and HISTORY in Label voice over a 1px ink rule, 1rem above. They are section headings of the band, not eyebrows over content.

### History Listing Rows
Each past search is a directory line: name (Title voice, ellipsis on overflow) …… dotted leader …… detail (either "N found · time" or a red stamp + time). Time shows HH:MM for today, "Mon DD" otherwise. Rows separate with a 25%-ink hairline; hover washes 7% ink. The selected run inverts to ink with yellow text (stamps on it turn yellow too). The ✕ delete sits in its own 2rem column, isolated from the row's click target: 60% ink at rest, red on hover, 15% when disabled (running). A 2px found-count bar sits under finished rows.

### Running Head
The open run owns the main area. The handle(s) in Display voice, a red stamp when the run is not cleanly done, and a meta line (date, site scope, options, account count) aligned to the baseline, all over the 3px ink rule. Guide words ("Bluesky – YouTube", first and last site) sit top-right in wdth 72 tracked uppercase, like a directory page's guide words. A note line in Meta Grey explains non-done states.

### Stamps
Red outline-only labels: 2px (1.5px in history rows) Stamp Red border, Stamp Red text, 800 weight, tracked uppercase, no fill.

### A–Z Letter Blocks and Listing Entries (signature)
The signature move. Accounts are sorted by site and grouped under a yellow letter block (Headline voice, inline-block, yellow fill). Each entry: site name (Title voice) …… 2px dotted leader …… profile link (ink, no underline until hover, ellipsis at 62% width) …… 22px framed avatar. An optional caption sub-line carries name · location · since date. Entries separate with a 9%-ink hairline. The Errors tab reuses the same entry with a dashed, faded leader.

### Runner Card
Shown while a search runs: white card, 2px ink border, square. A 48×40 yellow tile holds the Material `directions_run` figure (an `<img>` data-URI SVG, because `st.html` strips `<svg>`) over a dashed ink ground line. Beside it, "Searching {handle}" in Title voice and the current phase in Sub Grey. Below, the live log tail in a white code block.

**Motion:** this is the only animation in the system. The figure strides (`translateY` 0 → -3px, rotate -3° → 4°, 0.42s, `cubic-bezier(.16, 1, .3, 1)`, alternate) while the ground scrolls left 12px every 0.5s linear. Under `prefers-reduced-motion: reduce` both stop and the card stays as a static figure.

## Do's and Don'ts

### Do:
- **Do** keep the sidebar fully Directory Yellow and the page Page Grey; put data and inputs on Data White.
- **Do** set new lists of results as directory entries: name, 2px dotted leader, value, under A–Z letter blocks where the list is alphabetical.
- **Do** use Archivo only, choosing width (62 / 72 / 100) before size to build hierarchy.
- **Do** separate with the three rule weights (1px, 2px, 3px ink) and nothing else.
- **Do** mark run state with an outline red stamp in tracked uppercase.
- **Do** ship vector art as an `<img>` data URI and give any new animation a `prefers-reduced-motion` fallback.
- **Do** style only through `.streamlit/config.toml`, the injected CSS block, and `st.html` markup.

### Don't:
- **Don't** use red for anything but state stamps, Cancel and the delete hover.
- **Don't** round corners or add drop shadows; depth is surface and rule, never lift.
- **Don't** add a second typeface or set yellow text on a light ground.
- **Don't** drift toward a dark hacker console or a grey SaaS dashboard.
- **Don't** put inline `<svg>` in `st.html`; Streamlit strips it.
- **Don't** add motion beyond the runner; the directory page itself is still.
