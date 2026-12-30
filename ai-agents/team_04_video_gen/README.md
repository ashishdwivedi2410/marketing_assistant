# Team 04 Video Gen

Turns the script into raw material: voiceover, shot list, presenter video and footage.

| Step | Agent | Does | Uses |
| --- | --- | --- | --- |
| 1 | AI Avatar | Presenter clip speaking the voiceover | backend `media.avatar` (HeyGen) |
| 2 | Voice | Voiceover recording | backend `media.voice` (ElevenLabs, OpenAI backup) |
| 3 | Scenes | Timed shot list: avatar, B-roll or text card per scene | claude → gpt |
| 4 | B-Roll | Footage per scene: stock first, else generated | Pexels, then kling → runway |
| 5 | Lip Sync | Matches the presenter's lips to the voiceover | backend `media.lipsync` (Sync) |

Run order (by `depends_on`): Voice and Scenes at the same time → AI Avatar → B-Roll and Lip Sync at the same time.

How the presenter is made:

- **HeyGen** renders an avatar (`HEYGEN_AVATAR_ID`, or `avatar_id` in the brand profile) speaking the voiceover. The lips already match, so Lip Sync passes it through.
- **Your own footage** (`presenter_video_url` in the brand profile) goes through Sync, which matches the lips to the voiceover.
- **On a fix** where only the voiceover changed, AI Avatar keeps the last HeyGen clip and Sync re-matches the lips, instead of paying for a new render.

The last two need `SYNC_API_KEY` and S3. Without a presenter, AI Avatar returns nothing and B-Roll covers every scene. Voice, Scenes and B-Roll are critical.
