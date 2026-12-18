import random
import uuid
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.files.base import ContentFile
from django.db import models
from PIL import Image, ImageDraw, ImageFont

from core.constants import (
    ABOUT_MAX_LENGTH,
    AVATAR_COLORS,
    AVATAR_SIZE,
    PHONE_MAX_LENGTH,
    SKILL_NAME_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
    USER_SURNAME_MAX_LENGTH,
)


def generate_avatar(name):
    size = AVATAR_SIZE
    img = Image.new("RGB", (size, size), random.choice(AVATAR_COLORS))
    draw = ImageDraw.Draw(img)
    letter = (name or "?")[0].upper()
    font_path = (
        Path(settings.BASE_DIR)
        / "static"
        / "fonts"
        / "Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
    )
    font = ImageFont.truetype(str(font_path), 150)
    left, top, right, bottom = draw.textbbox((0, 0), letter, font=font)
    draw.text(
        ((size - (right - left)) / 2 - left, (size - (bottom - top)) / 2 - top),
        letter,
        font=font,
        fill=(51, 51, 51),
    )
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"avatar_{uuid.uuid4().hex}.png")


class Skill(models.Model):
    name = models.CharField(
        max_length=SKILL_NAME_MAX_LENGTH, unique=True, verbose_name="Название навыка"
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    def create_user(self, email, name, surname, password=None, **extra_fields):
        if not email:
            raise ValueError("Email обязателен")
        user = self.model(
            email=self.normalize_email(email),
            name=name,
            surname=surname,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, surname, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперпользователь должен иметь is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперпользователь должен иметь is_superuser=True.")
        return self.create_user(email, name, surname, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, verbose_name="Электронная почта")
    name = models.CharField(max_length=USER_NAME_MAX_LENGTH, verbose_name="Имя")
    surname = models.CharField(
        max_length=USER_SURNAME_MAX_LENGTH, verbose_name="Фамилия"
    )
    avatar = models.ImageField(upload_to="avatars/", verbose_name="Аватар")
    # При регистрации телефон не вводится, поэтому допускаем NULL до заполнения профиля
    phone = models.CharField(
        max_length=PHONE_MAX_LENGTH,
        unique=True,
        null=True,
        blank=True,
        verbose_name="Телефон",
    )
    github_url = models.URLField(blank=True, verbose_name="Ссылка на GitHub")
    about = models.TextField(
        max_length=ABOUT_MAX_LENGTH, blank=True, verbose_name="О себе"
    )
    is_active = models.BooleanField(default=True, verbose_name="Активный пользователь")
    is_staff = models.BooleanField(default=False, verbose_name="Администратор")
    skills = models.ManyToManyField(
        Skill, blank=True, related_name="users", verbose_name="Навыки"
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        ordering = ["-id"]
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return f"{self.name} {self.surname}"

    def save(self, *args, **kwargs):
        if not self.avatar:
            avatar = generate_avatar(self.name)
            self.avatar.save(avatar.name, avatar, save=False)
        super().save(*args, **kwargs)
