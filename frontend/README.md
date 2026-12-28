# Frontend

React UI for the AI assistant API: admin setup, sign-in, questions and answers, Markdown upload and user permissions.

## Run

Start the API on port 8000, then:

```sh
npm install
npm run dev
```

Open http://localhost:5173. If the API runs elsewhere, set its address in `.env.local`:

```
API_TARGET=http://localhost:9000
```

## Deploy

`npm run build` writes static files to `dist/`. Serve them with a fallback to `index.html`, and
proxy `/api/*` to the API on the same origin **with the `/api` prefix removed**. The API has no CORS
configuration, so a different origin won't work.

## Backend gaps

`src/workarounds.ts` holds the stand-ins for data the API doesn't expose, and names the endpoint
that would replace each one.
