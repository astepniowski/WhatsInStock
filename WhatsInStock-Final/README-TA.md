# WhatsInStock
## UCCS CS 3300 – Introduction to Software Engineering

**Team members:** Dustin DiSalle, Sam Poarch, Aidan Stepniowski  
**Project:** WhatsInStock Inventory Management System

---

## 1. Project Overview

WhatsInStock is a web-based inventory management application that provides a centralized place to view and manage inventory. Authorized users can search and filter items, create and update inventory records, adjust quantities, review stock history, view low-stock information, and work with storage locations.

The application has three account roles: **Staff**, **Manager**, and **Administrator**. Access to protected functionality is controlled by authentication and role-based permissions.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React 18.3.1 |
| Frontend development server | Vite 8.3.4 |
| Backend | Python 3.14.8 / FastAPI 0.162.2 |
| Database | SQLite 3.50.4 |
| API requests | Axios |
| Authentication | JWT |
| Frontend package manager | npm |

The frontend communicates with the FastAPI backend through the Vite development proxy. The proxy forwards `/api` requests to `http://localhost:8000`.

## 3. Project Folder Structure

The runnable application is located inside the `Front End/WhatsInStock/` directory:

```text
WhatsInStock-Final/
└── Front End/
    └── WhatsInStock/
        ├── backend/
        │   ├── app/
        │   │   ├── main.py
        │   │   ├── auth.py
        │   │   ├── database.py
        │   │   └── routers/
        │   ├── migrations/
        │   ├── tests/
        │   ├── requirements.txt
        │   └── .env
        ├── client/
        │   ├── src/
        │   ├── package.json
        │   └── vite.config.js
        ├── data/
        │   └── whatsinstock.db
        └── api-spec.md
```

**Database filename:** `data/whatsinstock.db` (the actual filename has no space).

## 4. Requirements

The documented development environment used:

- Windows 11
- Python 3.14.8
- Node.js 24.21.0
- npm 11.19.0
- A current web browser

Visual Studio Code is recommended but not required. The backend and frontend must both be running to use the local application.

## 5. Setup Instructions

### Step 1: Extract and open the project

Extract `WhatsInStock-Final.zip`. Open a terminal in the extracted project folder, then move to the application directory:

```powershell
cd "Front End\WhatsInStock"
```

### Step 2: Configure the backend environment

Move into the backend directory:

```powershell
cd backend
```

The backend reads its JWT signing key from `backend/.env` using the variable `WHATSINSTOCK_SECRET_KEY`.

For a fresh evaluation copy, create or replace `backend/.env` with a new secret key. In PowerShell, generate a key with:

```powershell
python -c "import secrets; print('WHATSINSTOCK_SECRET_KEY=' + secrets.token_urlsafe(48))" | Set-Content -Encoding ascii .env
```

Keep this key private. Do not publish it or commit the `.env` file to a public repository.

### Step 3: Create the Python environment and install dependencies

From the `backend` directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks environment activation, use Command Prompt and run:

```cmd
.venv\Scripts\activate.bat
```

### Step 4: Start the backend

With the virtual environment activated and the terminal still in `backend`:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

The backend should be available at:

- API base: `http://localhost:8000`
- Health check: `http://localhost:8000/health`
- Interactive API documentation: `http://localhost:8000/docs`

Keep this terminal open while using the application.

### Step 5: Install and start the frontend

Open a **second terminal**. From the application directory `Front End/WhatsInStock`, run:

```powershell
cd client
npm install
npm run dev
```

Vite should report the local development URL. The expected URL is:

`http://localhost:5173`

Open that address in a browser. Keep the frontend terminal open as well.

## 6. Database and Demonstration Accounts

The project archive includes the SQLite database at:

`Front End/WhatsInStock/data/whatsinstock.db`

The backend uses this file by default. On startup, the backend initializes required database tables while retaining existing records. Keep the supplied database in its expected location. Do not delete, replace, or reset it before evaluation.

The following demonstration accounts are included in the database:

| Role | Username | Password |
|---|---|---|
| Administrator | `whatsinstock` | `adminadminadmin` |
| Manager | `manager_test` | `managermanagermanager` |
| Staff | `staff_test` | `staffstaffstaff` |

These are course demonstration credentials. Use them only in the local evaluation environment. Change them and use appropriate secret management before any public or production deployment.

## 7. Suggested Evaluation

The TA can sign in with each demonstration account and compare the features available to each role.

Suggested checks:

1. Sign in as Staff and review the dashboard, inventory list, item details, and permitted inventory workflows.
2. Sign in as Manager and review manager-level functions, including deleted-item review and restoration where available.
3. Sign in as Administrator and review the administrative permissions exposed by the application and API.
4. Search and filter inventory items.
5. Open an item and review its information and stock history.
6. Perform an authorized quantity adjustment and verify the resulting quantity and history entry.
7. Review the low-stock report and storage locations.

The application includes backend user-administration API capabilities, but the complete user-management interface is a future improvement. Do not expect every administrative API operation to have a corresponding frontend screen.

## 8. Testing and Verification

The team's recorded verification included:

- **Backend automated tests:** 155 passed, 0 failed, and 1 deprecation warning.
- **Frontend linting:** ESLint completed successfully.
- **Production build:** Vite build completed successfully.
- **Database integrity:** SQLite integrity check returned `ok`.
- **Manual integration testing:** Team members tested the integrated website.

To run the backend tests from the `backend` directory with the virtual environment activated:

```powershell
pytest
```

The test configuration uses a separate test database. The supplied application database should not be used as a replacement for the test database.

To run the frontend checks from the `client` directory:

```powershell
npm run lint
npm run build
```

## 9. Troubleshooting

**The frontend cannot reach the backend**
- Confirm the backend is running on port `8000`.
- Confirm the frontend is running on port `5173`.
- Check that the Vite proxy in `client/vite.config.js` targets `http://localhost:8000`.

**The backend stops during startup**
- Confirm the terminal is in the `backend` directory.
- Confirm the virtual environment is activated and dependencies are installed.
- Confirm `backend/.env` contains a non-empty `WHATSINSTOCK_SECRET_KEY`.

**Login fails**
- Confirm the supplied `data/whatsinstock.db` file is present in the expected location.
- Confirm the database has not been replaced or reset.
- Check that the username and password are entered exactly as listed above.
- Confirm the backend is running.

**The frontend dependencies are missing**
- From the `client` directory, run `npm install`, then `npm run dev`.

## 10. Known Scope Limitations

The project meets its primary inventory-management goals. Future improvements identified by the team include:

- Completing the user-management interface for supported account administration features.
- Expanding configurable reports and export options.
- Improving deployment, backups, and operational monitoring.
- Continuing to refine navigation, accessibility, and user feedback.

WhatsInStock was developed as a university course project and is provided for local demonstration and evaluation.

## 11. Known Scope Limitations

WhatsInStock was developed as a university course project and does not have a separate software license assigned to the application.

The project uses open-source frameworks, tools, and third-party dependencies. Each dependency retains its respective license, including licenses such as MIT, PSF, Artistic License 2.0, and public-domain components.

Refer to the respective third-party projects and package metadata for their licensing terms.

---

## Project Information

**Project:** WhatsInStock  
**Course:** UCCS CS 3300 – Introduction to Software Engineering  
**Institution:** University of Colorado Colorado Springs  

**Development team:**
- Dustin DiSalle
- Sam Poarch
- Aidan Stepniowski
