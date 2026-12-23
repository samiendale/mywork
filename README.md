# MyWork – Online Job Portal

MyWork is a web-based job portal that connects job seekers with employers in one place.
Candidates create an account, browse and search open positions, apply with a resume and
track the status of every application. HR managers post jobs, review applicants,
download resumes and mark candidates as selected. An administrator moderates users,
job posts and applications.

This is the final project for the Web Technologies retake course. The full proposal is
in `docs/proposal.pdf`.

## Features

- Registration and login for candidates and HR managers with role-based access
- HR: full CRUD on job posts (create, read, update, delete)
- Candidate: browse jobs, search by title and view a detailed job page
- Candidate: apply with resume upload (PDF/DOC/DOCX) and application details
- Candidate: "My Applications" page with status (pending or selected)
- HR: applicant list per job, resume download, select or remove applicants
- Admin: manage users, HR accounts, job posts and applications
- Client-side and server-side validation
- Responsive layout for laptop and phone

## Tech stack

- **Front end:** HTML5, CSS3, vanilla JavaScript (Django templates render the HTML)
- **Back end:** Python 3 + Django
- **Database:** SQLite via the Django ORM (migrations and seed data)
- **Tooling:** Git, GitHub

## Setup instructions

1. Clone the repository:

   ```
   git clone https://github.com/samiendale/mywork.git
   cd mywork
   ```

2. Create and activate a virtual environment:

   ```
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. Install dependencies:

   ```
   pip install -r requirements.txt
   ```

4. Run the database migrations:

   ```
   python manage.py migrate
   ```

5. Load the demo data (optional but recommended):

   ```
   python manage.py seed_data
   ```

6. Start the development server:

   ```
   python manage.py runserver
   ```

7. Open http://127.0.0.1:8000/ in a browser.

### Demo accounts

The `seed_data` command creates sample accounts, job posts and applications. It is
safe to run more than once.

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `Admin@12345` |
| HR manager | `hr1`, `hr2` | `Hr@12345` |
| Candidate | `candidate1`, `candidate2`, `candidate3` | `Cand@12345` |

These passwords are for local development and grading only.

### Environment variables

Secrets are not committed to the repository.

| Variable | Purpose | Default |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Django secret key | a development-only fallback key |
| `DJANGO_DEBUG` | Set to `0` to turn off debug mode | `1` (debug on for local development) |

## Screenshots

Screenshots of the main pages will be added before the final submission.

## Credits

All code in this repository is my own unless credited here. Built with the
[Django](https://www.djangoproject.com/) web framework.
