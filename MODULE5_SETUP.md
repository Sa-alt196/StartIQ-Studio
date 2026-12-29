# StartIQ · Module 5 — Advanced Search and Filtering

## Run the directory on Windows

This patch uses your existing Module 4 environment, local database and startup scripts.
The default path needs no new Python packages, database migration or API keys.
Run the following checks from the folder containing `start-module4.cmd`.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe manage.py test
Pop-Location
npm.cmd --prefix frontend run build
```

If the project is running, refresh http://localhost:5173/#discover. If it is stopped, run
`.\start-module4.cmd` once from the project root. The Advanced search link below the home
page search box opens the directory. The separate Match section keeps its existing behavior.

## Demonstration with the six original demo profiles

1. Select **Discover**. Enter **Django + React**. The two matches are FinNova Labs and HealthBridge.
2. Open **Cloud** and select **AWS**. Only FinNova Labs remains. Each selected technology is required.
3. Remove AWS using its chip. Choose **Services** and enter **payments**. The demo records have blank service fields, so this uses their descriptions. If a profile has a services field, that field is used instead.
4. Try **Location** set to **Pune** with those filters, then choose **Clear filters**.
5. Try **Relevance**, **Name A–Z**, **Name Z–A** and **Most technologies**. Use **Ctrl K** to focus the directory search.
6. On mobile choose **Show filters** and then **Show results**. Test dark mode, opening profiles, saving and comparing.
7. A directory with different approved profiles will return different results. Reset clears the filters and leaves bookmarks intact.

## How it works

The React directory requests `GET /api/v1/startups/`. The same logic serves `/api/startups/`.
For example, open http://localhost:5173/api/v1/startups/?q=Python&stack=Django&stack=AWS&industry=Fintech .
The API docs are at http://127.0.0.1:8000/api/v1/docs/ while Django is running.

- Use `q` for up to 12 keywords across company name, industry, location, services, description and technologies. Each word must match. Use `service` for a services-only search with the fallback described above.
- Filter by `industry`, `location` or `category`. Combine up to 20 distinct technologies with repeated `stack` or `technology` parameters. Names are case-insensitive. The technology counts refer to the full approved directory.
- Relevance prioritizes exact names and technologies over descriptive mentions. A whole company name gets extra weight. PostgreSQL full-text ranking and then optional OpenSearch refine ties. Name and ID keep ordering stable. Use `sort=az`, `za` or `tech` for an alternative order.
- Sorting happens before paging. The response includes `count`, `page`, `page_size` and `results`. The API defaults to 100 per page and the directory loads 24 at a time. Saved bookmarks are local to the browser and filter the records loaded so far.
- Only approved profiles are eligible. Existing profile uploads, authentication and logo files stay unchanged.

## Optional PostgreSQL full-text ranking

Keep SQLite for the current local project. To try PostgreSQL, use a separate, empty development database and a role that can manage that database. The Django test runner also requires permission to create a test database. Switching settings does not transfer SQLite records or accounts.

In a separate PowerShell terminal at the project root, replace the example database and user names with your own.

```powershell
.\backend\.venv\Scripts\python.exe -m pip install "psycopg[binary]>=3.2,<4"
$env:DJANGO_SETTINGS_MODULE = "config.module5_postgres"
$env:PGHOST = "127.0.0.1"
$env:PGPORT = "5432"
$env:PGDATABASE = "startiq_module5"
$env:PGUSER = "startiq"
$env:PGPASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Development database password" -AsSecureString)).Password
.\backend\.venv\Scripts\python.exe backend\manage.py migrate
.\backend\.venv\Scripts\python.exe backend\manage.py seed_demo
.\backend\.venv\Scripts\python.exe backend\manage.py seed_technologies
```

Start Django in this terminal with `.\start-backend.cmd` after stopping the existing Django server. Use your original terminal with its default settings to return to SQLite. Keep passwords out of Git and screenshots.

## Optional local OpenSearch

For a disposable demo only, the adapter can use an existing local HTTP OpenSearch test service on 127.0.0.1. It is disabled unless you set a port. Use only fictional public data. This adapter has no TLS or credentials, so do not expose the service to the network. It uses the dedicated index `startiq-public-v1`. Use one database per index and one sync process at a time.

```powershell
$env:STARTIQ_OPENSEARCH_PORT = "9200"
.\backend\.venv\Scripts\python.exe backend\manage.py sync_startiq_search
```

Use your actual local HTTP port. Start Django from the same terminal. Run the sync again after approvals, changes or deletions. It writes approved names, industries, locations, technology names, descriptions and services, then removes records from older batches in the dedicated index. Old public text may remain in the local index until the next sync. Never use this demo index to store sensitive information.
OpenSearch receives keyword queries and returns up to 100 IDs for tie-breaking. Django verifies eligibility and supplies the actual data. The directory also works without the index or if it is unavailable.
To disable it, remove the port with `Remove-Item Env:STARTIQ_OPENSEARCH_PORT` and restart Django.

## Review and share

Inspect `git status --short --branch` and `git diff` first. Stage just this module after checking for overlapping local edits, especially any earlier logo modifications in App.tsx. Avoid committing .env, credentials, databases and node_modules. If the logo is still uncommitted, review and commit that work separately before staging the whole App.tsx file. When ready, review the staged diff, commit, then push your feature branch and open a pull request against your team's chosen base. No automatic push or merge occurs.
