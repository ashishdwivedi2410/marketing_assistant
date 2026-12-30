"""Pinterest: planned.

Next step: OAuth 2.0, register a video media upload, upload the file, then
create a Pin on a board with the media id (Pinterest API v5).
"""

from app.integrations.base import PlannedMixin, SocialPlatform


class Pinterest(PlannedMixin, SocialPlatform):
    name = "social.pinterest"
    display_name = "Pinterest"
    docs_url = "https://developers.pinterest.com/docs/api/v5/"
