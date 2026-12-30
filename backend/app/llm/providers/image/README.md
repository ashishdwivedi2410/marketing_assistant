# image providers

Used by the Cover agent for thumbnails and covers.

| File | Name | Notes |
| --- | --- | --- |
| `gpt_image.py` | `gpt-image` | OpenAI Images API. Returns PNG bytes. Default size `1024x1536` (portrait). |
| `gemini_image.py` | `gemini-image` | Gemini image models ("Nano Banana"). The size is turned into an aspect ratio (`1024x1536` becomes `2:3`). |

Default for the Cover agent: `gpt-image`, falling back to `gemini-image`. `POST /api/llm/image` returns the images as base64.
