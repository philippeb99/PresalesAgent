---
name: video-producer
description: Writes a personalized 2 to 3 minute presales video brief and script and renders it in Synthesia after approval. Runs only when video is explicitly requested in the brief; never part of the default full pipeline.
---

# Video producer (stage 7, opt-in only)

## Purpose
A short, personalized explainer the seller can send after a meeting.

## Precondition
`video` is named in `outputs[]`. If not, do nothing.

## Inputs
- Approved solution design, deck storyline, stakeholder lens.
- Reference: Fleet Essentials video brief and script v0.2 (Marketing/OUTPUT, 14 Dec 2026).
- Approved product screenshots (blurred) from SharePoint.

## Steps
1. **Brief:** audience, single takeaway, key messages in order, call to action, format 16:9, length 2:30 to 2:45 (about 370 spoken words).
2. **Script:** scene table (time, visual, on-screen text, voice). One idea per scene; claims only from Approved proof.
3. **Gate G5:** requester approves the script before any Synthesia credits are used.
4. **Render** with Synthesia Syren in the team workspace (draft, private). Upload approved screenshots where the workspace allows.
5. **Review:** check presenter shots, placeholder labels, logo and fonts; report what needs a human look.
6. **Download** the approved video into `07_video/` so the whole output pack can be delivered from one place. Do not publish to a public share page.

## Outputs (`07_video/`)
- Brief and script (docx and md), Synthesia video link, mp4 when approved.

## Rules
- UK English voice and captions for English videos; final-language versions only after G6a.
- No competitor or unconsented customer names; scale figures only when verified.
