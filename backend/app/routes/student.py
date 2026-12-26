from flask import Blueprint, request, jsonify
from app.services.student_service import (
    authenticate_student,
    change_student_password,
    get_student_profile,
    get_attendance_report,
    check_attendance_on_date,
)
from app.utils.security import student_token_required
from app import limiter

student_bp = Blueprint('student', __name__, url_prefix='/api/student')


@student_bp.route('/login', methods=['POST'])
@limiter.limit("5/minute")
def login():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Invalid JSON payload"}), 400

    student_id = data.get('student_id')
    password = data.get('password')

    token, must_change_password, error = authenticate_student(student_id, password)

    if error:
        return jsonify({"error": error}), 401

    return jsonify({
        "message": "Login successful",
        "token": token,
        "must_change_password": must_change_password
    }), 200


@student_bp.route('/me', methods=['GET'])
@student_token_required
def me():
    user_id = request.student['user_id']
    profile = get_student_profile(user_id)

    if not profile:
        return jsonify({"error": "Profile not found."}), 404

    return jsonify(profile), 200


@student_bp.route('/change-password', methods=['POST'])
@student_token_required
def change_password():
    user_id = request.student['user_id']
    data = request.get_json()

    if not data:
        return jsonify({"error": "Invalid JSON payload"}), 400

    current_password = data.get('current_password')
    new_password = data.get('new_password')

    success, error = change_student_password(user_id, current_password, new_password)
    if not success:
        return jsonify({"error": error}), 400

    return jsonify({"message": "Password changed successfully"}), 200


@student_bp.route('/attendance', methods=['GET'])
@student_token_required
def attendance():
    user_id = request.student['user_id']

    profile = get_student_profile(user_id)
    if profile and profile.get('must_change_password'):
        return jsonify({
            "error": "Password change required before accessing attendance records.",
            "must_change_password": True
        }), 403

    start_date = request.args.get('start_date')  # optional, YYYY-MM-DD
    end_date = request.args.get('end_date')       # optional, YYYY-MM-DD

    report, error = get_attendance_report(user_id, start_date, end_date)

    if error:
        status_code = 400 if "Invalid date" in error else 404
        return jsonify({"error": error}), status_code

    return jsonify(report), 200


@student_bp.route('/attendance/check', methods=['GET'])
@student_token_required
def attendance_check():
    user_id = request.student['user_id']

    profile = get_student_profile(user_id)
    if profile and profile.get('must_change_password'):
        return jsonify({
            "error": "Password change required before accessing attendance records.",
            "must_change_password": True
        }), 403

    target_date = request.args.get('date')

    if not target_date:
        return jsonify({"error": "Query parameter 'date' (YYYY-MM-DD) is required."}), 400

    result, error = check_attendance_on_date(user_id, target_date)

    if error:
        return jsonify({"error": error}), 400

    return jsonify(result), 200
