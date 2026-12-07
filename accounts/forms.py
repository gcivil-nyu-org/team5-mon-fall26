import re

from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm, UsernameField
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Value
from django.db.models.functions import Lower, Replace

from .models import DISPLAY_NAME_MAX_LENGTH, Profile

User = get_user_model()

EMAIL_TAKEN = "An account with this email already exists."
SIGN_IN_ERROR = "The email or password is incorrect."
SUSPENDED_ERROR = "This account is suspended. Contact an administrator."


class SignUpForm(forms.Form):
    """US10 #39: email and password. The lowercased email is stored as both
    username and email, so sign-in can use Django's username-based auth."""

    email = forms.EmailField(
        max_length=150,  # User.username's max length
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=password_validation.password_validators_help_text_html(),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(username__iexact=email).exists():
            raise ValidationError(EMAIL_TAKEN)
        return email

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get("password1")
        password2 = cleaned.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error("password2", "The two passwords do not match.")
        if password1:
            # The validators compare the password with the email, so build
            # the user it would belong to.
            email = cleaned.get("email", "")
            user = User(username=email, email=email)
            try:
                password_validation.validate_password(password1, user)
            except ValidationError as error:
                self.add_error("password1", error)
        return cleaned

    def save(self):
        """Create the user. Returns None if the email was taken meanwhile."""
        email = self.cleaned_data["email"]
        try:
            with transaction.atomic():
                return User.objects.create_user(
                    username=email,
                    email=email,
                    password=self.cleaned_data["password1"],
                )
        except IntegrityError:
            self.add_error("email", EMAIL_TAKEN)
            return None


class SignInForm(AuthenticationForm):
    """US11 #40: Django's AuthenticationForm with the email as the
    username. Every failure (unknown email, wrong password, inactive
    account) shows the same message, so it never says whether an email has
    an account."""

    error_messages = {
        "invalid_login": SIGN_IN_ERROR,
        "inactive": SIGN_IN_ERROR,
    }

    username = UsernameField(
        label="Email",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
    )

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()

    def clean(self):
        try:
            return super().clean()
        except ValidationError:
            email = self.cleaned_data.get("username")
            password = self.cleaned_data.get("password")
            if email and password:
                user = User.objects.filter(
                    username__iexact=email, is_active=False
                ).first()
                if user is not None and user.check_password(password):
                    raise ValidationError(SUSPENDED_ERROR, code="suspended")
            raise


class StaffSignInForm(AdminAuthenticationForm):
    """US39 #113: the admin's sign-in form, asking for the email like the
    site's sign-in (US11). Django's AdminAuthenticationForm still refuses
    any account that is not active staff, with the same message for a
    wrong password and for an account that is not staff."""

    error_messages = {
        **AdminAuthenticationForm.error_messages,
        "invalid_login": "Enter the email and password of a staff account.",
    }

    username = UsernameField(
        label="Email",
        widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}),
    )

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class DeleteAccountForm(forms.Form):
    """US12 #41: confirm deleting the account by entering the password."""

    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise ValidationError("The password is incorrect.")
        return password


# ---- US30 #92: display name ----

DISPLAY_NAME_MIN_LENGTH = 3
NAME_REQUIRED = "Enter a display name."
NAME_TOO_SHORT = f"Use at least {DISPLAY_NAME_MIN_LENGTH} characters."
NAME_TOO_LONG = f"Use at most {DISPLAY_NAME_MAX_LENGTH} characters."
NAME_OTHER_CHARACTERS = (
    "Use only letters (A to Z), numbers, spaces, dots (.), dashes (-) "
    "and underscores (_)."
)
NAME_CONTAINS_EMAIL = (
    "A display name can't contain an email address. Other riders see this name."
)
NAME_IS_EMAIL_START = (
    "Choose a name that isn't the start of your email address. "
    "Other riders see this name."
)
NAME_NEEDS_LETTER = "Include at least one letter or number."
NAME_RESERVED = "That name is reserved. Choose another one."
NAME_TAKEN = "That display name is already taken. Choose another one."

# ASCII only, so a look-alike letter (Cyrillic "А") can't copy another
# rider's "Alex" past the case-insensitive uniqueness check.
ALLOWED_NAME = re.compile(r"[A-Za-z0-9 ._-]+")
HAS_LETTER_OR_NUMBER = re.compile(r"[A-Za-z0-9]")
# Bug #141: a name containing one of these words is refused, so nobody can
# pose as the site or its staff ("TaxiScope Support", "Admin Team"). Whole
# words only, so "Badminton Fan" or "Stafford" are fine; see is_reserved().
RESERVED_WORDS = frozenset(
    {
        "admin",
        "administrator",
        "moderator",
        "mod",
        "staff",
        "support",
        "system",
        "official",
        "taxiscope",
    }
)
# The site's own name is refused anywhere, even inside a word
# ("MyTaxiscope"): no ordinary name contains it.
SITE_NAME = "taxiscope"
# A name's words: split at spaces, dots, dashes and underscores, at a change
# from lower case to capitals ("AdminTeam", "NYCStaff") and between letters
# and digits ("admin1").
NAME_WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+")


def is_reserved(name):
    """True if the name contains a reserved word (or its plural with "s")
    ignoring capitals: as a word of its own, spelled out in single letters
    ("A.D.M.I.N", "A D M I N"), or the site's name anywhere ("Taxi Scope",
    "MyTaxiscope"). Longer words are never joined up, so "Mo D" is fine."""
    words = [word.lower() for word in NAME_WORD.findall(name)]
    if SITE_NAME in "".join(words):
        return True
    # Each word, and each stretch of a run of single letters joined up.
    candidates = set(words)
    letters = []
    for word in words + [""]:  # "" ends the last run
        if len(word) == 1:
            letters.append(word)
            continue
        spelled = "".join(letters)
        candidates.update(
            spelled[i:j]
            for i in range(len(spelled))
            for j in range(i + 1, len(spelled) + 1)
        )
        letters = []
    return any(
        word in RESERVED_WORDS or word.removesuffix("s") in RESERVED_WORDS
        for word in candidates
    )


# Bug #150: names that differ only in these characters (and in capitals) are
# the same name, so "Tester Four." can't pass as another rider's "Tester
# Four". Chosen by Shyam, PO to confirm; see docs/decisions.md.
NAME_IGNORED_CHARACTERS = " ._-"


def name_key(name):
    """The name as compared with other riders' names."""
    key = name.lower()
    for character in NAME_IGNORED_CHARACTERS:
        key = key.replace(character, "")
    return key


def name_key_expression():
    """name_key() of Profile.display_name, worked out in the database."""
    expression = Lower("display_name")
    for character in NAME_IGNORED_CHARACTERS:
        expression = Replace(expression, Value(character), Value(""))
    return expression


class DisplayNameForm(forms.Form):
    """US30 #92: the name other riders see, set and changed on My account."""

    display_name = forms.CharField(
        label="Display name",
        error_messages={"required": NAME_REQUIRED},
        help_text=f"{DISPLAY_NAME_MIN_LENGTH} to {DISPLAY_NAME_MAX_LENGTH} "
        "characters: letters, numbers, spaces, dots, dashes and underscores.",
        widget=forms.TextInput(
            attrs={"maxlength": str(DISPLAY_NAME_MAX_LENGTH), "autocomplete": "off"}
        ),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        self.profile = Profile.objects.filter(user=user).first()
        if self.profile is not None:
            kwargs.setdefault("initial", {"display_name": self.profile.display_name})
        super().__init__(*args, **kwargs)

    def clean_display_name(self):
        # The field has already trimmed it; runs of spaces become one.
        name = re.sub(" {2,}", " ", self.cleaned_data["display_name"])
        if "@" in name:
            raise forms.ValidationError(NAME_CONTAINS_EMAIL)
        if len(name) < DISPLAY_NAME_MIN_LENGTH:
            raise forms.ValidationError(NAME_TOO_SHORT)
        if len(name) > DISPLAY_NAME_MAX_LENGTH:
            raise forms.ValidationError(NAME_TOO_LONG)
        if not ALLOWED_NAME.fullmatch(name):
            raise forms.ValidationError(NAME_OTHER_CHARACTERS)
        if not HAS_LETTER_OR_NUMBER.search(name):
            raise forms.ValidationError(NAME_NEEDS_LETTER)
        if is_reserved(name):
            raise forms.ValidationError(NAME_RESERVED)
        if name.lower() == self.user.email.split("@")[0].lower():
            raise forms.ValidationError(NAME_IS_EMAIL_START)
        taken = (
            Profile.objects.annotate(key=name_key_expression())
            .filter(key=name_key(name))
            .exclude(user=self.user)
        )
        if taken.exists():
            raise forms.ValidationError(NAME_TAKEN)
        return name

    def save(self):
        """Create or change the name. Returns None if someone else took it
        meanwhile; the database's case-insensitive unique index decides."""
        try:
            with transaction.atomic():
                profile, _ = Profile.objects.update_or_create(
                    user=self.user,
                    defaults={"display_name": self.cleaned_data["display_name"]},
                )
                return profile
        except IntegrityError:
            self.add_error("display_name", NAME_TAKEN)
            return None
