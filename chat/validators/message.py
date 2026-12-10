import os
from rest_framework.exceptions import ValidationError


VIDEO_EXTS = {'.mp4', '.webm', '.mov'}

def validate_video(file):
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in VIDEO_EXTS:
        raise ValidationError('Unsupported video type.')
    if not (getattr(file, 'content_type', '') or '').startswith('video/'):
        raise ValidationError('File is not a video.')
