# Team 06 Approval

A person reviews every post before it goes out; then it's posted on schedule and tracked.

| Step | Agent | Does | Runs in |
| --- | --- | --- | --- |
| 1 | Desk | Puts the post on the Approval Desk and waits | create, fix |
| 2 | Fixes | Turns review notes into a re-run plan | fix |
| 3 | Schedule | Picks posting times per platform | create, fix |
| 4 | Uploader | Posts when each platform's time comes | publish |
| 5 | Analytics | Schedules metric pulls (1h, 24h, 7d) and writes lessons | publish |

```
create / fix:  Schedule → Desk → (waits for a person)
                                 ├─ approve         → publish: Uploader → Analytics
                                 ├─ request changes → fix: Fixes → re-run what's needed → Schedule → Desk
                                 └─ reject          → done
```

Schedule runs before the Desk so the reviewer sees when each platform will be posted. Platforms not due yet are posted later: the Uploader asks the backend to run the pipeline again at that time, and never posts to the same platform twice.
