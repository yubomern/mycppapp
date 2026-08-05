import secrets
import string

def generate_strong_password(length=16, include_uppercase=True, include_digits=True, include_special_chars=True):
    """
    Generates a strong, random password.

    Args:
        length (int): The desired length of the password.
        include_uppercase (bool): Whether to include uppercase letters.
        include_digits (bool): Whether to include digits.
        include_special_chars (bool): Whether to include special characters.

    Returns:
        str: The generated strong password.
    """
    characters = string.ascii_lowercase
    if include_uppercase:
        characters += string.ascii_uppercase
    if include_digits:
        characters += string.digits
    if include_special_chars:
        characters += string.punctuation

    if not characters:
        raise ValueError("At least one character type must be included for password generation.")

    password = ''.join(secrets.choice(characters) for _ in range(length))
    return password

# Example usage:
password_length = 12
strong_password = generate_strong_password(password_length)
print(f"Generated strong password: {strong_password}")

# Example with specific criteria:
custom_password = generate_strong_password(length=10, include_uppercase=False, include_special_chars=False)
print(f"Custom password (no uppercase/special chars): {custom_password}")