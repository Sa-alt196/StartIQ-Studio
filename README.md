# StartIQ — Profile Management upgrade

Local learning project based on the supplied StartIQ requirements and the previous StartIQ_Auth release. All demo companies are fictional. This ZIP has source code only, no accounts, credentials, installed dependencies or existing database.

## Windows setup (VS Code)
1. Stop both old servers using Ctrl+C in each terminal. Keep the old project as a backup.
2. Extract this ZIP. Open the **inner StartIQ_Profiles** folder containing `setup.cmd` in VS Code.
3. OPTIONAL BUT RECOMMENDED if upgrading: before running setup, copy `db.sqlite3` from the old `StartIQ_Auth/backend` folder to the new `StartIQ_Profiles/backend` folder using File Explorer. Copy, do not move. The database holds your existing users, passwords (hashed), groups and startup records. Do not copy the old virtual environment, secret key or node_modules. Existing login sessions will not carry over; log in again. If you already ran setup in the new folder, back up the new database before replacing it, stop servers and rerun setup after copying. Never overwrite a database that contains new work you need to retain.
4. Right-click the inner project folder -> Open in Integrated Terminal. Run `.\setup.cmd`. This installs dependencies, applies migrations (including 0003_profile_assets) and seeds only missing demo records. Internet required. If setup fails, read the error before starting servers.
5. Run `.\start-backend.cmd` in that terminal. Open another integrated terminal in the same folder and run `.\start-frontend.cmd`.
6. Open http://localhost:5173/ and go to Account / Login. If you did not copy the old DB, register new users and create an admin using `.\backend\.venv\Scripts\python.exe backend\manage.py createsuperuser` in a third terminal.

## Profile management workflow
- Startup owners log in and create, view, edit or delete only their own profiles. Name, industry, location, description and at least one existing technology are required. Website and services are optional.
- Upload a PNG, JPEG or WebP logo (2 MB max; decoded size <= 4 million pixels); logos are resized/re-encoded to PNG. Upload a PDF portfolio (5 MB max). PDF header and size are checked, not malware-scanned. Only upload trusted test files. PDFs are downloaded as attachments rather than rendered in the app. Remove or replace files while editing.
- Any edit places the profile back into pending approval and removes it from the public directory. Admin can review the description, services, logo and portfolio, then approve. Owner and admin can access pending assets; other users cannot. Approved assets are public.
- Delete permanently removes the record and its assets after confirmation. Use a disposable test company for deletion.
- Public users can search services, view logos, visit websites, and download approved portfolios. Existing comparison and keyword matching are retained.

## Testing
In a terminal at the project root: `.\backend\.venv\Scripts\python.exe backend\manage.py test`.
Frontend type/build check: `cd frontend` then `npm.cmd run build`.
Manual: login as owner, edit approved startup, add test logo and PDF, save; verify pending and absent from public directory, login as admin and approve; verify public profile with assets; check a second owner cannot access/edit the first owner's pending profile; delete a disposable test profile. Also verify login/logout and search/compare.

## Design decisions / limitations
This upgrade uses Django JSON/multipart endpoints and SQLite; small file contents are stored in the local database for easy backup and controlled access. Module 4 provides Django REST Framework, FastAPI and Flask services. Google OAuth 2.0 / OpenID Connect is implemented but requires credentials and a successful live test. PostgreSQL, Cloudinary/S3, malware scanning, production security and Generative AI are still pending. These are future modules. Use local development only, with trusted test data. For production, adopt object storage, robust upload validation/scanning, HTTPS, rate limiting, and deployment-specific settings. Source syntax and ZIP integrity can be checked locally; dependency-based tests are supplied and need to be run in your environment.


## Module 1 completion update
Google sign-in supports regular users and creates the same revocable StartIQ JWT cookie as password sign-in.
Google credentials must be set as environment variables before Django starts. See MODULE1_SETUP.md for the local configuration, security decisions, and tests. Do not share or commit secrets. Existing local accounts are not automatically linked by email.
