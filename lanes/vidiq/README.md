# vidIQ lane (stations 1, 3, 6)

Everything here is ⚠️ until it runs on a real job.

## Facts checked 2026-09-29

- Until the creator authorizes their YouTube channel in vidIQ, only public research works, and nothing reads their own stats.
- Most scoring and generation calls cost credits (a title score costs 5). Check `vidiq_balance` before a batch, and tell the creator the cost if a batch would use more than 50.

## By station

| Station | Calls |
|---------|-------|
| 1 ideas | `vidiq_outliers`, `vidiq_trending_videos`, `vidiq_keyword_research`, `vidiq_youtube_search`, `vidiq_instagram_tiktok_outlier_search` (for TikTok and Reels ideas) |
| 3 copy | `vidiq_score_title` (type `long` or `short`, no video ID needed), `vidiq_keyword_research` for tags |
| 6 analysis | `vidiq_channel_analytics`, `vidiq_channel_performance_trends`, `vidiq_video_stats`, `vidiq_comment_insights`, `vidiq_subscriber_insights` |

## Limits

- `vidiq_score_thumbnail` needs a published video ID, so it can't score a thumbnail before upload. Use it in station 6 to judge the live thumbnail, not in station 2.
- Research returns other creators' videos. Take the pattern (hook, promise, format), never their wording. This is the content agent's rule too.
