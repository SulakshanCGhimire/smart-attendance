from flask import Blueprint, request, jsonify
from app.services.user_service import register_student, validate_student_data
from app.models.user import get_all_users, update_user, delete_user, set_user_password
from app.utils.security import token_required, hash_password

users_bp = Blueprint('users', __name__, url_prefix='/api/users')


@users_bp.route('/register', methods=['POST'])
@token_required
def register():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Invalid JSON payload"}), 400

    user_id, temporary_password, error = register_student(data)

    if error:
        return jsonify({"error": error}), 400

    return jsonify({
        "message": "Student registered successfully",
        "user_id": user_id,
        "temporary_password": temporary_password
    }), 201


@users_bp.route('/', methods=['GET'])
@token_required
def get_users():
    users = get_all_users()
    return jsonify(users), 200


@users_bp.route('/<int:user_id>', methods=['PUT'])
@token_required
def edit_user(user_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid JSON payload"}), 400

    error = validate_student_data(data, is_edit=True)
    if error:
        return jsonify({"error": error}), 400

    student_id = str(data.get('student_id')).strip()
    full_name = str(data.get('full_name')).strip()
    department = str(data.get('department')).strip()
    email = str(data.get('email')).strip()
    new_password = data.get('password')

    success = update_user(user_id, student_id, full_name, department, email)
    if not success:
        return jsonify({"error": "Failed to update user. Duplicate ID or Email?"}), 400

    if new_password:
        password_hash = hash_password(str(new_password))
        if not set_user_password(user_id, password_hash, must_change_password=True):
            return jsonify({"message": "User updated, but password reset failed."}), 200

    return jsonify({"message": "User updated successfully"}), 200


@users_bp.route('/<int:user_id>', methods=['DELETE'])
@token_required
def remove_user(user_id):
    success = delete_user(user_id)
    if success:
        return jsonify({"message": "User deleted successfully"}), 200
    else:
        return jsonify({"error": "Failed to delete user"}), 400
