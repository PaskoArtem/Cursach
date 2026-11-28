from pathlib import PurePosixPath

import cloudinary
import cloudinary.uploader
from cloudinary_storage.storage import MediaCloudinaryStorage


class CloudinaryMediaStorage(MediaCloudinaryStorage):
    """Persist uploads in Cloudinary, selecting image/video from the file suffix."""

    VIDEO_SUFFIXES = {".mp4", ".webm", ".mov", ".avi", ".mkv"}
    PREFIX = "cloudinary-type:"

    def _get_resource_type(self, name):
        if name.startswith(self.PREFIX):
            return name[len(self.PREFIX):].split("/", 1)[0]
        return "video" if PurePosixPath(name).suffix.lower() in self.VIDEO_SUFFIXES else "image"

    def _save(self, name, content):
        resource_type = self._get_resource_type(name)
        public_id = super()._save(name, content)
        return f"{self.PREFIX}{resource_type}/{public_id}"

    def _get_url(self, name):
        resource_type = self._get_resource_type(name)
        public_id = name.split("/", 1)[1] if name.startswith(self.PREFIX) else name
        return cloudinary.CloudinaryResource(
            public_id, default_resource_type=resource_type
        ).url

    def delete(self, name):
        resource_type = self._get_resource_type(name)
        public_id = name.split("/", 1)[1] if name.startswith(self.PREFIX) else name
        result = cloudinary.uploader.destroy(
            public_id, invalidate=True, resource_type=resource_type
        )
        return result.get("result") == "ok"
