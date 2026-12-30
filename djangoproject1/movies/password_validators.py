from django.core.exceptions import ValidationError


class UppercaseCharacterValidator:
    def validate(self, password, user=None):
        if not any(character.isupper() for character in password):
            raise ValidationError(
                'Password must contain at least one uppercase letter.',
                code='password_no_uppercase',
            )

    def get_help_text(self):
        return 'Your password must contain at least one uppercase letter.'


class NumberCharacterValidator:
    def validate(self, password, user=None):
        if not any(character.isdigit() for character in password):
            raise ValidationError(
                'Password must contain at least one number.',
                code='password_no_number',
            )

    def get_help_text(self):
        return 'Your password must contain at least one number.'