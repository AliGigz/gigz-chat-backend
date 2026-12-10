from PIL import Image
from django.db import models
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser, PermissionsMixin
from .utils import generate_profile_picture_path
from .base import SoftDeleteModel


# CustomUser
class CustomUserManager(BaseUserManager):
    def create_user(self, username, password, **extra_fields):
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, username, password, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(username, password, **extra_fields)


class CustomUser(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=128, unique=True)
    password = models.CharField(max_length=1024)
    firstname = models.CharField(max_length=128, null=True, blank=True)
    lastname = models.CharField(max_length=128, null=True, blank=True)
    bio = models.TextField(null=True, blank=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_created = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = []
    objects = CustomUserManager()

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return f'CustomUser(username={self.username}, is_staff={self.is_staff}, is_active={self.is_active}, date_created={self.date_created}, is_deleted={self.is_deleted})'


class Profile(SoftDeleteModel):
    user = models.ForeignKey(to=CustomUser, on_delete=models.SET_NULL, related_name="profile_images", null=True, blank=True)
    image = models.ImageField(upload_to=generate_profile_picture_path)
    date_created = models.DateTimeField(auto_now_add=True)
    is_deleted = models.BooleanField(default=False)

    all_objects = models.Manager()

    def __str__(self):
        return f'Profile(id={self.id}, user_id={self.user_id}, date_created={self.date_created}, is_deleted={self.is_deleted})'

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        IMG_SIZE = (500, 500)
        if self.image:
            img = Image.open(self.image.path)
            img.thumbnail(IMG_SIZE)
            img.save(self.image.path)
 