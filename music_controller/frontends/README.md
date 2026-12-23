# Reelgood

Reelgood uses OMDb to search movies, series, and animated titles. Signed-in users can add titles to the shared catalog, keep a personal favorites list, and submit one 1–10 rating per title. A user's rating can be updated; the community score is the average of the latest rating from each user.

## Run locally

Request an API key from [OMDb](https://www.omdbapi.com/apikey.aspx). In PowerShell, from the `music_controller` directory, set the key and start Django:

```powershell
$env:OMDB_API_KEY = "your-omdb-api-key"
python manage.py migrate
python manage.py runserver
```

In another terminal:

```powershell
cd frontends
npm run dev
```

The frontend connects to Django on port `8000` using the same hostname as the Vite page. Set `VITE_API_BASE_URL` when the backend runs at a different address. The OMDb key is read by Django and is not exposed to the browser.
