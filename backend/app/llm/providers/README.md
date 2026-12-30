# providers

One file per AI model provider, grouped by what it makes:

```
text/    gpt.py · claude.py · gemini.py · perplexity.py
image/   gpt_image.py · gemini_image.py
video/   runway.py · veo.py
```

Every provider:
- reads its key and default model from settings
- creates its SDK client only when first used, so a missing key never breaks startup
- reports `is_configured()`, which the router and the Settings page use
- wraps SDK errors in `ProviderError`, so the router knows to try the fallback
- accepts a `client=` argument, so tests can pass a fake

Model names change often. Defaults live in `.env`, not in code. Check each provider's model list when you set them.
