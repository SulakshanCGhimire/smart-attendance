import re
import secrets
import string
from app.models.user import create_user
from app.utils.security import hash_password

STUDENT_ID_REGEX = re.compile(r'^[a-zA-Z0-9_-]{2,50}$')
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')


def validate_student_data(data: dict, is_edit: bool = False):
    """Validates student payload fields and formats."""
    student_id = data.get('student_id')
    full_name = data.get('full_name')
    department = data.get('department')
    email = data.get('email')

    if not student_id or not str(student_id).strip():
        return "Student ID is required."
    student_id_str = str(student_id).strip()
    if not STUDENT_ID_REGEX.match(student_id_str):
        return "Student ID must be 2-50 alphanumeric characters (hyphens and underscores allowed)."

    if not full_name or not str(full_name).strip():
        return "Full name is required."
    full_name_str = str(full_name).strip()
    if len(full_name_str) < 2 or len(full_name_str) > 100:
        return "Full name must be between 2 and 100 characters."

    if not department or not str(department).strip():
        return "Department is required."
    department_str = str(department).strip()
    if len(department_str) < 2 or len(department_str) > 100:
        return "Department must be between 2 and 100 characters."

    if not email or not str(email).strip():
        return "Email is required."
    email_str = str(email).strip()
    if len(email_str) > 100 or not EMAIL_REGEX.match(email_str):
        return "Invalid email format (maximum 100 characters)."

    password = data.get('password')
    if password is not None and str(password) != '':
        pass_str = str(password)
        if len(pass_str) < 6 or len(pass_str) > 128:
            return "Password must be between 6 and 128 characters."

    if not is_edit:
        db_id = data.get('db_id')
        if db_id is not None and db_id != '':
            try:
                db_id_int = int(db_id)
                if db_id_int <= 0:
                    return "Database ID must be a positive number."
            except (ValueError, TypeError):
                return "Database ID must be a valid number."

    return None


def generate_temp_password(length: int = 10) -> str:
    """Generates a secure, random temporary password."""
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def register_student(data: dict):
    """
    Validates payload and registers a student.
    Returns (user_id, temporary_password, error_message).
    """
    error = validate_student_data(data, is_edit=False)
    if error:
        return None, None, error

    db_id = data.get('db_id')
    db_id = int(db_id) if db_id else None

    raw_password = data.get('password')
    if not raw_password:
        raw_password = generate_temp_password(10)

    password_hash = hash_password(raw_password)

    user_id = create_user(
        str(data['student_id']).strip(),
        str(data['full_name']).strip(),
        str(data['department']).strip(),
        str(data['email']).strip(),
        db_id,
        password_hash,
        must_change_password=True
    )

    if not user_id:
        return None, None, "Student ID, Email, or Database ID already exists in the system."

    return user_id, raw_password, None
