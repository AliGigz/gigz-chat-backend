from types import SimpleNamespace
from chat.utils.path import generate_chat_profile_image_path
from users.utils import generate_profile_picture_path

def test_chat_image_path_keeps_a_single_extension_dot():
    path = generate_chat_profile_image_path(SimpleNamespace(chat=SimpleNamespace(id=1)), "my.photo.final.jpg")
    assert path.endswith(".jpg") and not path.endswith("..jpg")

def test_profile_path_handles_multiple_dots():
    inst = SimpleNamespace(user=SimpleNamespace(username="alice"))
    assert generate_profile_picture_path(inst, "my.photo.final.jpg").endswith(".jpg")
