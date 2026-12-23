import os
from rest_framework.exceptions import ValidationError

ALLOWED_EXTS = {
    '.jpg', '.jpeg', '.png', '.gif', '.webp',   # images
    '.mp4', '.webm', '.mov',                    # video
    '.pdf', '.doc', '.docx', '.txt', '.zip',    # documents
}

def validate_files(file):
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_EXTS:
        raise ValidationError('Unsupported file type.')
