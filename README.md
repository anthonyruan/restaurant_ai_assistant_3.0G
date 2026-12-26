# Restaurant AI Assistant 3.0

Creates Instagram posts for the restaurant from yesterday's top sellers (Square), the
weather (OpenWeatherMap) and upcoming holidays (Calendarific). Captions and holiday images
come from OpenAI; dish photos come from the Image Library in Cloudinary.

- `app/`: Flask API
- `frontend/`: React + Vite app
- `tests/`: backend tests
- `legacy/`: the old single-file version, not used

## Setup

Create a `.env` file in the project root (never commit it):

| Variable | Purpose |
|---|---|
| `APP_PASSWORD` | **Required.** Password for logging in. The API refuses all requests until it is set. Use a long one. |
| `SECRET_KEY` | A long random string, used to sign logins |
| `OPENAI_API_KEY` | Captions and holiday images |
| `SQUARE_ACCESS_TOKEN`, `SQUARE_LOCATION_ID` | Sales data |
| `WEATHER_API_KEY` | OpenWeatherMap |
| `HOLIDAY_API_KEY` | Calendarific |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Image Library, generated images and saved settings |
| `IG_USER_ID`, `IG_ACCESS_TOKEN` | Posting to Instagram |
| `RESTAURANT_TIMEZONE` | Optional, default `America/New_York` |
| `OPENAI_TEXT_MODEL`, `OPENAI_IMAGE_MODEL` | Optional, default `gpt-6-luna` and `gpt-image-2.6-flare` |

Changing `APP_PASSWORD` or `SECRET_KEY` logs everyone out.

## Run locally

Backend (Python 3.11+), at `http://127.0.0.1:5000`:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py
```

Frontend, at `http://localhost:5173`:

```bash
cd frontend
npm install
npm run dev
```

## Test

```bash
pip install -r requirements-dev.txt
pytest
```

```bash
cd frontend && npm run lint && npm run build
```

## Deploy

- Backend: `./build.sh`, then `gunicorn run:app` from the project root, so that
  `gunicorn.conf.py` is picked up. Set the variables above on the host.
- Frontend: build `frontend/` with `VITE_API_URL` set to the backend URL ending in `/api`.
