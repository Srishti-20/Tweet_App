from io import BytesIO
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from PIL import Image


MAX_PHOTO_SIZE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_DIMENSION = 4096
MAX_IMAGE_PIXELS = 16_000_000

ALLOWED_IMAGE_FORMATS = {
    "JPEG": {".jpg", ".jpeg"},
    "PNG": {".png"},
    "WEBP": {".webp"},
}


def validate_photo_size(photo):
    if isinstance(photo, UploadedFile):
        if photo.size > MAX_PHOTO_SIZE_BYTES:
            raise ValidationError(
                "Image size must not exceed 5 MiB.",
                code="photo_too_large"
            )


def validate_photo_content(photo):
    if not isinstance(photo, UploadedFile):
        return

    validate_photo_size(photo)

    position = photo.tell()

    try:
        photo.seek(0)

        with Image.open(BytesIO(photo.read())) as image:
            if image.format not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError(
                    "Only JPEG, PNG and WebP images are allowed.",
                    code="unsupported_format"
                )

            extension = Path(photo.name).suffix.lower()

            if extension not in ALLOWED_IMAGE_FORMATS[image.format]:
                raise ValidationError(
                    "File extension does not match image format.",
                    code="format_mismatch"
                )

            width, height = image.size

            if (
                width > MAX_IMAGE_DIMENSION
                or height > MAX_IMAGE_DIMENSION
                or width * height > MAX_IMAGE_PIXELS
            ):
                raise ValidationError(
                    "Image dimensions are too large.",
                    code="invalid_dimensions"
                )

            image.verify()

    except (
        OSError,
        SyntaxError,
        ValueError,
        Image.DecompressionBombError
    ) as exc:
        raise ValidationError(
            "Invalid or corrupted image.",
            code="invalid_image"
        ) from exc

    finally:
        photo.seek(position)