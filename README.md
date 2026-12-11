## Live Demo

- **Frontend (Vercel):** https://event-ticket-booking-system-flame.vercel.app
- **Backend API (Render + PostgreSQL):** https://eventpass-api-rh56.onrender.com
- **Demo Admin:** `admin` / `AdminPass123!`
- **Demo User:** `demo_user` / `UserPass123!`

> *Note: The backend is hosted on Render's free tier, so the very first request after 15 minutes of inactivity may take ~30–50 seconds to wake up.*

# EventPass — Event Ticket Booking System

A full-stack **Event Ticket Booking System** built with **Django**, **Django REST Framework**, **SimpleJWT**, and a **React + Vite + Tailwind CSS** single-page application. Developed using strict **Red–Green–Refactor TDD**, a **SOLID service layer**, and **transactional concurrency safety** (`transaction.atomic()` + `select_for_update()`).

---

## Table of Contents

1. [Features](#features)
2. [Tech Stack](#tech-stack)
3. [Architecture Highlights](#architecture-highlights)
4. [API Endpoints & Business Rules](#api-endpoints--business-rules)
5. [Local Setup & Run Instructions](#local-setup--run-instructions)
6. [Running the Test Suite](#running-the-test-suite)
7. [Test Report Summary](#test-report-summary)
8. [Screenshots](#screenshots)
9. [My AI Usage](#my-ai-usage)

---

## Features

- **JWT Authentication & Role-Based Access Control**:
  - User registration (`POST /api/auth/register`) with unique username/email enforcement, Django password validation, and prevention of admin self-escalation.
  - JWT login (`POST /api/auth/login`) returning `access` and `refresh` tokens along with user metadata and resolved `role` (`"admin"` or `"user"`).
- **Upcoming Events & Search/Filtering**:
  - Lists only upcoming events (`date_time > now`) across four categories: `concert`, `conference`, `sports`, and `theatre`.
  - Multi-parameter filtering (`GET /api/events/search`) by partial `name`, partial `venue`, `category`, `start_date`/`end_date`, and `min_price`/`max_price` with `400` validation errors on malformed parameters.
- **Concurrency-Safe Ticket Booking & Seat Inventory**:
  - Row-locked ticket reservation (`POST /api/events/:id/book`) that snapshots `total_price = ticket_price * tickets` at booking time, decrements `seats_available`, and prevents overselling or booking past events.
  - Admin seat top-up (`POST /api/events/:id/add-seats`) with strict whole-number validation (rejecting booleans, floats, strings, and `<= 0`).
- **My Bookings & Cancellation**:
  - Authenticated users can view their personal booking history (`GET /api/bookings/me`) ordered newest-first with nested `event_details` and a computed `can_cancel` flag.
  - Booking owners can cancel confirmed upcoming bookings (`POST /api/bookings/:id/cancel`), atomically restoring tickets back to `event.seats_available`.
- **Responsive React SPA**:
  - Auth pages (`/login`, `/register`), Events Dashboard (`/`) with live Booking Modal and Sold Out state, My Bookings (`/my-bookings`) with inline cancellation confirmation, and Admin Panel (`/admin`) for event CRUD and seat management.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.13, Django 6.1, Django REST Framework, `djangorestframework-simplejwt`, `django-cors-headers`, SQLite |
| **Testing** | `pytest`, `pytest-django`, `pytest-cov` |
| **Frontend** | React 19, Vite 6, Tailwind CSS v4, `react-router-dom`, `axios`, `lucide-react` |

---

## Architecture Highlights

- **SOLID Service Layer**:
  - `AuthService` (`backend/accounts/services.py`), `EventService` (`backend/events/services.py`), and `BookingService` (`backend/bookings/services.py`) encapsulate business logic and persistence, keeping DRF views thin and focused on HTTP serialization/permissions.
  - Services accept injectable model/clock dependencies (`model`, `clock`) for deterministic testing.
- **Transactional Concurrency Safety**:
  - `BookingService.create_booking`, `BookingService.cancel_booking`, and `EventService.add_seats` execute inside `@transaction.atomic` with `select_for_update()` row locks on `Event` and `Booking` records to prevent race conditions and double-restores.
- **Strict Red–Green–Refactor TDD**:
  - Each backend module (`events` CRUD, JWT `accounts`, `events` search, `bookings` & seat addition, my bookings & cancellation) was implemented in Red → Green → Refactor cycles with pytest verification at every step.

---

## API Endpoints & Business Rules

All URLs support optional trailing slashes (`/?`). Protected routes require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register a regular user (`role="user"` forced; unique `username` & `email`). |
| `POST` | `/api/auth/login` | Public | Authenticate user and return `access`, `refresh`, and `user` (`id`, `username`, `email`, `role`). |
| `GET` | `/api/events` | Authenticated | List upcoming events (`date_time > now`). |
| `POST` | `/api/events` | Admin only | Create event (`event_code`, `name`, `venue`, `category`, `date_time`, `ticket_price`, `seats_available`). |
| `GET` | `/api/events/search` | Authenticated | Filter upcoming events by `name`, `venue`, `category`, `start_date`, `end_date`, `min_price`, `max_price`. |
| `GET` | `/api/events/:id` | Authenticated | Retrieve a single event by ID. |
| `PUT` / `PATCH` | `/api/events/:id` | Admin only | Update event details (unique `event_code` enforced across other events). |
| `DELETE` | `/api/events/:id` | Admin only | Delete an event (`400` if `ProtectedError` is raised). |
| `POST` | `/api/events/:id/add-seats` | Admin only | Atomically increment `seats_available` (`seats` must be a strict integer `>= 1`). |
| `POST` | `/api/events/:id/book` | Authenticated | Atomically book tickets (`tickets` strict integer `1..seats_available`), snapshot `total_price`. |
| `GET` | `/api/bookings/me` | Authenticated | List current user's bookings newest-first with `event_details` and `can_cancel`. |
| `POST` | `/api/bookings/:id/cancel` | Booking owner | Cancel a confirmed upcoming booking and restore `tickets` to `event.seats_available`. |

### Enforced Business Rules

- Unauthenticated requests to protected endpoints return `401 Unauthorized`; non-admin access to admin endpoints returns `403 Forbidden`.
- Past events (`date_time <= now`) are excluded from upcoming listings and cannot be booked (`400`).
- Booking `tickets > seats_available` or passing non-integer/boolean/float/string/zero/negative counts returns `400` without modifying `seats_available`.
- Only the booking owner can cancel a booking (even another admin receives `403`).
- Cancelling an already-cancelled booking or a booking whose event has already started returns `400` without double-restoring seats.
- `Booking.total_price` is snapshotted at creation time (`ticket_price * tickets`) and stays unaffected if an admin updates `event.ticket_price` later.

---

## Local Setup & Run Instructions

### 1. Backend Setup (`backend/`)

```powershell
cd backend

# Create and activate virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Apply database migrations
python manage.py migrate

# Seed demo accounts and 6 upcoming sample events (idempotent)
python manage.py seed_data

# Optional: create your own superuser interactively
python manage.py createsuperuser

# Start the Django development server (http://localhost:8000)
python manage.py runserver
```

**Seeded Demo Credentials (`seed_data`)**:
- **Admin**: `admin` / `AdminPass123!`
- **Regular User**: `demo_user` / `UserPass123!`

### 2. Frontend Setup (`frontend/`)

Open a second terminal:

```powershell
cd frontend

# Install Node dependencies
npm install

# Start Vite dev server (http://localhost:5173)
npm run dev
```

*(Optional)* Configure a custom API base URL in `frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

To build the production bundle:

```powershell
cd frontend
npm run build
```

---

## Running the Test Suite

Run the full pytest suite from inside `backend/` with the virtual environment active:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Run with coverage reporting:

```powershell
.\.venv\Scripts\python.exe -m pytest -v --cov=. --cov-report=term-missing
```

---

## Test Report Summary

The latest recorded pytest run in [`docs/test-report.txt`](docs/test-report.txt) covers authentication, events CRUD & permissions, search/filtering, ticket booking, seat addition, my bookings, and cancellation:

- **Status**: **95 passed, 0 failed** (94 core tests at **97% coverage** prior to adding the `seed_data` management command and `ProtectedError` deletion guard; **95 passed** with **95% total coverage** across 1,247 statements in [`docs/test-report.txt`](docs/test-report.txt)).
- **Core Module Coverage**: `100%` on `accounts/services.py`, `accounts/views.py`, `accounts/urls.py`, `bookings/serializers.py`, `bookings/services.py`, `bookings/views.py`, `bookings/urls.py`, and `97%` on `events/services.py`.

---

## Screenshots

### 1. Login & Registration
![Login and Register](docs/screenshots/01-login-register.png)

### 2. Events Dashboard & Search Filters
![Events Dashboard](docs/screenshots/02-events-dashboard.png)

### 3. Ticket Booking Modal
![Booking Modal](docs/screenshots/03-booking-modal.png)

### 4. My Bookings & Cancellation
![My Bookings](docs/screenshots/04-my-bookings.png)

### 5. Admin Panel
![Admin Panel](docs/screenshots/05-admin-panel.png)

---

## My AI Usage

### Tools Used
- **Google Gemini**: Used during upfront design and problem solving to break down functional requirements, plan the Django app boundaries (`accounts`, `events`, `bookings`), structure Red–Green–Refactor TDD prompt sequences, and troubleshoot edge cases (such as DRF `401` vs `403` authentication header behavior and ISO date boundary parsing).
- **Google Antigravity**: Used inside the workspace to scaffold the Django REST backend and React + Vite + Tailwind CSS frontend, write pytest suites before production code (TDD Red), implement services/serializers/views/URLs to turn tests green (TDD Green), refactor duplicated logic, and build responsive UI components.

### Concrete Examples of Usage
1. **Strict Input & Date Parsing Edge Cases**:
   - In Python, `isinstance(True, int)` evaluates to `True`, which could allow JSON `true` to pass integer fields as `1`. Designing `StrictPositiveIntegerField` (`events/serializers.py`) explicitly rejected booleans, floats, and strings across both ticket booking and seat-addition endpoints.
   - During event search implementation, pytest caught that Django's `parse_datetime("YYYY-MM-DD")` matched date-only strings at `00:00:00`, excluding events later that day on `end_date` and raising `ValueError` on `2026-99-99`. Reordering `parse_date` before `parse_datetime` and catching `ValueError` resolved both issues cleanly.
2. **Auth Error Status Handling**:
   - Pytest caught `LoginView` returning `403` instead of `401` when `authentication_classes = []` omitted `WWW-Authenticate`; adding `get_authenticate_header()` preserved standard `401 Unauthorized` responses.
3. **Concurrency & Service Refactoring**:
   - Implementing `BookingService` and `EventService` with `@transaction.atomic` and `select_for_update()`, then refactoring `EventService.search_events` into table-driven `_apply_text_filters` and `_apply_parsed_filters` helpers and consolidating shared pytest fixtures into `events/tests/conftest.py`.
4. **Frontend SPA Assembly**:
   - Building `apiClient` JWT interceptors, `AuthContext`, `Navbar`, `ProtectedRoute`, and reusable modals (`BookingModal`, `EventFormModal`, `AddSeatsModal`, `DeleteEventModal`) verified with `vite build`.

### Reflection on AI Impact
- **Workflow & Speed**: Separating work into explicit Red → Green → Refactor prompts kept iterations focused and fast while preventing premature implementation before requirements were locked down in tests.
- **Test Coverage & Edge-Case Handling**: Writing comprehensive pytest cases upfront surfaced subtle framework behaviors (`APPEND_SLASH`, `parse_date` vs `parse_datetime`, DRF `get_authenticate_header`, boolean-as-int in Python) immediately rather than discovering them manually in the browser.
- **Code Quality**: Relying on AI still required active verification—reviewing generated diffs, checking exact test assertions, and validating every endpoint contract and build step locally to ensure clean, maintainable code.
