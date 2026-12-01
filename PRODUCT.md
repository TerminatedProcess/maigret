# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Streamlit (`ui/app.py`, launched by the `ui` salias on 127.0.0.1:8511). Confirmed 2026-11-30: stay on Streamlit; styling goes through `.streamlit/config.toml` and injected CSS, not a custom front end.

## Users

Primary user is the owner, running it on their own machine. Main expected job: researching another person by username/handle (due diligence on someone before or during a business dealing). Checking the owner's own footprint is a secondary use. Undecided: may later be hosted on the owner's VPS as a business research tool; no other users or roles are confirmed yet.

## Product Purpose

A front end for maigret (a fork of soxoj/maigret): enter one or more usernames, check them across hundreds of sites, and read back which accounts exist, the profile details extracted from them, and a private AI summary written by a local LLM. Success: a search is easy to start, safe to leave running, and the result reads as a clear picture of who this handle belongs to.

## Positioning

Private by construction: the AI analysis runs on the owner's local llama.cpp model (via the :8892 gateway), never a cloud API, so the people being researched are not sent to a third party. Search history is kept on disk and can be reopened.

## Operating Context

- Searches take minutes; maigret runs detached so the user can browse history while one runs, and can cancel it.
- Options: follow found usernames (recursion, with an ignore list), all sites vs. top N, Cloudflare bypass via a local FlareSolverr container, VPN proxy (currently offline), local AI analysis.
- Results per run: accounts table (site, profile link, name, handle, location, bio, created, avatar), AI analysis markdown, errors, raw log. Stored under `reports/ui/<user>_<stamp>/`; deleted runs move to `reports/ui/.trash/`.

## Capabilities and Constraints

- Input is a username/handle, not an email or phone number.
- Matches can be false positives (a common handle belongs to strangers); the user must judge which accounts are really the same person. An avatar/bio "likely the same person" grouping is not built yet.
- Some sites block automated checks; those come back as errors, not as "not found".

## Brand Commitments

Name in use: "maigret" (upstream project name). No logo or brand assets of its own.

## Evidence on Hand

Real search runs in `reports/ui/`. No users, customers, or testimonials; do not invent any.

## Product Principles

1. Private first: nothing about the person being researched leaves the machine unless the user opts into a proxy.
2. Honest about uncertainty: a match is a lead, not a confirmed identity.
3. Never lose work: running searches survive UI interaction, and deletes are recoverable.
4. Fast to operate: one field, one button, history one click away.
