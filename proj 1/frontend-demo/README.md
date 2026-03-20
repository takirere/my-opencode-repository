# HMM Frontend Demo

## 1) Start backend first

Run in `D:\opencode code\proj 1`:

```bash
py -m uvicorn hmm_api:app --host 0.0.0.0 --port 8000 --reload
```

## 2) Start frontend

Run in `D:\opencode code\proj 1\frontend-demo`:

```bash
npm install
npm run dev
```

Open the URL printed by Vite (usually `http://localhost:5173`).

## 3) Supported workflows

- Text mode: paste comma/space separated numbers
- File mode: upload `.csv`, `.xls`, `.xlsx`, then choose sheet and column
- Set `n_components` and click **Analyze**
