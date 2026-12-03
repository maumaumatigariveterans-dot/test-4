# VEYDRIS GLOBAL VENTURES — Banking Demo

A Flask + SQLite demonstration site with an admin area, virtual client accounts, private tokenised client links, USD-denominated simulated balances and a transaction ledger.

## Important scope and safety
This is a **fictional demo application**, not a bank or financial institution. It does not connect to payment rails, banks, card networks, identity checks or real money. Do not use real customer data, real account details, real deposits or this demo to solicit funds. The website labels itself as a demonstration. The custom SVG logo is in `static/logo.svg`; the London/global-finance hero image is in `static/london-global.png`.

## Run locally (Windows)
1. Install Python 3.10+.
2. Extract the ZIP folder.
3. Open Command Prompt in the extracted `veydris_demo` folder.
4. Run:
   ```bat
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   set ADMIN_USERNAME=admin
   set ADMIN_PASSWORD=YourStrongDemoPassword123!
   set SECRET_KEY=replace-this-with-a-long-random-secret
   py app.py
   ```
5. Visit `http://127.0.0.1:5000`.
6. Open **Administration**. For local test defaults only, if you did not set environment variables, use `admin` / `ChangeMe123!`.
7. Create a client with a test email and password. Copy the private client link from the client directory and open it in another browser/private window. The client signs in with the credentials you created.
8. Use the credit/debit controls to create simulated USD ledger entries.

## Deploy to Render (demo use only)
1. Push the extracted project folder to a GitHub repository.
2. In Render, choose **New → Web Service**, connect that repository, and use:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
   - Runtime: Python
3. Add environment variables:
   - `SECRET_KEY`: a long random secret
   - `ADMIN_USERNAME`: your chosen admin username
   - `ADMIN_PASSWORD`: a strong unique demo password
4. Deploy. Open the Render URL and visit `/admin/login`.

**Data warning:** this starter uses SQLite in the app folder. On ephemeral/free hosting, data may be lost on restart or redeploy. Do not use it for production or real client records. Production use would require a regulated/legal review, a secure managed database, hardened authentication, audit logging, backups, monitoring and an appropriately authorised financial-services setup.

## Included
- `app.py` — Flask application and SQLite schema
- `templates/` — public, admin and client pages
- `static/style.css` — responsive design
- `static/design-preview.png` — generated design concept reference
- `render.yaml`, `Procfile`, `requirements.txt` — deployment configuration
