import os
import logging
from app import create_app
from app.models.admin import create_initial_admin
from app.utils.security import hash_password
from app.config import Config

app = create_app()


def setup_database():
    """Seeds an admin account if configured in environment."""
    admin_user = Config.ADMIN_USERNAME
    admin_pass = Config.ADMIN_PASSWORD
    if admin_user and admin_pass:
        create_initial_admin(admin_user, hash_password(admin_pass))
        logging.info("Admin account configured successfully.")
    else:
        logging.warning("ADMIN_USERNAME or ADMIN_PASSWORD missing from environment. Skipping admin account seeding.")


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    setup_database()
    debug = os.getenv('FLASK_DEBUG', 'false').lower() in ('true', '1', 't')
    host = os.getenv('FLASK_RUN_HOST', os.getenv('HOST', '127.0.0.1'))
    port = int(os.getenv('FLASK_RUN_PORT', os.getenv('PORT', 5000)))
    app.run(debug=debug, host=host, port=port)
