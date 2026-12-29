
import mimetypes
import os
from functools import lru_cache
from io import BytesIO
from uuid import uuid4

from django.core.files import File
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible
from supabase import create_client


@lru_cache(maxsize=1)
def get_supabase_client():
    url = os.environ.get("SUPABASE_URL")
    key = (
        os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
        or os.environ.get("SUPABASE_SECRET_KEY")
    )

    if not url or not key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be configured."
        )

    return create_client(url, key)


def document_upload_path(instance, filename):
    extension = os.path.splitext(filename)[1].lower()
    return f"documents/{uuid4().hex}{extension}"


@deconstructible
class SupabaseStorage(Storage):

    def __init__(self, bucket_name=None):
        self.bucket_name = bucket_name or os.environ.get(
            "SUPABASE_BUCKET", "college-documents"
        )

    def _bucket(self):
        return get_supabase_client().storage.from_(self.bucket_name)

    def _save(self, name, content):
        if hasattr(content, "seek"):
            content.seek(0)

        file_bytes = content.read()

        content_type = (
            getattr(content, "content_type", None)
            or mimetypes.guess_type(name)[0]
            or "application/octet-stream"
        )

        self._bucket().upload(
            path=name,
            file=file_bytes,
            file_options={
                "content-type": content_type,
                "upsert": "false"
            }
        )

        return name

    def _open(self, name, mode="rb"):
        if mode not in ("rb", "r"):
            raise ValueError("SupabaseStorage supports read-only file access.")

        response = self._bucket().download(name)
        return File(BytesIO(response), name=name)

    def exists(self, name):
        if not name:
            return False

        folder, _, filename = name.rpartition("/")

        files = self._bucket().list(
            path=folder,
            options={"search": filename}
        )

        return any(item.get("name") == filename for item in files)

    def delete(self, name):
        if name:
            self._bucket().remove([name])

    def url(self, name):
        if not name:
            return ""
        try:
            result = self._bucket().create_signed_url(name, 3600)
            if isinstance(result, dict):
                return (
                    result.get("signedURL")
                    or result.get("signedUrl")
                    or result.get("signed_url")
                    or ""
                )
        except Exception as exc:
            print(f"Supabase signed URL error for {name}: {exc}")
        return ""

    def size(self, name):
        folder, _, filename = name.rpartition("/")

        files = self._bucket().list(
            path=folder,
            options={"search": filename}
        )

        for item in files:
            if item.get("name") == filename:
                metadata = item.get("metadata") or {}
                return metadata.get("size", 0)

        raise FileNotFoundError(name)

    def get_accessed_time(self, name):
        raise NotImplementedError

    def get_created_time(self, name):
        raise NotImplementedError

    def get_modified_time(self, name):
        raise NotImplementedError
