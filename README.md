
# TASK — Simple Role-Based Project & Task Management System

## 1. Project INTRODUCTION

**TASK** is a lightweight, role-based project and task management web application built with Python and Django. It is designed as a clean internal company tool with two strictly separated interfaces:

- **Admin Panel**: Manage users, projects, project memberships, task assignments, priorities, and deadlines.
- **User Panel**: View assigned projects and tasks, and update task progress (`Not Started`, `In Progress`, `Completed`).

---

## 2. Features

### Admin Panel
- Secure role-protected login (regular users cannot access admin routes).
- Full user management: create accounts, assign roles, edit profiles, reset passwords, activate/deactivate accounts, and delete users (no public self-registration).
- Project management: create, edit, view, and delete projects with unique IDs, start dates, and deadlines.
- Project membership management: assign multiple users to a project, remove users, and inspect projects per user.
- Task management: create tasks assigned strictly to members of the target project, set priorities (`Low`, `Medium`, `High`) and deadlines, track progress, and spot overdue tasks.

### User Panel
- Minimal dashboard showing assigned project count and task status breakdown.
- **My Projects**: view only projects where the user is a member.
- **My Tasks**: view only tasks assigned to the logged-in user and update status (`Not Started`, `In Progress`, `Completed`).
- **Change Password**: self-service password update for authenticated users.

### Operational & Deployment Readiness
- Environment-variable configuration for secrets, debug mode, allowed hosts, and PostgreSQL.
- Built-in `/health/` endpoint verifying application and database connectivity.
- Console logging and WhiteNoise static file serving.

---

## 3. Technology Stack

- **Backend**: Python 3.12+, Django 6.x
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Database**: PostgreSQL (via `psycopg[binary]`)
- **Authentication**: Django Authentication System

---

## 4. Project Structure

```text
task-app/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── views.py
│   ├── wsgi.py
│   └── asgi.py
├── accounts/
├── projects/
├── tasks/
├── templates/
│   ├── base.html
│   ├── 403.html
│   ├── 404.html
│   ├── authentication/
│   ├── admin/
│   └── user/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
└── docs/
    └── architecture.md
```

---

## 5. Python Installation Requirements (Ubuntu / Linux)

Ensure Python 3.12+ and `venv` support are installed:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
python3 --version
```

---

## 6. Virtual Environment Setup

Navigate into the project directory and create a virtual environment:

```bash
cd task-app
python3 -m venv venv
source venv/bin/activate
```

---

## 7. Dependency Installation

Upgrade `pip` and install required packages:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 8. Environment Variable Configuration

Copy `.env.example` to `.env` and update the values with your secrets and database credentials:

```bash
cp .env.example .env
nano .env
```

Generate a strong Django secret key:

```bash
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Example `.env` values:

```env
DJANGO_SECRET_KEY=<generated-secret-key>
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_ENGINE=django.db.backends.postgresql
DB_NAME=task_db
DB_USER=task_user
DB_PASSWORD=<strong-db-password>
DB_HOST=127.0.0.1
DB_PORT=5432

DJANGO_LOG_LEVEL=INFO
```

---

## 9. PostgreSQL Setup (Ubuntu / Linux)

Install PostgreSQL and create the database and user:

```bash
sudo apt install -y postgresql postgresql-contrib
sudo systemctl enable --now postgresql
```

Open the PostgreSQL shell:

```bash
sudo -u postgres psql
```

Run the following SQL commands (replace `<strong-db-password>` with the password from your `.env` file):

```sql
CREATE DATABASE task_db;
CREATE USER task_user WITH PASSWORD '<strong-db-password>';
ALTER ROLE task_user SET client_encoding TO 'utf8';
ALTER ROLE task_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE task_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE task_db TO task_user;
\c task_db
GRANT ALL ON SCHEMA public TO task_user;
\q
```

---

## 10. Database Migration Commands

Apply Django database migrations and collect static files:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
```

---

## 11. Creating the Initial Admin Account

Create the root Admin account using Django's `createsuperuser` command:

```bash
python manage.py createsuperuser
```

Follow the prompts to set the admin username, optional email, and password. Any user created with `createsuperuser` (`is_staff=True`, `is_superuser=True`) has full access to the Admin Panel.

---

## 12. Running the Application Locally

Start the Django development server:

```bash
python manage.py runserver 0.0.0.0:8000
```

Open the application in your browser:

- **Login**: `http://127.0.0.1:8000/login/`
- **Health Check**: `http://127.0.0.1:8000/health/`

For production WSGI execution on Linux:

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000
```

---

## 13. Running Tests

Run the full test suite using your configured database:

```bash
python manage.py test -v 2
```

To run tests quickly against an isolated in-memory SQLite database without a local PostgreSQL instance:

```bash
DB_ENGINE=django.db.backends.sqlite3 DJANGO_DEBUG=True python manage.py test -v 2
```
