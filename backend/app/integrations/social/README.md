# social

| File | Status | Login | Publish | Metrics |
| --- | --- | --- | --- | --- |
| `youtube.py` | Built | Google OAuth | Resumable upload | views, likes, comments |
| `instagram.py` | Built | Instagram Login | Reels (container, wait, publish), marked AI-generated | insights |
| `tiktok.py` | Built | TikTok Login Kit | Direct Post from a URL | not yet |
| `facebook.py` | Built | Facebook Login (Page token) | Page video | not yet |
| `x.py` | Planned | | | |
| `linkedin.py` | Planned | | | |
| `pinterest.py` | Planned | | | |

YouTube also has `search_videos()` and `video_details()`, used by the YouTube agent for research.

## Platform rules to plan for

- **YouTube:** each project gets a small default daily allowance of upload and search calls, and more needs Google's compliance audit. Uploads from unverified API projects are kept private.
- **TikTok:** until your app passes TikTok's audit, every post is private and only a few users can post per day. Pulling videos from a URL needs your storage domain verified in the TikTok portal.
- **Instagram:** publishing for accounts you don't own needs Advanced Access, which means Meta App Review and Business Verification. Only professional (business or creator) accounts can publish.
- **Facebook:** Page publishing permissions also go through Meta App Review.

Start these reviews early. They take days to weeks, and the publish code works the same before and after.
