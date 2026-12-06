# TASK — Architecture & Database Design

## 1. System Overview

**TASK** is a lightweight, role-based project and task management web application built with Django, Django Templates, Bootstrap 5, and PostgreSQL.

It provides two strictly separated operational experiences backed by server-side role enforcement:

- **Admin Panel (`/admin-panel/`)**: Full control over users, projects, project memberships, tasks, deadlines, and progress tracking.
- **User Panel (`/dashboard/`, `/my-projects/`, `/my-tasks/`, `/change-password/`)**: Minimal interface for regular team members to view only their assigned projects and tasks, and update task status (`Not Started`, `In Progress`, `Completed`).

## 2. Application Modules

| App | Responsibility |
| --- | --- |
| `config` | Django settings (env-driven), root URL routing, WSGI/ASGI, logging, health-check integration |
| `accounts` | Authentication (login/logout), password changes, role decorators (`admin_required`, `regular_user_required`), Admin user CRUD & password resets |
| `projects` | `Project` and `ProjectMembership` models, Admin project/member management, User `My Projects` views |
| `tasks` | `Task` model, Admin dashboard & task management, User dashboard & `My Tasks` status updates, `/health/` endpoint |

## 3. Entity-Relationship Model

- **User (`django.contrib.auth.models.User`)**
  - Uses Django's built-in authentication model and PBKDF2 password hashing.
  - Admin role: `is_staff=True` or `is_superuser=True`.
  - Regular User role: `is_staff=False` and `is_superuser=False`.
- **Project (`projects_project`)**
  - `id` (PK), `name`, `description`, `start_date`, `deadline`, `created_by` (FK -> User), `created_at`.
- **ProjectMembership (`projects_projectmembership`)**
  - `id` (PK), `project` (FK -> Project), `user` (FK -> User), `added_at`.
  - Unique constraint on `(project, user)`.
- **Task (`tasks_task`)**
  - `id` (PK), `title`, `description`, `project` (FK -> Project), `assigned_to` (FK -> User), `priority` (`LOW`/`MEDIUM`/`HIGH`), `status` (`NOT_STARTED`/`IN_PROGRESS`/`COMPLETED`), `deadline`, `created_by` (FK -> User), `created_at`, `updated_at`.
  - Domain invariant: `Task.assigned_to` must have a `ProjectMembership` in `Task.project` (validated on model `clean()`, form validation, and view layer).

## 4. Security Model

- No self-registration route exists; only Admin creates accounts.
- `@login_required` protects all application pages (except `/login/` and `/health/`).
- `@admin_required` enforces `is_staff or is_superuser` on all `/admin-panel/*` views and returns HTTP `403 Forbidden` to regular users.
- Regular user queries are strictly scoped to `request.user` (`assigned_to=request.user` or `memberships__user=request.user`); unauthorized object access returns `403 Forbidden` or `404`.
- All state-changing operations use POST forms with Django CSRF protection.
