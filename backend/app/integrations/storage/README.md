# storage

| File | Methods |
| --- | --- |
| `s3.py` | `upload_bytes(key, data, content_type)`, `presigned_url(key, expires_seconds)` |

Every video, image and audio file goes here. Pipeline state stores the object key (`{workspace}/{job}/{name}.mp4`), never the file itself. When a platform needs to fetch a video (Instagram, TikTok, Facebook), the publish job gives it a presigned URL that lasts 6 hours.

Works with AWS S3, Cloudflare R2 and MinIO. Set `S3_BUCKET`, `S3_REGION`, the AWS keys, and `S3_ENDPOINT_URL` for anything that isn't AWS.

Without storage, Runway and Veo videos keep their provider links, which expire. Set this up before real use.
