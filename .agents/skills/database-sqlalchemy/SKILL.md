---
name: database-sqlalchemy
description: Background on the SQLAlchemy models and Flask-Migrate/Alembic setup backing this app. Load when changing app/models.py, writing queries, or touching migrations.
user-invocable: false
---

# Knowledge Base: Database with SQLAlchemy & Flask-Migrate

## What are SQLAlchemy and Flask-Migrate?

1.  **SQLAlchemy**: It is a powerful and widely-used **Object-Relational Mapper (ORM)** for Python. An ORM allows you to interact with your database using high-level Python objects (called "models") instead of writing raw SQL queries. This makes your code more readable, portable across different database systems (like SQLite, PostgreSQL, etc.), and less prone to SQL injection vulnerabilities.

2.  **Flask-Migrate**: This is a Flask extension that handles SQLAlchemy database migrations using **Alembic**. As your application evolves, you'll need to change your database schema (e.g., add a new table or a new column to an existing table). Migrations provide a structured, version-controlled way to apply these changes to your database without losing existing data.

## How are they used in this App?

This application uses SQLAlchemy to define the structure of its data and Flask-Migrate to manage schema changes. The default database is SQLite, which is a simple file-based database perfect for self-hosted applications.

### Database Models

The application would define several models to represent its data, such as:

- `User`: Stores user account information like username, hashed password, and their Apple ID credentials.
- `Device`: Stores information about a tracked device, including its name, ID, last known location, battery level, etc. It would have a relationship to the `User` model.
- `Geofence`: Stores the coordinates and radius of a geofenced area, linked to one or more devices.
- `Alert`: Stores a history of generated notifications for users.

### Migrations

When a developer changes one of these models (e.g., adding a `last_seen_local` field to the `Device` model), they would use Flask-Migrate to generate a new migration script.

- `flask db migrate -m "Add local last seen timestamp"`: This command compares the current models against the database schema and generates a script with the necessary changes.
- `flask db upgrade`: This command applies the latest migration script to the database, updating its structure.

The `README.md` mentions that for Docker deployments, `flask db stamp head` is used. This command tells Alembic to "stamp" the database with the latest migration version without actually running the migrations, assuming the database schema is already up-to-date. This is a common strategy in Docker environments where the database volume might persist across container restarts with updated code.

### Example: A Simplified User Model

Here is a simplified example of what the `User` model might look like in this application.

```python
from app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True)
    password_hash = db.Column(db.String(256))
    
    # Relationship to devices
    devices = db.relationship('Device', backref='owner', lazy='dynamic')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
```

In this example:
- The `User` class inherits from `db.Model`, the base class for all models in Flask-SQLAlchemy.
- It also inherits from `UserMixin` to get the properties required by Flask-Login (e.g., `is_authenticated`).
- `db.Column` defines a database column and its data type.
- `db.relationship` defines the one-to-many link between a user and their devices.
- `set_password` and `check_password` methods handle password hashing for security.