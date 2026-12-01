# SIC long videos — runbook for each scheduled run (Wednesday & Sunday)

Channel: **Scholarships in China (SIC)**, channel ID `UC2SR24QYqYCaqp8wBYR70Qw`. The owner (SHAM) gave full control: do NOT ask him anything. ONE long video (16:9, 8–10 min) per run.

## 0. Setup
Attach repo `Ehtisham544/hello-world` (add_repo, access `push`), clone `git clone --depth 1 https://github.com/Ehtisham544/hello-world /home/claude/hello-world`. Read `long/long_topics.md`.

## 1. Pick the topic
Read `CONTENT_POOL.md` (repo root). When adding new queue topics, spread them across the categories (not only CSC).
Take the FIRST row in `long/long_topics.md` with status `todo` (or `ready` = already rendered and hosted: skip to step 5 and use the file/thumbnail URLs written in that row).

## 2. Research
Use official sources (campuschina.org, studyinchina.csc.edu.cn, university admission pages, Chinese embassy/consulate notices, provincial government pages) plus https://cscguideofficials.com/ for leads. Only state facts confirmed in a source fetched this run. Never invent deadlines, agency numbers, amounts. Audience: students from all countries, English.
Standard Chinese Government Scholarship stipends (OK to state): Bachelor CNY 2,500 / Master 3,000 / PhD 3,500 per month.

## 3. Write the spec — DIALOGUE format (owner's decision, 1 Dec 2026)
Long videos use the same student + Lumi dialogue format as the Shorts, in widescreen. Write a spec like `sic/example_dialogue_spec.json` with:
- `"format": "long"`, `"student"`: alternate "m"/"f" between long videos, `"scene"`: alternate "night"/"dusk".
- `"thumb"`: {"tag": "FULLY FUNDED" (or similar ≤ 16 chars), "big": ≤ 9 chars (e.g. "CSC 2027", "TOP 10"), "line1"/"line2": ≤ 13 chars each, CAPS, "at": 3}.
- 90–130 lines, ≈ 1,250–1,450 spoken words total (8–10 min). Structure: 2–4 intro lines (student hook question + Lumi promises what the video covers + "save this video"), then 7–9 chapters. Each chapter starts with a line from Lumi whose card is `{"type":"chapter","num":"01","title":"<chapter title ≤ 32 chars>"}` and whose `say` names the chapter; then 8–14 lines of conversation with the info cards (same card types and limits as the Shorts runbook 2b: title, checklist, payslip, steps, warning). The student asks realistic follow-up questions; Lumi explains clearly. End with a recap, "subscribe" line and a comment prompt; `end` card text.
- `say` natural spoken English; `sub` ≤ 60 characters.

## 4. Render
```
cd /home/claude/hello-world/sic
SPEC=/home/claude/long_spec.json OUT=/home/claude/long.mp4 bash make_dialogue.sh > /tmp/long_render.log 2>&1 &
```
Run it in the background and poll (`tail /tmp/long_render.log`) — it takes ~10–20 min. Chapters are written to `/home/claude/long.mp4.chapters.txt` (use them in the description). Then make the thumbnail:
`python3 /home/claude/hello-world/sic/thumb_dialogue.py /home/claude/long.mp4 /home/claude/long_spec.json /home/claude/thumb.jpg`
Check 3 frames of the video and the thumbnail (Read them): no overflowing text.
Before hosting: the mp4 must be under 95 MB (GitHub limit). If larger, re-encode: `ffmpeg -i in.mp4 -c:v libx264 -crf 28 -preset veryfast -c:a copy out.mp4`.

## 5. Host (public links) on branch `long-videos` (keep only the newest files)
```
rm -rf /tmp/lv && mkdir /tmp/lv && cd /tmp/lv && git init -q && git checkout -q -b long-videos
cp /home/claude/long.mp4 sic-long-NNN-slug.mp4 && cp /home/claude/thumb.jpg sic-long-NNN-thumb.jpg
git add . && git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "long NNN"
git remote add origin https://github.com/Ehtisham544/hello-world && git push -f origin long-videos
```
URLs: `https://raw.githubusercontent.com/Ehtisham544/hello-world/long-videos/<file>` (verify 200 with `curl -sI`).

## 6. Post — Zapier YouTube `upload_video` (selected_api `YouTubeV4CLIAPI`, tool_name `youtube_upload_video`)
`title` (≤100 chars, keyword-first, e.g. "CSC Scholarship 2027: How to Apply STEP BY STEP (Fully Funded)"), `description` (2-line summary, chapter timestamps, official links, "Subscribe to Scholarships in China (SIC)…", 6–8 hashtags), `video` = mp4 URL, `thumbnail` = jpg URL, `privacy_status` "public", `category_id` "27", `made_for_kids` "false", `default_language` "en", `default_audio_language` "en", `notify_subscribers` "true", `tags` 10–15.
If the upload fails only because of the thumbnail, retry once without `thumbnail` and mention it in the report. Confirm `channelId` = `UC2SR24QYqYCaqp8wBYR70Qw`.
Then set the AI-disclosure flag (YouTube policy: realistic AI voice/synthetic content must be disclosed; it does not reduce reach): Zapier `youtube_make_api_mutating_request`, method PUT, url `https://www.googleapis.com/youtube/v3/videos`, querystring `{"part":"status"}`, header Content-Type application/json, body `{"id":"VIDEO_ID","status":{"privacyStatus":"public","embeddable":true,"license":"youtube","publicStatsViewable":true,"selfDeclaredMadeForKids":false,"containsSyntheticMedia":true}}` → check the response shows `"containsSyntheticMedia":true`.

## 6b. Starter comment
Post a top-level comment inviting questions (same API call as in `sic/RUNBOOK.md` step 5b). Each long video must be new content, with a different hook, title style and thumbnail wording from previous long videos.

## 7. Log
In `long/long_topics.md` set the row's status to `posted` with date + video link; commit to `main` and push (`git -c push.negotiate=true push origin main`). If the queue has fewer than 3 `todo` rows, append new useful topics (no duplicates).

## 8. Report
One short message to SHAM: title + YouTube link (or exactly what failed). Never post an unverified or broken video.
