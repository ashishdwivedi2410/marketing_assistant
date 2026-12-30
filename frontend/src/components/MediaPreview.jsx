// Shows a job's video or image. Asks the backend for a short-lived link first,
// because <video> and <img> can't send the login token.
import { useEffect, useState } from "react";

import { api } from "../services/api.js";

export default function MediaPreview({ jobId, mediaKey, index = 0, kind = "video", label }) {
  const [url, setUrl] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setUrl(null);
    setError(null);
    api.mediaLink(jobId, mediaKey, index)
      .then((res) => !cancelled && setUrl(res.url))
      .catch((err) => !cancelled && setError(err.message));
    return () => {
      cancelled = true;
    };
  }, [jobId, mediaKey, index]);

  const frame = "aspect-[9/16] w-full overflow-hidden rounded-[14px] border border-line bg-ink";
  if (error) return <div className={`${frame} grid place-items-center p-4 text-center text-[13px] text-muted`}>{error}</div>;
  if (!url) return <div className={`${frame} motion-safe:animate-pulse`} aria-label="Loading preview" />;
  return kind === "video" ? (
    <video className={frame} src={url} controls playsInline preload="metadata" aria-label={label} />
  ) : (
    <img className={`${frame} object-cover`} src={url} alt={label} />
  );
}
