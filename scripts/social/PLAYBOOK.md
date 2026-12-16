# Social playbook: Between Conferences

**Objective:** more newsletter subscribers. Views, likes and followers only matter as leading indicators of that.

This file is the operating manual for the scheduled runs. State lives in `social/state/` (not in git):

| File | What it holds |
|---|---|
| `config.json` | Buffer org/channel ids, Beehiiv publication, links, auto_publish flag, posting slots |
| `library.json` | Quotes with verified timestamps (`status`: ready / used / unmatched) |
| `posts.json` | Every post made: id, format, test variables, Buffer post ids, metrics over time |
| `learnings.md` | Running log of what was tested, what was learned, what changed |
| `../reports/YYYY-MM-DD.md` | The weekly report for the user |

## Formats (the arms being tested)

| Format | Made by | Goes to |
|---|---|---|
| `clip` | `make.py clip`: framed talk video, captions, end card | Instagram reel, TikTok, YouTube Short |
| `kinetic` | `make.py kinetic`: quote lines fill in as the speaker says them, over the talk audio | Instagram reel, TikTok, YouTube Short |
| `still` | `make.py still`: quote card (square for the Instagram feed, story size for TikTok photo) | Instagram post, TikTok photo |
| *new formats* | Add one at a time to `render.html` + `make.py`, then test it like the others | — |

Format ideas to try once the basics have data: a 3-slide carousel ("3 ideas from <talk>"), a "this week's question" card, a 45–60s longer clip, and a hook text over the first second of a clip.

Other test variables, one at a time, never more than two at once:
`era` (current October 2026 talk vs. classic talk), `hook` (first line of the caption), `cta` (wording of the ask), `length` (clip seconds), `slot` (time of day).

## Rules that never change

- **Quotes must be verbatim.** Only use a quote after `make.py find` matches it (≥ 0.85). Never type a quote from memory into a post.
- Use only official talk video and captions from churchofjesuschrist.org. The user confirmed the Church allows clips.
- Never use the Church logo, temple photos, or images of the Savior. This is an independent resource.
- YouTube descriptions end with: "An independent study resource. Not an official website of The Church of Jesus Christ of Latter-day Saints."
- Captions credit the speaker and talk, and give the talk link in YouTube descriptions.
- Tone: warm, calm, sincere. No clickbait, no rage, no "you won't believe". No more than 3–5 hashtags.
- Never post anything that is not about General Conference content and the newsletter.
- Don't repeat a quote on the same channel within 60 days.

## Caption templates

Instagram / TikTok:
```
<hook line — 1 sentence, the idea in plain words>

“<quote>”
— <speaker>, “<talk title>” (<Month Year>)

<cta line>

#generalconference #ldsquotes #comefollowme
```
CTA variants (rotate and measure): 
- A: "One idea from conference, in your inbox every week. Free — link in bio."
- B: "Want one of these every week? Free weekly email, link in bio."
- C: "Save this for Sunday. Get one every week: link in bio."

YouTube Short: title ≤ 70 chars (the hook or the quote's first words + " | <Speaker>"), categoryId `27` (Education), description = quote, credit, talk link, signup link, disclaimer.

## The weekly loop (runs Monday and Thursday mornings)

1. **Collect.** `list_posts` with `includeMetrics: true` for posts sent in the last 31 days. Save each post's metrics into `posts.json` (keep a dated history). `get_subscriber_growth` for the last 28 days, and `list_subscriptions` (subscribed since last run) to count signups by `acquisition_source`.
2. **Score.** For each post at least 72 hours old: `score = views × (1 + 20 × (shares + saves) / views) `, where saves are missing count 0. Rank formats and variables by median score per channel. Subscribers by source (instagram / tiktok / youtube) are the ground truth: weight a channel's formats up when that channel drives signups.
3. **Decide.** Allocation for the next batch:
   - Until every format has ≥ 6 posts: spread evenly.
   - After that: 70% to the best format(s) by median score, 30% to testing (the weakest format still gets 1 slot; new format ideas go here).
   - Change at most one variable per test. Write the decision and the reason in `learnings.md` before making anything.
4. **Make.** Pick quotes from `library.json` (status `ready`, mix themes, about 1 in 4 from classic talks). To add classic quotes: `make.py list <yyyy/mm>`, `make.py text <talk>`, pick a verbatim line, confirm with `make.py find`, append to the library. Render with `make.py`. Look at a frame of every video (`ffmpeg -ss 3 -frames:v 1`) before uploading. Mark used quotes `used`.
5. **Upload and schedule.** For each file: `upload_asset` with `file: {name, size}`, then `curl --fail-with-body -X PUT --data-binary @<path> "<upload.url>"`, then `create_post` per channel with the asset id. Respect the free plan: at most 10 posts in the queue at once, so fill it up to 10 at each run. Publish automatically: schedule with `mode: customScheduled` and `dueAt` (no drafts; the user chose on 2026-12-16 not to approve posts). Only posts that pass the quality check below may be scheduled. Record Buffer post ids in `posts.json`.
6. **Report.** Write `social/reports/<date>.md`: subscribers this week vs. last, signups by source, top 3 posts and why, what was tested, what changes next. Keep it short and plain.

## Guardrails

- If a tool fails twice, stop that step and note it in the report rather than retrying in a loop.
- Never delete Buffer posts the user made or edited. Never change account settings, bios or links in a run.
- If a channel shows as disconnected, note it in the report for the user to reconnect.

## Quality check before every upload (added 2026-12-16)
Any single frame may become the cover or a screenshot, so every frame must stand on its own.
- Pull 5 frames from each video: start, 35%, 60%, 85%, and the last frame before the end card.
- Every frame must show the complete quote. No partial sentences or caption fragments on screen.
- The last frame before the end card must show the whole quote in ink, with nothing left grey.
- Check that speaker name, talk title and fonts (Lora/Manrope) render correctly. If anything fails, fix and re-render; never upload it.
