"""X (Twitter): planned.

Next step: OAuth 2.0 with PKCE, chunked media upload for video, then create
the post with the media id. Check X's current API plan limits before building.
"""

from app.integrations.base import PlannedMixin, SocialPlatform


class X(PlannedMixin, SocialPlatform):
    name = "social.x"
    display_name = "X"
    docs_url = "https://docs.x.com/x-api"
