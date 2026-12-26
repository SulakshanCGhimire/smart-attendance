from datetime import date
from app.models.user import get_user_by_student_id, get_user_by_id, set_user_password
from app.models.attendance import get_logs_for_user, get_log_for_user_on_date
from app.utils.security import check_password, hash_password, generate_student_jwt
from app.utils.attendance_helpers import format_log_time_and_late_flag


def authenticate_student(student_id: str, password: str):
    """
    Validates a student's login credentials and returns a JWT if successful.
    Returns (token, must_change_password, error_message).
    """
    if not student_id or not password:
        return None, False, "Student ID and password are required."

    user = get_user_by_student_id(student_id)

    if not user:
        return None, False, "Invalid credentials."

    if not user.get('password_hash'):
        return None, False, "No password set for this account yet. Please contact your admin."

    if not check_password(password, user['password_hash']):
        return None, False, "Invalid credentials."

    token = generate_student_jwt(user['id'], user['student_id'])
    must_change = bool(user.get('must_change_password', False))
    return token, must_change, None


def change_student_password(user_id: int, current_password: str, new_password: str):
    """
    Validates current password and updates to new password, clearing must_change_password.
    Returns (success_boolean, error_message).
    """
    if not current_password or not new_password:
        return False, "Current password and new password are required."

    if len(new_password) < 6 or len(new_password) > 128:
        return False, "New password must be between 6 and 128 characters."

    if current_password == new_password:
        return False, "New password cannot be the same as current password."

    user = get_user_by_id(user_id)
    if not user:
        return False, "Student account not found."

    full_user = get_user_by_student_id(user['student_id'])
    if not full_user or not check_password(current_password, full_user['password_hash']):
        return False, "Current password is incorrect."

    new_hash = hash_password(new_password)
    success = set_user_password(user_id, new_hash, must_change_password=False)
    if not success:
        return False, "Failed to update password."

    return True, None


def get_student_profile(user_id: int):
    """Returns a student's public profile info (no password hash)."""
    return get_user_by_id(user_id)


def get_attendance_report(user_id: int, start_date=None, end_date=None):
    """
    Builds a full attendance report for one student: a per-day log list
    (formatted for display, with Present/Late/Absent status already
    resolved) plus summary counts.
    """
    user = get_user_by_id(user_id)
    if not user:
        return None, "User not found."

    try:
        if start_date:
            date.fromisoformat(start_date)
        if end_date:
            date.fromisoformat(end_date)
    except (ValueError, TypeError):
        return None, "Invalid date format. Use YYYY-MM-DD."

    logs = get_logs_for_user(user_id, start_date, end_date)

    formatted_logs = []
    late_count = 0

    for log in logs:
        formatted_time, is_late = format_log_time_and_late_flag(log['log_time'])
        formatted_logs.append({
            "date": log['log_date'].strftime('%Y-%m-%d'),
            "display_date": log['log_date'].strftime('%b %d, %Y'),
            "time": formatted_time,
            "status": "Late" if is_late else "Present"
        })
        if is_late:
            late_count += 1

    present_count = len(formatted_logs)
    on_time_count = present_count - late_count

    # Registration date - used as a floor, so the range never counts days
    # before the student even existed in the system.
    registration_date = user['created_at']
    if isinstance(registration_date, str):
        reg_date_only = date.fromisoformat(registration_date.split()[0])
    else:
        reg_date_only = registration_date.date() if hasattr(registration_date, 'date') else registration_date

    range_start = date.fromisoformat(start_date) if start_date else reg_date_only
    range_start = max(range_start, reg_date_only)

    range_end = date.fromisoformat(end_date) if end_date else date.today()
    range_end = min(range_end, date.today())

    if range_start > range_end:
        range_days = 0
        attendance_percentage = 0.0
    else:
        range_days = (range_end - range_start).days + 1
        attendance_percentage = round((present_count / range_days) * 100, 1) if range_days > 0 else 0.0

    report = {
        "student": {
            "full_name": user['full_name'],
            "student_id": user['student_id'],
            "department": user['department'],
        },
        "summary": {
            "total_present": present_count,
            "on_time": on_time_count,
            "late": late_count,
            "range_days": range_days,
            "attendance_percentage": attendance_percentage,
            "registered_on": reg_date_only.isoformat(),
        },
        "logs": formatted_logs,
    }

    return report, None


def check_attendance_on_date(user_id: int, target_date_str: str):
    """
    Checks whether a student was present (and if so, whether late) on one
    specific date. target_date_str should be 'YYYY-MM-DD'.
    Returns (result_dict, error_message).
    """
    try:
        target_date = date.fromisoformat(target_date_str)
    except (ValueError, TypeError):
        return None, "Invalid date format. Use YYYY-MM-DD."

    log = get_log_for_user_on_date(user_id, target_date)

    if not log:
        return {
            "date": target_date_str,
            "present": False,
            "status": "Absent",
            "time": None
        }, None

    formatted_time, is_late = format_log_time_and_late_flag(log['log_time'])

    return {
        "date": target_date_str,
        "present": True,
        "status": "Late" if is_late else "Present",
        "time": formatted_time
    }, None
