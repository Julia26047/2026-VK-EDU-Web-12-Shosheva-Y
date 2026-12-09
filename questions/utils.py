import os
import uuid


def unique_avatar_path(instance, filename):
    ext = filename.split('.')[-1] if '.' in filename else 'jpg'
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    return os.path.join('avatars', unique_name)
