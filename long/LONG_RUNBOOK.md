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

## 3. Write the spec — real-footage slides (strategy of 12 Dec 2026; the dialogue format is retired)
Long videos are SEARCH guides. Topic = a phrase people actually search (e.g. "CSC scholarship 2027 complete guide for Pakistani students", "how to find a Chinese professor for an acceptance letter", "fully funded scholarships in China without IELTS", "ANSO scholarship step by step", "CSC vs university scholarship"). Strategy doc: https://claude.ai/artifact/2LkUL32buCCm9ZLHLc8Det
Write a spec like `long/example_long_spec.json`: `{"title", "thumb": {"tag","big","line1","line2","emo"}, "slides": [...]}`
- Slide kinds: `intro` (title, sub, 2–3 voice items: hook question + what the video covers + "save this video"), `chapter` (num, title, 1 short voice item), `list` (chapter label, title, 3–6 items each `say`, `b` ≤ 42 chars with one `*gold*` phrase, `emo`, optional `bg`), `outro` (recap + subscribe + one comment question, e.g. "Which country are you from?").
- **12–15 minutes ≈ 1,800–2,200 spoken words, 9–12 chapters.** Show the real process concretely: which portal page, which field, which document, in order; include a "mistakes to avoid" chapter and an FAQ chapter built from real comment questions (read recent comments with the Zapier YouTube API as in `sic/COMMENTS_RUNBOOK.md`).
- `bg` per item from the media library (students, study, exam, campus, city, china, graduation, documents, money; plus `media/host/` clips of SHAM when listed in `media/index.json`).
- If `media/host/` contains an unused intro clip of SHAM, put it at the start (see `media/host/README.md`) — a real face is the strongest trust signal.
- Thumb: `big` ≤ 9 chars ("CSC 2027", "NO IELTS"), `line1`/`line2` ≤ 13 chars, CAPS.

## 4. Render
```
cd /home/claude/hello-world/long
LSPEC=/home/claude/long_spec.json OUT=/home/claude/long.mp4 THUMB=/home/claude/thumb.jpg bash make_long.sh > /tmp/long_render.log 2>&1 &
```
Run it in the background and poll (`tail -3 /tmp/long_render.log`) — 12–15 min of video takes roughly 20–35 min to render. Chapter timestamps print at the end (also `long/chapters.txt`). Check 3 frames and the thumbnail (Read them): no overflowing text.
Before hosting: the mp4 must be under 95 MB (GitHub limit). If larger, re-encode: `ffmpeg -i in.mp4 -c:v libx264 -crf 28 -preset veryfast -c:a copy out.mp4` (repeat with -crf 30 if still too big).
Title = the search phrase first, then the promise, ≤ 100 chars: "CSC Scholarship 2027 Complete Guide for Pakistani Students (Step by Step)".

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
