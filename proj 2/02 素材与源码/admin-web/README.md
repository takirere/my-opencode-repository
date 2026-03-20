# Admin Web (Vue3)

## Run

Copy env first:

```bash
cp .env.example .env
```

```bash
npm install
npm run dev
```

Default URL: `http://localhost:5173`

## Docker
```bash
docker build -t eot-admin-web .
docker run -p 5173:80 eot-admin-web
```

## Android App (Capacitor)

### First-time setup

```bash
npm install
npm run android:build
```

Then open Android Studio project:

```bash
npm run cap:open:android
```

### Live preview on emulator (recommended)

1. Start backend first (`http://localhost:8000`).
2. Start Android emulator in Android Studio Device Manager.
3. In this folder run:

```bash
npm run dev:mobile
npm run cap:sync:android
npm run android:live
```

Notes:
- Android Live Reload uses `adb reverse`, so API can stay `http://localhost:8000/api/v1`.
- Native app auto-fallback: Android emulator prefers `10.0.2.2`, while adb-reverse/live-reload keeps using `localhost`.
- For debugging WebView, open `chrome://inspect` in Chrome.
- Timeout tuning for slow model calls can be set in `admin-web/.env.mobile`:
  - `VITE_API_TIMEOUT_MS=30000`
  - `VITE_API_LONG_TIMEOUT_MS=120000`
