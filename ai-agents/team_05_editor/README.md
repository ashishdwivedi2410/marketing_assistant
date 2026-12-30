# Team 05 Editor

Edits everything into the finished vertical video (1080x1920, 30 fps) and makes a cover. Uses ffmpeg.

| Step | Agent | Does | Writes |
| --- | --- | --- | --- |
| 1 | Cuts | One segment per scene, timed to the voiceover, joined over the voice | `rough_cut` |
| 2 | Captions | Big captions, 3 words at a time, in sync with the voice | `transcript`, `captioned_cut` |
| 3 | Motion | Slow push-in zoom + on-screen text at the top | `motion_cut` |
| 4 | Sound | Music ducked under the voice, loudness levelled | `final_video` |
| 5 | Cover | Cover / thumbnail image (gpt-image → gemini-image) | `cover_options` |

Run order: Cuts and Cover at the same time → Captions → Motion → Sound.

Brand settings it uses from `brand_profile`: `color` (text cards), `font` (captions and on-screen text), `music_url`. Motion and Cover are non-critical: if Motion fails, Sound finishes the captioned cut.

Needs `ffmpeg` with libx264 and libass (standard builds have both).
