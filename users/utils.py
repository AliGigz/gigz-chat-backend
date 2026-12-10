import hashlib
import os


def generate_profile_picture_path(instance, filename) -> str:
    name, ext = os.path.splitext(filename)
    hashed_filename = hashlib.sha256(name.encode()).hexdigest()
    hashed_username = hashlib.sha256(instance.user.username.encode()).hexdigest()
    return f"{hashed_username}/profiles/{hashed_filename}{ext}"
