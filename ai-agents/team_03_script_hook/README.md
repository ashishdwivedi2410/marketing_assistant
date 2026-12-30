# Team 03 Script & Hook

Writes and checks the words. Ends with `script_final` (title, hook, script, and `full_text` for the voiceover).

| Step | Agent | Does | Model |
| --- | --- | --- | --- |
| 1 | Style | The brand voice guide | claude → gpt |
| 2 | Writer | Script, title, caption, hashtags | claude → gpt |
| 3 | Hooks | 6 alternative opening lines | gpt → claude |
| 4 | Scorer | Scores out of 10, picks the best hook | claude → gemini |
| 5 | Fact Check | Checks claims against live sources, fixes what's unsupported | perplexity → gpt |

```
Style → Writer → Hooks → Scorer → Fact Check
          ↑                  │
          └── below 7/10 ────┘  (at most 2 retries)
```

When the Scorer gives less than 7/10, Writer, Hooks and Scorer run again with the Scorer's feedback. After 2 retries the best version goes ahead anyway, and the low score is visible in `script_score`.
