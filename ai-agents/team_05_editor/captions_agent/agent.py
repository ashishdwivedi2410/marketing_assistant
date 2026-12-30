"""Captions agent: big word-by-word captions burned into the video.

Word timings come from transcribing the voiceover (OpenAI, through the backend).
Without a transcription model, timings are estimated from the script.
"""

from typing import Any

from core.base_agent import AgentContext, AgentError, BaseAgent
from core.tools import ENCODE, build_ass, media_duration, run_ffmpeg

WORDS_PER_LINE = 3
MAX_GAP = 0.6  # start a new caption after a pause this long


def estimate_words(text: str, duration: float) -> list[dict[str, Any]]:
    """Spreads the script's words over the audio, longer words taking longer."""
    words = text.split()
    if not words:
        return []
    weights = [len(w) + 2 for w in words]
    total = sum(weights)
    clock, timed = 0.0, []
    for word, weight in zip(words, weights, strict=True):
        length = duration * weight / total
        timed.append({"word": word, "start": round(clock, 3), "end": round(clock + length, 3)})
        clock += length
    return timed


def caption_lines(words: list[dict[str, Any]], *, uppercase: bool = True) -> list[tuple[float, float, str]]:
    lines, current = [], []
    for word in words:
        if current and (len(current) >= WORDS_PER_LINE or word["start"] - current[-1]["end"] > MAX_GAP):
            lines.append(current)
            current = []
        current.append(word)
    if current:
        lines.append(current)
    result = []
    for group in lines:
        text = " ".join(w["word"].strip() for w in group)
        result.append((group[0]["start"], group[-1]["end"], text.upper() if uppercase else text))
    return result


class CaptionsAgent(BaseAgent):
    async def run(self, ctx: AgentContext) -> dict[str, Any]:
        rough = ctx.state.get("rough_cut")
        if not rough:
            raise AgentError("no rough cut to caption")
        work = ctx.tools.workdir("captions")
        video = await ctx.tools.media_file(rough, work, "rough.mp4")
        duration = rough.get("seconds") or await media_duration(video)

        words, source = await self.word_timings(ctx, duration)
        profile = ctx.state.get("brand_profile") or {}
        style = (self.fix_instructions(ctx) or "").lower()
        lines = caption_lines(words, uppercase="lowercase" not in style and "sentence case" not in style)
        (work / "captions.ass").write_text(build_ass(lines, font=profile.get("font", "Arial")), encoding="utf-8")

        await run_ffmpeg(["-i", str(video), "-vf", "subtitles=captions.ass", *ENCODE, "-c:a", "copy", "captioned.mp4"], cwd=work)
        asset = await ctx.tools.save_media("captioned_cut.mp4", (work / "captioned.mp4").read_bytes(), "video/mp4")
        text = " ".join(w["word"] for w in words)
        return {
            "transcript": {"text": text, "words": words, "source": source},
            "captioned_cut": {**asset, "seconds": duration},
            "_note": f"{len(lines)} caption lines ({source} timings)",
        }

    async def word_timings(self, ctx: AgentContext, duration: float) -> tuple[list[dict[str, Any]], str]:
        transcriber = ctx.tools.integration("media.transcribe")
        voice = ctx.state.get("voice_track")
        if transcriber.is_configured() and voice:
            result = await transcriber.transcribe(await ctx.tools.read_media(voice), filename=ctx.tools.audio_name(voice))
            if result.get("words"):
                return result["words"], "transcribed"
        script = (ctx.state.get("script_final") or {}).get("full_text", "")
        return estimate_words(script, duration), "estimated"
