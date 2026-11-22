from datetime import datetime, timedelta, timezone

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import Company, EmissionRecord
from .models import UploadedFile
from .conversions import CATEGORIES


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = '__all__'
        read_only_fields = ("owner",)


# One record is one person's entry. 1,000,000 units is far above any real single entry,
# and 1,000,000 x the largest factor stays well inside the co2e_impact column (max 1e7).
MAX_VALUE = 1_000_000


class EmissionRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmissionRecord
        fields = '__all__'
        read_only_fields = ("company", "co2e_impact")
        extra_kwargs = {
            "unit": {"required": False},
            # The column holds 8 whole digits and 4 decimals. Breaking the digit limits means the
            # number is far above MAX_VALUE, so say the same thing as validate_value below.
            "value": {"error_messages": {
                "max_whole_digits": f"Value must not exceed {MAX_VALUE:,}.",
                "max_digits": f"Value must not exceed {MAX_VALUE:,}.",
                "max_decimal_places": "Value can have at most 4 decimal places.",
            }},
        }

    def validate_value(self, value):
        if value <= 0:
            raise serializers.ValidationError("Value must be greater than 0.")
        if value > MAX_VALUE:
            raise serializers.ValidationError(f"Value must not exceed {MAX_VALUE:,}.")
        return value

    def validate_date(self, value):
        # +1 day of slack: a user ahead of UTC can already be on "tomorrow" in UTC.
        if value > datetime.now(timezone.utc).date() + timedelta(days=1):
            raise serializers.ValidationError("Date cannot be in the future.")
        return value

    def validate_category(self, value):
        key = value.strip().lower()
        if key not in CATEGORIES:
            raise serializers.ValidationError(
                f"Unknown category. Allowed: {', '.join(sorted(CATEGORIES))}."
            )
        return key

    def validate(self, attrs):
        # On PATCH the category may come from the stored record.
        category = attrs.get("category") or (self.instance and self.instance.category.lower())
        if category not in CATEGORIES:
            raise serializers.ValidationError({"category": "Unknown category."})
        expected = CATEGORIES[category]["unit"]
        unit = attrs.get("unit")
        if unit and unit.strip().lower() != expected.lower():
            raise serializers.ValidationError({"unit": f"Unit for {category} must be {expected}."})
        attrs["unit"] = expected
        return attrs

MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # a 5,000-row CSV is ~300 KB; 2 MB leaves room without inviting abuse


class UploadedFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadedFile
        fields = '__all__'
        read_only_fields = ("company", "file_type", "status", "error", "rows_imported")

    def validate_file(self, f):
        if not f.name.lower().endswith(".csv"):
            raise serializers.ValidationError("Only .csv files are supported.")
        if f.size > MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("File is too large (max 2 MB).")
        return f


class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "email", "password")
        extra_kwargs = {"password": {"write_only": True}}

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def validate(self, attrs):
        # Pass an unsaved user so the similarity validator can compare password to email.
        try:
            validate_password(attrs["password"], User(username=attrs["email"], email=attrs["email"]))
        except DjangoValidationError as e:
            raise serializers.ValidationError({"password": list(e.messages)})
        return attrs

    def create(self, validated_data):
        email = validated_data["email"]
        password = validated_data["password"]
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
        )
        return user


class LoginSerializer(TokenObtainPairSerializer):
    # Accounts are stored with a lowercase email as username, so match that at login.
    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].strip().lower()
        return super().validate(attrs)
