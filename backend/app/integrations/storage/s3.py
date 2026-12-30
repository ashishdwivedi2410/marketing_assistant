"""File storage for every video, image and audio file (S3 or any S3-compatible store).

Env: S3_BUCKET, S3_REGION, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY,
S3_ENDPOINT_URL (only for Cloudflare R2, MinIO, etc.).
Pipeline state stores the object key; platforms get a presigned URL to fetch.
"""

from __future__ import annotations

import asyncio
from typing import Any

from app.integrations.base import Integration


class S3Storage(Integration):
    name = "storage.s3"
    display_name = "File storage (S3)"
    auth = "app"
    required_settings = ("s3_bucket",)
    docs_url = "https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html"

    def __init__(self, settings, http=None, client: Any = None):
        super().__init__(settings, http)
        self._client = client

    @property
    def client(self) -> Any:
        if self._client is None:
            import boto3

            self.require_configured()
            self._client = boto3.client(
                "s3",
                region_name=self.settings.s3_region,
                endpoint_url=self.settings.s3_endpoint_url or None,
                aws_access_key_id=self.settings.aws_access_key_id or None,
                aws_secret_access_key=self.settings.aws_secret_access_key or None,
            )
        return self._client

    async def upload_bytes(self, key: str, data: bytes, content_type: str) -> str:
        await asyncio.to_thread(
            self.client.put_object, Bucket=self.settings.s3_bucket, Key=key, Body=data, ContentType=content_type
        )
        return key

    async def download_bytes(self, key: str) -> bytes:
        response = await asyncio.to_thread(self.client.get_object, Bucket=self.settings.s3_bucket, Key=key)
        return await asyncio.to_thread(response["Body"].read)

    async def presigned_url(self, key: str, expires_seconds: int = 3600) -> str:
        return await asyncio.to_thread(
            self.client.generate_presigned_url,
            "get_object",
            Params={"Bucket": self.settings.s3_bucket, "Key": key},
            ExpiresIn=expires_seconds,
        )
