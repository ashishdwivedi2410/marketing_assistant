"""LinkedIn: planned.

Next step: OAuth 2.0 (member or organization scopes), register and upload the
video through the Videos API, then create the post through the Posts API.
"""

from app.integrations.base import PlannedMixin, SocialPlatform


class LinkedIn(PlannedMixin, SocialPlatform):
    name = "social.linkedin"
    display_name = "LinkedIn"
    docs_url = "https://learn.microsoft.com/linkedin/marketing/"
