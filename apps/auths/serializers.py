# Python modules
from typing import Any

# DRF modules
from rest_framework.serializers import (
    CharField,
    EmailField,
    ModelSerializer,
    Serializer,
    ValidationError,
)

# Django modules
from django.contrib.auth import password_validation

# Project modules
from apps.auths.models import User

EMAIL_TAKEN_MESSAGE = "A user with this email already exists."
INVALID_CREDENTIALS_MESSAGE = "Invalid email or password."


class UserSerializer(ModelSerializer):
    """The user's profile. Email can't be changed here."""

    class Meta:
        """Meta data of the serializer."""

        model = User
        fields = ("id", "email", "first_name", "last_name")
        read_only_fields = ("id", "email")


class UserShortSerializer(ModelSerializer):
    """The author of a post or a comment: no email."""

    class Meta:
        """Meta data of the serializer."""

        model = User
        fields = ("id", "first_name", "last_name")


class UserRegisterSerializer(ModelSerializer):
    """Creates a user. The password goes in, but never comes out."""

    class Meta:
        """Meta data of serializer."""

        model = User
        fields = ("id", "email", "first_name", "last_name", "password")
        read_only_fields = ("id",)
        extra_kwargs = {"password": {"write_only": True}}

    def validate_email(self, value: str) -> str:
        """Lower case. Then check that the email is free."""
        email: str = value.lower()
        if User.objects.filter(email=email).exists():
            raise ValidationError(EMAIL_TAKEN_MESSAGE)
        return email

    def validate_password(self, value: str) -> str:
        """Check the password with AUTH_PASSWORD_VALIDATORS."""
        # A user that is not saved: the validators compare the password with it
        user: User = User(
            email=self.initial_data.get("email", ""),
            first_name=self.initial_data.get("first_name", ""),
            last_name=self.initial_data.get("last_name", ""),
        )
        password_validation.validate_password(value, user=user)
        return value

    def create(self, validated_data: dict[str, Any]) -> User:
        """One INSERT with a hashed password."""
        return User.objects.create_user(**validated_data)


class UserLoginSerializer(Serializer):
    """Checks the email and the password."""

    email = EmailField()
    password = CharField(write_only=True)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        """One message for every mistake: don't show if the email exists."""
        user: User | None = User.objects.filter(email=attrs["email"].lower()).first()
        if (
            user is None
            or not user.is_active
            or not user.check_password(attrs["password"])
        ):
            raise ValidationError(INVALID_CREDENTIALS_MESSAGE)

        attrs["user"] = user
        return attrs
