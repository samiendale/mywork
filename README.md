# MyWork – Online Job Portal

MyWork is a web-based job portal that connects job seekers with employers in one place.
Candidates create an account, browse and search open positions, apply with a resume and
track the status of every application. HR managers post jobs, review applicants,
download resumes and mark candidates as selected. An administrator moderates users,
job posts and applications.


## Features

- Registration and login for candidates and HR managers with role-based access
- HR: full CRUD on job posts (create, read, update, delete)
- Candidate: browse open jobs, search by title, company or location, and view a detailed job page
- Candidate: apply with resume upload (PDF, DOC or DOCX, up to 5 MB) and application details
- Candidate: "My Applications" page with status (pending, selected or rejected)
- HR: applicant list per job, resume download, select or remove applicants
- Admin: dashboard to manage users, HR accounts, job posts and applications
- Client-side and server-side validation
- Responsive layout for laptop and phone, with friendly 404 and 500 pages

## Tech stack

- **Front end:** HTML5, CSS3, vanilla JavaScript (Django templates render the HTML)
- **Back end:** Python 3 + Django
- **Database:** SQLite via the Django ORM (migrations and seed data)
- **Tooling:** Git, GitHub

## Screenshots

| Landing page | Candidate job feed |
| --- | --- |
| ![Landing page](docs/screenshots/01-landing.png) | ![Candidate job feed](docs/screenshots/02-candidate-job-feed.png) |
| **Job details** | **Apply with resume** |
| ![Job details](docs/screenshots/03-candidate-job-detail.png) | ![Apply form](docs/screenshots/04-candidate-apply.png) |
| **My applications** | **HR dashboard** |
| ![My applications](docs/screenshots/05-candidate-my-applications.png) | ![HR dashboard](docs/screenshots/06-hr-dashboard.png) |
| **HR applicant list** | **Admin dashboard** |
| ![HR applicants](docs/screenshots/07-hr-applicants.png) | ![Admin dashboard](docs/screenshots/08-admin-dashboard.png) |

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


### Environment variables

Secrets are not committed to the repository.

| Variable | Purpose | Default |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Django secret key | a development-only fallback key |
| `DJANGO_DEBUG` | Set to `0` to turn off debug mode | `1` (debug on for local development) |

## Tests

Run the test suite from the project folder:

```
python manage.py test
```

The tests cover registration, login and role-based access, job CRUD, the candidate
feed and search, applications and resume validation, HR applicant actions, and admin
moderation.

### Data export

To export the current database (for example, as a backup before resetting it):

```
python manage.py dumpdata --exclude contenttypes --exclude auth.permission --indent 2 > backup.json
```

The `seed_data` command is the recommended way to restore the demo data.

## Project structure

- `authuser/` – registration, login and role-based access helpers
- `Hr/` – job posts and applicant management
- `candidate/` – job feed, applications and resume upload
- `ADMIN/` – admin dashboard and moderation views
- `templates/` – HTML templates (including custom 404 and 500 pages)
- `static/` – CSS and JavaScript
- `docs/` – project proposal and screenshots

## Credits

All code in this repository is my own unless credited here. Built with the
[Django](https://www.djangoproject.com/) web framework.
