"""Validadores de archivos subidos por los usuarios (RT-19)."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.deconstruct import deconstructible


@deconstructible
class MaxFileSizeValidator:
    """Rechaza archivos más grandes que `mb` megabytes."""

    def __init__(self, mb):
        self.mb = mb

    def __call__(self, f):
        if f and getattr(f, "size", 0) > self.mb * 1024 * 1024:
            raise ValidationError(f"El archivo pesa más de {self.mb} MB.")

    def __eq__(self, other):
        return isinstance(other, MaxFileSizeValidator) and other.mb == self.mb


IMAGE_VALIDATORS = [
    FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
    MaxFileSizeValidator(settings.NEXO["MAX_IMAGE_MB"]),
]
VIDEO_VALIDATORS = [
    FileExtensionValidator(["mp4", "webm", "mov"]),
    MaxFileSizeValidator(settings.NEXO["MAX_VIDEO_MB"]),
]
PDF_VALIDATORS = [
    FileExtensionValidator(["pdf"]),
    MaxFileSizeValidator(settings.NEXO["MAX_DOC_MB"]),
]
