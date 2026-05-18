# Serpzilla Universal Search

Serpzilla Universal Search is a small local web app that checks whether a website is available in Serpzilla across rental links and article placements.

The app is designed for non-technical users: it runs in a browser on the user's own computer and does not require any programming knowledge.

## What This Tool Does

Enter one website URL, for example:

```text
https://example.com/
```

The app searches Serpzilla across these link types:

- Niche Edits
- Contextual
- Sitewide
- Advertiser Article
- Publisher Article
- In the News
- In the Archives

For each link type, the app shows whether the site was found, the available price, matched URL, key metrics, and Serpzilla IDs useful for support or follow-up work.

## Important Notes

- This app only searches Serpzilla.
- It does not buy links.
- It does not create placements.
- It does not modify your Serpzilla account.
- Serpzilla login and API token are used only while you run the search.
- For repeated use, credentials can be stored in a local `.env` file.
- The `.env` file is ignored by git and must not be committed or shared publicly.
- The API token is not rendered back into the page after search.
- Docker exposes the app on local host only: `127.0.0.1:8000`.

## What You Need Before Starting

You need:

- A Serpzilla account login
- A Serpzilla API token
- An existing Serpzilla Project ID
- An existing Serpzilla URL ID
- Docker Desktop installed on your computer

Serpzilla requires project context for search. Article searches use `Project ID`; rental Niche Edits and Contextual searches use `URL ID`; Sitewide search uses `Project ID`.

## Installation Guide for Non-Technical Users

### Step 1. Install Docker Desktop

Docker Desktop is the program that runs this app locally on your computer.

Download Docker Desktop:

- Windows: https://docs.docker.com/desktop/setup/install/windows-install/
- Mac: https://docs.docker.com/desktop/setup/install/mac-install/

Install Docker Desktop using the default settings.

After installation, open Docker Desktop and wait until it says Docker is running.

### Step 2. Download This Project

On this GitHub page, click the green `Code` button, then click `Download ZIP`.

Unzip the downloaded file.

You should now have a folder named something like:

```text
serpzilla-universal-search
```

### Step 3. Open a Terminal in the Project Folder

#### On Windows

Open the unzipped project folder.

Click the address bar at the top of File Explorer, type:

```text
cmd
```

Press `Enter`.

#### On Mac

Open the unzipped project folder in Finder.

Right-click the folder and choose `New Terminal at Folder`.

If you do not see this option, open the `Terminal` app manually and drag the project folder into the Terminal window after typing `cd `.

Example:

```bash
cd /path/to/serpzilla-universal-search
```

### Step 4. Start the App

Before starting the app, create your local credentials file.

In the project folder, find this file:

```text
.env.example
```

Make a copy of it and rename the copy to:

```text
.env
```

Open `.env` in any text editor and fill in your Serpzilla details:

```env
SERPZILLA_LOGIN=name@example.com
SERPZILLA_API_TOKEN=your-api-token-here
SERPZILLA_PROJECT_ID=123456
SERPZILLA_URL_ID=123456
```

Save the file.

The `.env` file stays only on your computer. Do not upload it to GitHub and do not send it to anyone.

In the terminal, run:

```bash
docker compose up --build
```

The first launch can take a few minutes because Docker needs to download and prepare everything.

When it finishes starting, you should see logs from `uvicorn` and the app will be available in your browser.

### Step 5. Open the App

Open your browser and go to:

```text
http://localhost:8000
```

You will see the Serpzilla Universal Search screen.

### Step 6. Run a Search

Fill in:

- Site URL or domain

If you created the `.env` file, Serpzilla login, Project ID, and URL ID will already be filled in. The API token field can stay empty; the app will use the token from `.env`.

Then click:

```text
Search all link types
```

The app will check all supported Serpzilla link types and show the results in one table.

## How to Stop the App

Go back to the terminal where the app is running.

Press:

```text
Ctrl + C
```

If you started it in the background, run:

```bash
docker compose down
```

## Troubleshooting

### Docker is not running

Open Docker Desktop and wait until it fully starts. Then run the command again:

```bash
docker compose up --build
```

### Port 8000 is already in use

Another app may already be using port `8000`.

Open `docker-compose.yml` and change:

```yaml
ports:
  - "127.0.0.1:8000:8000"
```

to:

```yaml
ports:
  - "127.0.0.1:8010:8000"
```

Then run:

```bash
docker compose up --build
```

Open:

```text
http://localhost:8010
```

### Login or API token error

Check that:

- Your Serpzilla login is correct.
- Your API token is correct.
- Your Serpzilla account has API access.
- The Project ID and URL ID belong to the same account.
- If you use `.env`, save the file and restart Docker after changing it.

### Search returns no result

This usually means the domain was not found for that specific link type.

The app matches domains exactly, treating `www.example.com` and `example.com` as the same site.

## Developer Setup

For local development without Docker:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000
```

Run tests:

```bash
python3 -m unittest
```

## Technical Details

Serpzilla uses two-step authentication:

1. `POST https://app.serpzilla.com/login`
2. `GET https://app.serpzilla.com/auth`

The app keeps the returned `AUTH_TICKET` cookie and JWT token only in memory while processing the request.

Search endpoints used:

- `POST /rest/SearchPermanent/projectId/{projectId}`
- `POST /rest/SearchRent/rent/table/urlId/{urlId}`
- `POST /rest/SearchRent/context/table/urlId/{urlId}`
- `POST /rest/SearchRent/sitewide/projectId/{projectId}`

Rental endpoints are asynchronous, so the app polls the corresponding `getResult` endpoint until Serpzilla marks the search as complete or the request times out.

## License

Internal client utility. Add a license before distributing more broadly.
