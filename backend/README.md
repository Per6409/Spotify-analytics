# Backend - Quickstart

```bash
cd backend
cp .env.example .env  # udfyld Spotify creds og redirect URI
pip install -r requirements.txt
python app.py
```

- Gå til `http://localhost:8000/auth/login` for at linke Spotify.
- API endpoints:
  - `/api/overview?period=week`
  - `/api/top?scope=artists&period=week&limit=10`
  - `/api/heatmap?period=week`

## Fælles dev-workflow med Honcho

Installer backend-afhængighederne første gang:

```bash
pip install -r requirements.txt
```

Installer derefter frontend-afhængigheder (én gang):

```bash
cd frontend
npm install
cd ..
```

Start begge services med ét hop via Honcho:

```bash
honcho start -f Procfile.dev
```

Det kører `backend/dev_runner.py`, som automatisk seed’er dev-data (kun første gang) og starter Flask, mens frontend-serveren kører via `npm run dev`.
