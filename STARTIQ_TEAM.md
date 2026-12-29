# StartIQ team integration

MohaniGupta577 contributed the apps and configuration in 728c566 and c40a4e7.
The local branch retains the original author through two cherry-picks.
The working changes adapt these contributions to the Module 5 project.
Inspect the full result in the new folder before committing. Do not push the two imports alone.

## What runs

The existing backend/manage.py remains the entry point. The existing Django user, startup and technology records, profile uploads, OAuth and revocable JWT cookies remain in use. No MySQL conversion, second account table, SimpleJWT token pair or duplicate startup catalog is installed. The backend accepts a username or an unambiguous email. Both /api/auth/ and /api/v1/auth/ support the existing CSRF, register, login, me and logout actions. The web login still requires the normal CSRF token. Existing duplicate emails require username login.

The four Django apps under backend/apps retain Mohani's models, admin registrations and app definitions. The adapters use existing verified startups and the current signed-in member. Search also accepts city, tech and match=any. The public matching endpoint reuses the keyword-based service. Signed-in users can explicitly save queries, comparisons and match requests, and send inquiries to startups with an owner. No external email is sent. Open the account menu for My activity. The guest directory remains available. Demo companies have no owner and therefore no inquiry form.

## Test the local branch

The script uses a fresh local SQLite database in this worktree, with six sample companies. Your original database remains in its original folder. Keep secrets and database files out of Git. For a clean local installation run setup.cmd as usual. For an existing setup run backend/manage.py migrate and backend/manage.py test from the correct virtual environment, with the test command run inside the backend folder. Build the UI with npm run build in frontend.

1. Start the integration backend and frontend. Stop any old StartIQ development servers on ports 8000 and 5173 first.
2. Register a regular user and log in with their email address.
3. Compare two sample startups and click Save comparison. Check My activity in the account panel.
4. Save a search term and match request. Log out and verify they are not shown to another account.
5. Create an owner listing and have an administrator approve it. Test inquiries from a different account.

Keep this branch local until you review the staged files, test your own data on a disposable copy and decide to commit. The public demo is independent and remains sample-only.
