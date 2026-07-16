import re

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Regexp,
    ValidationError,
)

from app.models import User

_NIM_RE = re.compile(r"^\d{6,20}$")


class RegisterForm(FlaskForm):
    name = StringField(
        "Nama Lengkap",
        validators=[DataRequired(message="Nama wajib diisi."), Length(max=120)],
    )
    nim = StringField(
        "NIM",
        validators=[
            DataRequired(message="NIM wajib diisi."),
            Regexp(_NIM_RE, message="NIM harus berupa 6-20 digit angka."),
        ],
    )
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Email wajib diisi."),
            Email(message="Format email tidak valid."),
            Length(max=255),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password wajib diisi."),
            Length(min=8, message="Password minimal 8 karakter."),
        ],
    )
    password2 = PasswordField(
        "Ulangi Password",
        validators=[
            DataRequired(message="Ulangi password."),
            EqualTo("password", message="Password tidak sama."),
        ],
    )
    submit = SubmitField("Daftar")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.strip().lower()).first():
            raise ValidationError("Email sudah terdaftar.")

    def validate_nim(self, field):
        if User.query.filter_by(nim=field.data.strip()).first():
            raise ValidationError("NIM sudah terdaftar.")


class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Email wajib diisi."),
            Email(message="Format email tidak valid."),
        ],
    )
    password = PasswordField(
        "Password", validators=[DataRequired(message="Password wajib diisi.")]
    )
    submit = SubmitField("Login")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "Password Saat Ini",
        validators=[DataRequired(message="Password saat ini wajib diisi.")],
    )
    new_password = PasswordField(
        "Password Baru",
        validators=[
            DataRequired(message="Password baru wajib diisi."),
            Length(min=8, message="Password minimal 8 karakter."),
        ],
    )
    new_password2 = PasswordField(
        "Ulangi Password Baru",
        validators=[
            DataRequired(message="Ulangi password baru."),
            EqualTo("new_password", message="Password baru tidak sama."),
        ],
    )
    submit = SubmitField("Ubah Password")
