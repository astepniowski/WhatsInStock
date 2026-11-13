# WhatsInStock

**A role-based inventory management application built with React, FastAPI, and SQLite.**

WhatsInStock helps organizations manage inventory, monitor stock levels, track inventory changes, and administer users through a centralized web application.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 18, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| Authentication | JWT, password hashing |
| HTTP Client | Axios |
| Routing | React Router |

## Application Features

- **Inventory Management:** Create, view, edit, and manage inventory items.
- **Stock Adjustments:** Record inventory quantity changes and adjustment reasons.
- **Stock History:** Maintain a history of inventory changes.
- **Locations:** Manage inventory locations.
- **Low-Stock Reporting:** Identify inventory requiring replenishment.
- **Deleted Items:** Soft-delete and restore inventory items.
- **User Management:** Create and manage application users.
- **Role-Based Access Control:** Permissions based on Staff, Manager, and Admin roles.
- **Account Settings:** Manage account-related settings.

### User Roles

| Role | Access |
|---|---|
| Staff | Inventory operations permitted to staff users |
| Manager | Manager-level inventory and reporting permissions |
| Admin | Administrative user management and elevated permissions |

The API and UI specifications provide the detailed functional requirements and permission definitions.

## Project Structure

```text
WhatsInStock/
├── README.md
└── Front End/
    └── WhatsInStock/
        ├── .gitignore
        ├── api-spec.md
        ├── ui-spec.md
        ├── backend/
        │   ├── app/
        │   ├── migrations/
        │   ├── tests/
        │   ├── create_admin.py
        │   └── requirements.txt
        └── client/
            ├── src/
            ├── public/
            ├── package.json
            └── vite.config.js
```

## Prerequisites

The following versions were used during development and verification:

- Python 3.14.8
- Node.js 24.21.0
- npm 11.19.0

Git is also required to clone the repository.

## Installation and Setup

### 1. Clone the repository

```powershell
git clone https://github.com/astepniowski/WhatsInStock.git
cd WhatsInStock
```

Navigate to the application directory:

```powershell
cd "Front End/WhatsInStock"
```

### 2. Configure the backend

Navigate to the backend directory:

```powershell
cd backend
```

Create and activate a Python virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file inside the `backend` directory.

Generate a secure secret key:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Add the generated value to `backend/.env`:

```dotenv
WHATSINSTOCK_SECRET_KEY=replace_with_your_generated_secret
```

**Security:** Never commit `.env` files, production secrets, or credentials to GitHub. Each developer should generate and maintain their own secret key.

### 4. Initialize the database

The application uses SQLite. Its default database location is:

```text
Front End/WhatsInStock/data/whatsinstock.db
```

The backend automatically initializes its supporting `users` and `stock_history` tables when the application starts.

For an existing inventory database, run the required migrations in order. Each migration requires an explicit database path.

From the `backend` directory:

```powershell
python .\migrations\migrate_inventory_schema.py --database ..\data\whatsinstock.db
```

```powershell
python .\migrations\add_soft_delete_support.py --database ..\data\whatsinstock.db
```

```powershell
python .\migrations\add_stock_history_constraints.py --database ..\data\whatsinstock.db
```

**Important:** Back up an existing database before running migrations. These scripts modify the specified database. Do not run them against a production database without first reviewing and validating the migration.

### 5. Create the initial administrator

From the `backend` directory, run:

```powershell
python create_admin.py
```

Follow the prompts to enter an administrator username and password.

Administrator passwords must contain at least 12 characters.

The application prevents creation of another administrator if an administrator account already exists.

## Running the Application

The backend and frontend run independently. Keep both development servers running.

### Terminal 1 — Start the FastAPI backend

Navigate to the backend directory and activate the virtual environment if necessary:

```powershell
cd "Front End/WhatsInStock/backend"
.\.venv\Scripts\Activate.ps1
```

Start the API:

```powershell
python -m uvicorn app.main:app --reload
```

Backend address:

http://localhost:8000

API documentation:

http://localhost:8000/docs

Health check:

http://localhost:8000/health

### Terminal 2 — Start the React frontend

Navigate to the client directory:

```powershell
cd "Front End/WhatsInStock/client"
```

Install frontend dependencies:

```powershell
npm ci
```

Start the development server:

```powershell
npm run dev
```

Frontend address:

http://localhost:5173

The Vite configuration proxies `/api` requests to the FastAPI backend at `http://localhost:8000`.

## Testing and Verification

### Backend tests

From the backend directory:

```powershell
python -m pip install pytest
python -m pytest -v
```

The test suite covers:

- Authentication
- Authorization and role permissions
- Inventory operations and validation
- Inventory concurrency and transactions
- Stock history and migration behavior
- Locations
- Reports
- User management

Tests use a separate test database configured by the test fixtures.

### Frontend linting

From the client directory:

```powershell
npm run lint
```

### Frontend production build

```powershell
npm run build
```

The production build is generated in the client's `dist` directory.

## Technical Documentation

| Document | Description |
|---|---|
| [API Specification](Front%20End/WhatsInStock/api-spec.md) | Backend API endpoints, request/response contracts, and permissions |
| [UI Specification](Front%20End/WhatsInStock/ui-spec.md) | Frontend requirements, user workflows, and interface behavior |

## Development Notes

- Keep backend and frontend dependencies managed independently.
- Do not commit virtual environments, `node_modules`, build output, local databases, or environment files.
- Back up SQLite databases before applying migrations.
- Keep API and UI specifications synchronized with application changes.
- Use feature branches and pull requests when contributing to the shared repository.

## License

This project was developed as part of a university software engineering project.