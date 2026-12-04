---
name: flask-backend
description: Background on how this project's Flask backend is organised - the application factory, blueprints and their URL prefixes, request hooks. Load when working on routes, blueprints, or app startup.
user-invocable: false
---

# Knowledge Base: Flask Backend

## What is Flask?

Flask is a "micro" web framework for Python. The term "micro" doesn't mean that it's lacking in functionality, but rather that its core is simple and extensible. It doesn't make many decisions for you, such as which database to use or what template engine to choose. This gives developers the flexibility to plug in the libraries and tools that are best suited for their project.

### Core Concepts

- **Routing**: Flask uses decorators (`@app.route('/path')`) to map URLs to the Python functions that should handle them.
- **Request Object**: Within a view function, the global `request` object provides access to incoming request data, such as form data, query parameters, and headers.
- **Response**: A view function must return a response. This can be a simple string of HTML, a `Response` object, or the output of a template rendering function.
- **Templates**: While Flask doesn't mandate a template engine, it's most commonly used with **Jinja2**. This allows you to write HTML files with placeholders for dynamic data and logic.
- **Blueprints**: As an application grows, you can organize it into **Blueprints**. Each Blueprint is like a mini-application that can have its own routes, templates, and static files.

## How is it used in this App?

Flask is the backbone of the `findmy-multiuser` web application. It handles all the server-side logic:

1.  **Serving the Web Interface**: It serves the HTML, CSS, and JavaScript files that make up the user interface.
2.  **User Management**: It manages user registration, login, and sessions using extensions like Flask-Login.
3.  **API Endpoints**: It provides a RESTful API for the companion Android app to communicate with. This includes endpoints for authentication (`/auth-api/generate_token`) and for reporting locally scanned devices (`/api/scanner/report`).
4.  **Device and Data Management**: It handles business logic for adding devices, fetching location data via `FindMy.py`, managing geofences, and triggering alerts.
5.  **Rendering Dynamic Content**: It uses a template engine (likely Jinja2) to render pages with user-specific data, such as their list of devices or their alert history.

The project structure likely uses Blueprints to organize routes for different features (e.g., `auth`, `api`, `main`).

### Example: A Basic Flask Route

A simplified example of a route for the main dashboard page might look like this in a file like `app/main/routes.py`:

```python
from flask import render_template, flash, redirect, url_for
from flask_login import login_required, current_user
from app.main import bp # 'bp' would be a Blueprint instance
from app.models import Device

@bp.route('/')
@bp.route('/dashboard')
@login_required # This decorator ensures only logged-in users can access this page
def dashboard():
    """
    Renders the main dashboard page, which might be the map view.
    """
    # The actual map data is likely loaded via JavaScript/AJAX,
    # but the initial page is served by Flask.
    return render_template('index.html', title='Dashboard')

```

This code defines a route for the root URL (`/`). The `@login_required` decorator from Flask-Login protects the page, redirecting anonymous users to the login screen. It then renders the main `index.html` template.