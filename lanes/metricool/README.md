# Metricool lane (stations 5 and 6)

Everything here is ⚠️ until it runs on a real job.

## Facts checked 2026-09-29

- The connector works, and the brand's `blogId` is in the global `~/.claude/CLAUDE.md`.
- **No social networks are connected to the brand yet**, so `getBrandSettings` fails and nothing can be scheduled or measured. The creator connects YouTube, TikTok, Instagram and Facebook in Metricool → Brand → Connections.
- `createScheduledPost` takes **media only as public URLs**. Google Drive links are pulled in automatically once Google Drive is linked inside Metricool.

## Getting the final video to a URL

The Drive connector uploads through base64, which can't carry a full video. The path is:

1. The creator installs **Google Drive for desktop** and links Google Drive in Metricool (one time).
2. Copy `outputs/<job>.final.mp4` into the synced Drive folder `Creator Studio/finals/`.
3. Once it's synced, find it with the Drive connector (`search_files`), share it so anyone with the link can view, and pass the link as `media`.

Until step 1 is done, station 5 is ⛔: the creator uploads the video by hand, and the post copy comes from `copy.json`.

Canva PNG exports are public URLs already, so images need no Drive step.

## Scheduling

- Take the timezone from `getBrandSettings`. Set `publicationDate` with it, and `autoPublish: true`.
- Put every network in `providers`, and give each its `networkData`:
  - `youtubeData`: `title`, `type` (`video` or `short`), `madeForKids: false`, `tags`, `category: EDUCATION`
  - `tiktokData`: `title`
  - `instagramData`: `type` (`REEL`, `POST`)
  - `facebookData`: `type` (`REEL`, `POST`), plus a `title` for Reels
- Networks whose text differs get separate posts. YouTube's description isn't TikTok's caption.
- After scheduling, confirm with `getScheduledPosts` and write the post IDs to `projects/<job>/publish.json`.

## Analytics

- `getAnalyticsAvailableMetrics` per network (TikTok videos use the `posts` connector), then `getAnalyticsDataByMetrics`.
- `getBestTimeToPostByNetwork` for at most one week at a time.
