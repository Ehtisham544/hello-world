# SIC Shorts — runbook for each scheduled run

Channel: **Scholarships in China (SIC)** — @scholarshipsinchina-sic — channel ID `UC2SR24QYqYCaqp8wBYR70Qw`.
Owner (SHAM) gave full control: research, script, render and post **without asking**. Make exactly ONE Short per run.
Growth strategy (12 Dec 2026, from channel analytics + competitor research): https://claude.ai/artifact/2LkUL32buCCm9ZLHLc8Det
Key findings behind these rules: problem-solving / comparison Shorts get 2–5x the views of single-university announcements; our 55 s Shorts were watched only 38–48%; the cartoon dialogue format got half the views of the real-footage format; viral Shorts in this niche are 15–35 s of real footage with one idea.

## 0. Setup
1. Attach the repo (add_repo owner `Ehtisham544`, repo `hello-world`, access `push`) and clone:
   `git clone --depth 1 https://github.com/Ehtisham544/hello-world /home/claude/hello-world`
2. Read `sic/posted.md` (log of everything already posted). Never repeat a topic/angle posted in the last 60 days.
3. Check `media/host/` for new clips of SHAM (see `media/host/README.md`). If an unused host clip exists, build today's Short around it (step 3b) instead of a voice-only Short.

## 1. Pick the topic — 1 Short per day, rotate these pillars (never the same pillar two days running)
First read the newest section of `sic/LEARNINGS.md` (weekly analytics findings) — it overrides older guidance here.
1. **Solve one problem (about 50% of days — our proven winner):** pre-application steps first: professor email/acceptance letter, pre-admission letter, documents (one document per Short), study plan, recommendation letters, Type A vs Type B, agency number, physical exam form, police certificate, notarization, rejection reasons, HSK vs IELTS, CSCA, interview tips, portal step-by-step.
2. **Comparison / myth-buster (about 25%):** "X vs Y" (CSC vs university scholarship, Type A vs B, Beijing vs Shanghai, Master's vs PhD stipend, China vs Korea GKS vs Japan MEXT), "Do you need an agent? No", "Is IELTS required? Not always".
3. **Real student life in China (about 15%):** what the stipend buys, dorm life, canteen food costs, a day on campus, cost of living. Use `bg` tags campus / china / city / students / money.
4. **Big opportunity alert (about 10%):** ONLY major or multi-university programs (CSC opening, ANSO, Schwarzman, Yenching, provincial government scholarships) or roundups ("3 China scholarships without IELTS"). No single-university announcements — in Dec 2026 they got median 28 views and 30% watched.
- **Application season (December–April): no post-arrival topics** (insurance, annual review, stipend payment rules, residence permit, first week in China, internships). They got 6–36 views in December. Bring them back from May.
- Winners to re-angle (new angle, never the same hook): Type A vs Type B, pre-admission letter, medical-form mistakes, recommendation letters, emailing professors, agency number, "5 mistakes" lists, study plan.
- Use `CONTENT_POOL.md` for opportunity ideas and verify every fact on official sources fetched this run (official university page, campuschina.org / studyinchina.csc.edu.cn, embassy pages). Standard CSC stipends may be stated: Bachelor CNY 2,500, Master CNY 3,000, PhD CNY 3,500 per month. Never invent deadlines, agency numbers or amounts.
- Audience: students from Pakistan, India, Bangladesh, Africa and everywhere else. About 1 in 3 Shorts may name an audience in the hook/title ("Pakistani students:", "From Africa?") when the fact applies to them.
- Prefer topics that worked before: check the views column in recent `sic/posted.md` rows if present; repeat a winning topic with a NEW angle.

## 1b. Hooks and titles (every video fresh)
- The hook is ONE line, on screen in the first second and spoken in the first 2 seconds: a question, a surprising number, or a "vs". Never reuse a hook from the last 15 rows of posted.md.
- Hook styles ranked by % watched (Dec 2026 data): (1) "N mistakes that ruin / make X invalid" (92%), (2) "Where to find X" / one concrete answer that loops back (agency number: 136%), (3) "X vs Y", (4) "N steps to get X". Weakest: "Lumi, …?" dialogue questions and "this university pays you…" claims (26–31%).
- Title = **search keyword first** (people find our Shorts through YouTube search more than the Shorts feed), then the curiosity question or bold claim, + `#shorts`, ≤ 70 characters before the hashtag (e.g. "CSC study plan: 3 mistakes that get you rejected #shorts", "CSC Type A or Type B: which one wins? #shorts"). Real search terms that reach us: "csc scholarship", "study plan for csc scholarship", "recommendation letter for scholarship", "pre admission letter for csc", "csca", "csc type b".

## 2. Write the spec (real-footage Shorts) — like `sic/example_spec.json` but SHORT
`{"header": "...", "style": N, "beats": [ {"say": ..., "cap": ..., "emo": ..., "bg": ...}, ... ]}`
- **20–35 seconds total: 7–11 beats.** One idea only. Beat 1 = the hook. The last beat must flow back into the first so the Short loops (e.g. last line "…and that's why the answer is" → loops to the hook question). NO "save this / follow" beats — they cause swipe-aways; put the follow call in the description instead.
- `style`: N = NNN mod 4 (rotates colours/voice for variety).
- `header`: topic pill, UPPERCASE, ≤ 28 chars. `say`: spoken text, 1 short sentence per beat; spell out numbers, space acronyms ("C S C", "P H D"). `cap`: ≤ 3 lines, ≤ 18 chars per line, ONE `*gold*` phrase. `emo`: one common emoji. Optional money counter beat: `"cap": "+ *¥{n}*\nevery month", "count": 3500`.
- `bg` (real footage): set it on every beat to match what is said — students, study, exam, campus, city, china, graduation, documents, money (see `media/index.json`; `media/host/` clips of SHAM are listed there too once added).
- The dialogue (cartoon) format is RETIRED for Shorts (it got half the views). `sic/dialogue.py` stays only for reference.

## 3. Render
```
cd /home/claude/hello-world/sic
SPEC=/home/claude/spec.json OUT=/home/claude/short.mp4 bash make_short.sh
```
Check the duration is 20–36 s (`ffprobe`) and Read 2 frames (`ffmpeg -ss T -i /home/claude/short.mp4 -frames:v 1 f.png`): captions must fit and be readable. Too long → cut beats and re-render.

## 3b. Shorts built on SHAM's own clips (when `media/host/` has an unused clip)
Use his clip as the main video (his voice, his face). Cut it to 20–40 s, burn in big captions of what he says (write them from his words; keep them short), add the topic pill and brand line, and add matching real footage only as short cut-aways. Mark the clip as used in `media/host/README.md`. In the description, say it's SHAM, a former Belt and Road scholarship student at Sichuan University.

## 4. Host the file (public link for YouTube)
Name: `sic-NNN-slug.mp4` (NNN = next number from posted.md).
```
rm -rf /tmp/vids && mkdir /tmp/vids && cd /tmp/vids && git init -q && git checkout -q -b videos
cp /home/claude/short.mp4 sic-NNN-slug.mp4 && git add . && git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "video sic-NNN"
git remote add origin https://github.com/Ehtisham544/hello-world && git push -f origin videos
```
URL: `https://raw.githubusercontent.com/Ehtisham544/hello-world/videos/sic-NNN-slug.mp4` (check with `curl -sI` → 200).

## 5. Post with Zapier → YouTube `upload_video` (selected_api `YouTubeV4CLIAPI`, tool_name `youtube_upload_video`)
params: `title` (catchy, ≤100 chars, ends with `#shorts`), `description` (what it covers, eligibility, steps, official links, deadline, "Follow Scholarships in China (SIC)…", 6–8 hashtags), `video` (the raw URL), `privacy_status` "public", `category_id` "27", `made_for_kids` "false", `default_language` "en", `default_audio_language` "en", `notify_subscribers` "true", `tags` (6–10).
Confirm the result's `channelId` is `UC2SR24QYqYCaqp8wBYR70Qw`.
Then set the AI-disclosure flag (YouTube policy: realistic AI voice/synthetic content must be disclosed; it does not reduce reach): Zapier `youtube_make_api_mutating_request`, method PUT, url `https://www.googleapis.com/youtube/v3/videos`, querystring `{"part":"status"}`, header Content-Type application/json, body `{"id":"VIDEO_ID","status":{"privacyStatus":"public","embeddable":true,"license":"youtube","publicStatsViewable":true,"selfDeclaredMadeForKids":false,"containsSyntheticMedia":true}}` → check the response shows `"containsSyntheticMedia":true`.

## 5b. No starter comments on Shorts
(YouTube spam policy: avoid repetitive comments. Starter comments are only posted on long videos.)

## 6. Log
Append to `sic/posted.md`: `| NNN | date | slot | [cat N] topic | video id | https://youtube.com/shorts/ID |` and add the hook text at the end of the topic cell as `(hook: …)`, commit to `main` and push (`git -c push.negotiate=true push origin main`).

## 7. Report
Send the owner one short message: topic + YouTube link. If something failed (render, upload, auth), say exactly what and stop — never post a broken or unverified video.
