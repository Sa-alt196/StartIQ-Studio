# StartIQ Module 1 — Google sign-in and regression update

This is an additive update to the uploaded project at Git commit
`630f412b82786e4c71fa70107a2aa999a5c279aa`. It preserves the Violet UI,
startup features, local database, and existing username/password authentication.
The ZIP contains only changed files, a safe installer, and documentation.
It does not contain secrets, database records, or installed dependencies.

## Install on Windows

1. In VS Code, stop the running Django and React servers with Ctrl+C. Do not delete your project.
2. Check `git status` and `git branch --show-current`. Use your existing
   `feature/module1-auth-completion` branch. If it has not been created, create it from your current
   clean working branch using `git switch -c feature/module1-auth-completion`.
3. Extract the downloaded ZIP into `Downloads\StartIQ_Module1_Complete_Update`.
4. Open an integrated terminal in the **existing project root or backend folder**
   (use your active virtual environment). Run the safety check:

   ```powershell
   python "$env:USERPROFILE\Downloads\StartIQ_Module1_Complete_Update\apply_module1.py"
   ```

   If you extracted to another location, change the path. The installer checks each
   existing file against the uploaded snapshot and refuses to overwrite unexpected changes.
   It also recognizes the earlier backend-only update if already installed.

5. Only if the safety check passes, run:

   ```powershell
   python "$env:USERPROFILE\Downloads\StartIQ_Module1_Complete_Update\apply_module1.py" --apply
   ```

6. Go to the original backend folder if needed. Keep the database and make a local
   backup before the migration, with Django stopped. Never upload the backup.
   From the backend folder (containing manage.py):

   ```powershell
   python -m pip install -r requirements.txt
   python manage.py migrate
   python manage.py test accounts
   python manage.py test
   ```

7. Open another terminal, go to the existing frontend folder and run:

   ```powershell
   npm.cmd ci
   npm.cmd run build
   ```

   If dependencies are already installed, `npm.cmd run build` is sufficient.

## Enable real Google sign-in

Google sign-in is disabled until your credentials are configured. Password login
continues to work normally. Google uses the OpenID Connect authorization-code flow.

1. Open [Google Cloud Console](https://console.cloud.google.com/), choose or create your project.
2. Under Google Auth Platform, configure Branding and Audience. For a development/testing
   app, add your test Google account as a test user if required.
3. In Clients, create an OAuth client for a Web application. Add this **exact** Authorized
   redirect URI (including final slash):

   `http://localhost:5173/api/auth/google/callback/`

4. Obtain the client ID and client secret. Never put the client secret in the frontend,
   a ZIP, source code, GitHub, a screenshot, or this chat. Use the following commands in
   the **same PowerShell terminal used to start Django**. The secret prompt masks input:

   ```powershell
   $env:GOOGLE_CLIENT_ID = Read-Host "Google OAuth Client ID"
   $env:GOOGLE_CLIENT_SECRET = [System.Net.NetworkCredential]::new('', (Read-Host "Google Client Secret" -AsSecureString)).Password
   python manage.py runserver 127.0.0.1:8000
   ```

   Keep the terminal open. In the frontend terminal run `npm.cmd run dev`.
   If you prefer using the original all-services `start-module4.cmd`, set the two
   environment variables in the project-root terminal before launching that script;
   the child Django process inherits them. Do not run both launch methods at once.

5. Open `http://localhost:5173/#account` (use localhost, not 127.0.0.1, in your browser).
   Click **Continue with Google**, choose your test account, and complete consent.
   You should return to the Account panel with a server-confirmed signed-in session.
   A fresh Google account is a regular user. Existing password-only accounts cannot be
   automatically linked by matching email because local registration email is unverified.
   To register a startup owner, use the existing password registration flow.

## Regression checklist

- Existing registration, login, logout, owner/admin permission checks.
- Google sign-in disabled until credentials exist; password login still available.
- Successful sign-in with a new Google test account, then logout and repeat sign-in.
- Cancel Google's consent screen and verify the retry message.
- Existing local email rejected, not automatically merged.
- Direct protected URL after logout returns 401; regular user admin API returns 403.
- Verify the local site's Google status endpoint, UI rendering, and responsive behavior.
- Verify existing startup discovery, Match and owner/admin screens; run the full backend tests.
- Review git diff and git status; commit only the intended source files after tests.

## Scope and verified results

In the build environment, 14 authentication tests and 37 total backend tests passed;
the Vite production build passed; seven React DOM-simulated scenarios passed;
and a real localhost Django/Vite proxy smoke test passed. The Google provider was
not called in automated tests. Signature verification uses real test-signed JWTs
and mocked Google JWKS. React component tests use a simulated DOM, not a real browser.
No live Google sign-in with your Google Cloud credentials has been verified.
Production security hardening (HTTPS, rate limiting, deployment settings, monitoring),
account linking, email verification for password users, password reset, and refresh tokens
remain separate follow-up work. The code is for local development.

Reference: [Google OpenID Connect server flow](https://developers.google.com/identity/openid-connect/openid-connect).
