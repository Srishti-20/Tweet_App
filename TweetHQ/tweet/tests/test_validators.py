from django.test import TestCase
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from io import BytesIO
from PIL import Image

from ..validators import validate_photo_content

from ..forms import TweetForm
from ..validators import (
    validate_photo_size,
    MAX_PHOTO_SIZE_BYTES,
)


class PhotoSizeValidationTests(TestCase):

    def test_photo_at_size_limit(self):
        photo = SimpleUploadedFile(
            "test.png",
            b"x" * MAX_PHOTO_SIZE_BYTES
        )

        validate_photo_size(photo)

    def test_oversized_photo_is_rejected(self):
        photo = SimpleUploadedFile(
            "large.png",
            b"x" * (MAX_PHOTO_SIZE_BYTES + 1)
        )

        with self.assertRaises(ValidationError):
            validate_photo_size(photo)

    def test_form_rejects_oversized_photo(self):
        photo = SimpleUploadedFile(
            "large.png",
            b"x" * (MAX_PHOTO_SIZE_BYTES + 1)
        )

        form = TweetForm(
            data={"text": "Test tweet"},
            files={"photo": photo}
        )

        self.assertFalse(form.is_valid())

        self.assertEqual(
            form.errors.as_data()["photo"][0].code,
            "photo_too_large"
        )

class PhotoContentValidationTests(TestCase):

    def make_image(self, filename, image_format, size=(100, 100)):
        buffer = BytesIO()

        Image.new("RGB", size).save(
            buffer,
            format=image_format
        )

        return SimpleUploadedFile(
            filename,
            buffer.getvalue()
        )

    def test_valid_image_formats(self):
        for filename, image_format in [
            ("test.jpg", "JPEG"),
            ("test.png", "PNG"),
            ("test.webp", "WEBP"),
        ]:
            with self.subTest(image_format=image_format):
                photo = self.make_image(filename, image_format)
                validate_photo_content(photo)

    def test_invalid_image_content(self):
        photo = SimpleUploadedFile(
            "fake.png",
            b"This is not an image"
        )

        with self.assertRaises(ValidationError):
            validate_photo_content(photo)

    def test_unsupported_image_format(self):
        photo = self.make_image("test.gif", "GIF")

        with self.assertRaises(ValidationError):
            validate_photo_content(photo)

    def test_mismatched_file_extension(self):
        photo = self.make_image("test.jpg", "PNG")

        with self.assertRaises(ValidationError):
            validate_photo_content(photo)

    def test_oversized_dimensions(self):
        for size in [(4097, 1), (4096, 4096)]:
            with self.subTest(size=size):
                photo = self.make_image(
                    "large.png",
                    "PNG",
                    size=size
                )

                with self.assertRaises(ValidationError):
                    validate_photo_content(photo)