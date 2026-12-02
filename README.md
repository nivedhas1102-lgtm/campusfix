# CampusFix – Smart Campus Maintenance & Accessibility System

A responsive full-stack web app for reporting and tracking campus maintenance and accessibility issues.

## Features
- Student registration and sign-in
- Demo admin dashboard
- Issue reports with category, location, description and optional photo
- Rule-based priority suggestion: Low, Medium, High, Emergency
- Similar open-issue warning for same location and category
- Public issue board and personal report history
- Admin status workflow: Submitted, In Progress, Resolved, Rejected
- Resolution proof photo upload
- QR code for opening the report form
- Responsive UI and SQLite storage

## Tech stack
Python, Flask, SQLite, HTML, CSS, qrcode

## Run locally
1. Extract this ZIP and open the `CampusFix` folder in VS Code.
2. In the VS Code terminal run:

   ```bash
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python app.py
   ```

3. Open http://127.0.0.1:5000

## Demo accounts
- Admin: `admin@campusfix.demo` / `admin123`
- Student: `student@campusfix.demo` / `student123`

You can also register a new student account.

## Important security note
This is an educational portfolio project, not production-ready. Demo passwords are stored as plain text for simplicity. Before deployment, implement password hashing, CSRF protection, stronger session settings, secure file validation, HTTPS, and a production database. Set a strong `SECRET_KEY` environment variable and remove demo accounts.

Priority suggestions use keyword rules, not an AI model. Staff must review all urgent reports.

## Future improvements
Notifications, location-specific QR codes, map view, department assignment, CSV export, password hashing, and AI-assisted image classification.
