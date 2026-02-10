# Delivery Compliance

A Django project for delivery compliance management.

## Requirements

- Python 3.10 or higher
- Django 5.2
- python-decouple

## Setup

### 1. Create Virtual Environment

Create a virtual environment using `venv`:

```bash
# On Windows
python -m venv venv

# On macOS/Linux
python3 -m venv venv
```

### 2. Activate Virtual Environment

Activate the virtual environment:

```bash
# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

Install the required packages:

```bash
pip install -r requirements.txt
```

### 4. Environment Variables

Create a `.env` file in the root directory (you can copy from `.env.example` if available):

```bash
SECRET_KEY=your-secret-key-here
DEBUG=True
```

**Note**: Generate a secure SECRET_KEY for production. You can use Django's secret key generator or generate one using Python:

```python
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

## Running the Project

### 1. Run Migrations

Apply database migrations:

```bash
python manage.py migrate
```

### 2. Create Superuser (Optional)

Create an admin user to access the Django admin panel:

```bash
python manage.py createsuperuser
```

### 3. Start Development Server

Run the development server:

```bash
python manage.py runserver
```

The server will start at `http://127.0.0.1:8000/`

### 4. Access Admin Panel

Visit `http://127.0.0.1:8000/admin/` to access the Django admin interface (if you created a superuser).

## Project Structure

The project uses a **hybrid architecture** (centralized models + feature-based views):

- **Centralized Models**: All database models in `app/models/` package (one file per model)
- **Feature-based Views**: Views, admin, URLs organized by business domains

```
delivery-compliance/
├── .gitignore
├── manage.py
├── requirements.txt
├── delivery_compliance/          # Main project directory
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py              # Base settings
│   │   └── development.py       # Development settings
│   ├── urls.py                  # Main URL configuration
│   ├── wsgi.py
│   └── asgi.py
└── app/                          # Application directory
    ├── __init__.py
    ├── apps.py
    ├── migrations/              # Centralized migrations (all models)
    │   └── __init__.py
    ├── models/                   # Centralized models package
    │   ├── __init__.py           # Imports all models
    │   ├── user.py               # User model
    │   ├── vehicle.py            # Vehicle model
    │   ├── unit.py               # Unit model
    │   ├── group_type.py         # GroupType model
    │   ├── dispatch.py           # Dispatch model
    │   ├── delivery.py           # Delivery model
    │   ├── delivery_stop.py      # DeliveryStop model
    │   ├── delivery_cronjob.py   # DeliveryCronjob model
    │   ├── csv_import_delivery.py
    │   ├── csv_import_dispatch.py
    │   ├── traccar_vehicle_geofence.py
    │   └── pivot_models.py       # Pivot table models (if needed)
    ├── core/                     # Shared/common functionality
    │   ├── admin.py              # Admin for core models (GroupType)
    │   ├── views.py
    │   ├── urls.py
    │   └── tests.py
    ├── users/                    # User feature
    │   ├── admin.py              # Admin for User model
    │   ├── views.py
    │   ├── urls.py
    │   └── tests.py
    ├── vehicles/                 # Vehicle feature
    │   ├── admin.py              # Admin for Vehicle model
    │   ├── views.py
    │   ├── urls.py
    │   └── tests.py
    ├── units/                    # Unit feature
    │   ├── admin.py
    │   ├── views.py
    │   ├── urls.py
    │   └── tests.py
    ├── dispatches/               # Dispatch feature
    │   ├── admin.py
    │   ├── views.py
    │   ├── urls.py
    │   └── tests.py
    ├── deliveries/               # Delivery feature
    │   ├── admin.py
    │   ├── views.py
    │   ├── urls.py
    │   └── tests.py
    ├── tracking/                 # Tracking feature
    │   ├── admin.py
    │   ├── views.py
    │   ├── urls.py
    │   └── tests.py
    └── imports/                  # Import feature
        ├── admin.py
        ├── views.py
        ├── urls.py
        └── tests.py
```

## Features

- Django 5.2 (stable version)
- Environment variable configuration using python-decouple
- Split settings (base.py and development.py)
- **Hybrid architecture**: Centralized models + feature-based views/controllers
- **PostgreSQL ready**: Migrations managed centrally in `app/migrations/`
- All models in one place for easy relationship management
- Feature-based views/admin for organized business logic
- Industry-standard project organization

## Deactivating Virtual Environment

When you're done working, deactivate the virtual environment:

```bash
deactivate
```
