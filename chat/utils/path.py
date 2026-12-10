import hashlib
import os


def generate_message_files_path(instance, filename: str) -> str:
    filename, ext = os.path.splitext(filename)
    hashed_filename = hashlib.sha256(filename.encode()).hexdigest()
    hashed_message_id = hashlib.sha256(str(instance.message.id).encode()).hexdigest()
    return f"{hashed_message_id}/profiles/{hashed_filename}{ext}"

def generate_chat_profile_image_path(instance, filename: str) -> str:
    filename, ext = os.path.splitext(filename)
    hashed_filename = hashlib.sha256(filename.encode()).hexdigest()
    hashed_chat_id = hashlib.sha256(str(instance.chat.id).encode()).hexdigest()
    return f"{hashed_chat_id}/profiles/{hashed_filename}{ext}"
