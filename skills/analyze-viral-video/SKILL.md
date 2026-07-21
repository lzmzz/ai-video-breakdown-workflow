---
name: analyze-viral-video
description: Analyze short-form videos from local media or standardized evidence folders containing metadata, transcripts, audio, contact sheets, and extracted frames. Use when Codex needs to explain why a Douyin, TikTok, Bilibili, Reels, or Shorts video performed well; compare a creator's videos; produce a professional video analysis report; abstract transferable viral mechanisms; or adapt those mechanisms into an original script for another niche such as AI, fitness, or personal growth.
---

# Analyze Viral Video

Analyze evidence before explaining performance. Separate transferable mechanisms from surface imitation.

## Workflow

1. Locate the evidence package. Prefer `analysis-input.md`, `source-metadata.json`, `media-probe.json`, `transcript.json` or `transcript.srt`, `contact-sheet.jpg`, and `frames/`.
2. If only a video URL is provided and the current project contains `scripts/video_pipeline.py`, run it first. If only a local video exists, use that script or equivalent FFmpeg extraction.
3. Read public performance metadata when available. Never invent play, like, comment, share, completion, or retention figures.
4. Read the full timestamped transcript. Inspect the contact sheet, then inspect individual frames at the hook, major transitions, proof moments, and ending.
5. Build an evidence timeline: hook, setup, escalation, value/proof, payoff, and call to action.
6. Score the mechanisms using `references/report-schema.md`.
7. Explain competing hypotheses and confidence. A popular video is not proof that one isolated element caused its performance.
8. Abstract the mechanism before adapting it. Translate the audience tension, information gap, proof pattern, pacing, and participation device into the target niche.
9. Produce `viral-analysis-report.md` and `adapted-script.md` in the evidence folder unless the user requests another location.

## Evidence Rules

- Label claims as **Observed**, **Inferred**, or **Unknown**.
- Cite transcript timestamps and frame filenames for important conclusions.
- Distinguish content quality from distribution advantages such as creator size, trend timing, paid promotion, or existing audience trust.
- Treat comments as audience evidence, not a representative survey.
- Do not reproduce long transcript passages, signature wording, or a shot-for-shot copy. Transfer structure and psychology, then create original language and visuals.
- Flag medical, nutrition, or training claims that require qualified review.

## Cross-Niche Adaptation

Preserve only the underlying mechanism:

- audience tension;
- promise and information gap;
- sequence of reveals;
- proof type;
- rhythm and reset points;
- emotional payoff;
- participation or follow-up loop.

Replace the premise, examples, claims, evidence, visuals, wording, and call to action with material native to the target audience. When a project provides an audience profile or positioning document, use it as context rather than inventing a creator identity.

## Output Quality

Make the adapted script directly filmable. Include title options, cover text, target viewer, one-sentence promise, timestamped voiceover, shot list, on-screen text, evidence required, edit rhythm, sound guidance, CTA, and safety notes.

Read `references/report-schema.md` for the exact scoring model and deliverable structure.
