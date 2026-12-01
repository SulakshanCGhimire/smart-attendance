from app.utils.db import get_db_connection
import pymysql


def create_user(student_id: str, full_name: str, department: str, email: str,
                db_id: int = None, password_hash: str = None, must_change_password: bool = True):
    """Inserts a new student into the database and returns their ID."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            if db_id:
                sql = """
                    INSERT INTO users (id, student_id, full_name, department, email, password_hash, must_change_password) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                cursor.execute(sql, (db_id, student_id, full_name, department, email, password_hash, 1 if must_change_password else 0))
            else:
                sql = """
                    INSERT INTO users (student_id, full_name, department, email, password_hash, must_change_password) 
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                cursor.execute(sql, (student_id, full_name, department, email, password_hash, 1 if must_change_password else 0))
            user_id = cursor.lastrowid if not db_id else db_id
        connection.commit()
        return user_id
    except pymysql.err.IntegrityError:
        return None
    finally:
        connection.close()


def get_all_users():
    """Retrieves all users from the database."""
    connection = get_db_connection()
    try:
        with connection.cursor(pymysql.cursors.DictCursor) as cursor:
            sql = "SELECT id, student_id, full_name, department, email, created_at, must_change_password FROM users ORDER BY created_at DESC"
            cursor.execute(sql)
            users = cursor.fetchall()
            for user in users:
                if user.get('created_at'):
                    user['created_at'] = user['created_at'].strftime("%Y-%m-%d %H:%M:%S")
                user['must_change_password'] = bool(user.get('must_change_password', 0))
        return users
    except Exception as e:
        print(f"Error fetching users: {e}")
        return []
    finally:
        connection.close()


def get_user_by_student_id(student_id: str):
    """Fetches a single user by their student_id, including password_hash and must_change_password."""
    connection = get_db_connection()
    try:
        with connection.cursor(pymysql.cursors.DictCursor) as cursor:
            sql = "SELECT id, student_id, full_name, department, email, password_hash, created_at, must_change_password FROM users WHERE student_id = %s"
            cursor.execute(sql, (student_id,))
            return cursor.fetchone()
    finally:
        connection.close()


def get_user_by_id(user_id: int):
    """Fetches a single user's public profile by their internal DB id."""
    connection = get_db_connection()
    try:
        with connection.cursor(pymysql.cursors.DictCursor) as cursor:
            sql = "SELECT id, student_id, full_name, department, email, created_at, must_change_password FROM users WHERE id = %s"
            cursor.execute(sql, (user_id,))
            user = cursor.fetchone()
            if user and user.get('created_at'):
                user['created_at'] = user['created_at'].strftime("%Y-%m-%d %H:%M:%S")
            if user and 'must_change_password' in user:
                user['must_change_password'] = bool(user['must_change_password'])
            return user
    finally:
        connection.close()


def set_user_password(user_id: int, password_hash: str, must_change_password: bool = False):
    """Sets/updates a student's password hash and updates must_change_password."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE users SET password_hash = %s, must_change_password = %s WHERE id = %s",
                (password_hash, 1 if must_change_password else 0, user_id)
            )
        connection.commit()
        return True
    except Exception as e:
        print(f"Error setting user password: {e}")
        return False
    finally:
        connection.close()


def update_user(user_id: int, student_id: str, full_name: str, department: str, email: str):
    """Updates an existing student in the database."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            sql = """
                UPDATE users 
                SET student_id = %s, full_name = %s, department = %s, email = %s
                WHERE id = %s
            """
            cursor.execute(sql, (student_id, full_name, department, email, user_id))
        connection.commit()
        return True
    except pymysql.err.IntegrityError:
        return False
    except Exception as e:
        print(f"Error updating user: {e}")
        return False
    finally:
        connection.close()


def delete_user(user_id: int):
    """Deletes a user and their associated face encodings from the database."""
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM face_encodings WHERE user_id = %s", (user_id,))
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
        connection.commit()
        return True
    except Exception as e:
        print(f"Error deleting user: {e}")
        return False
    finally:
        connection.close()
