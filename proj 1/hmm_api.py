from __future__ import annotations

import os
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from scipy.stats import norm


TEMP_DIR = Path(tempfile.gettempdir()) / "hmm_uploads"
TEMP_DIR.mkdir(parents=True, exist_ok=True)
TTL_SECONDS = 30 * 60
_FILE_REGISTRY: Dict[str, Dict[str, Any]] = {}


class GaussianHMM:
    def __init__(
        self,
        n_components: int = 3,
        covariance_type: str = "diag",
        n_iter: int = 500,
        tol: float = 1e-4,
        random_state: int | None = None,
        init_startprob: np.ndarray | None = None,
        init_transmat: np.ndarray | None = None,
    ):
        self.n_components = n_components
        self.covariance_type = covariance_type
        self.n_iter = n_iter
        self.tol = tol
        self.random_state = random_state
        self.init_startprob = init_startprob
        self.init_transmat = init_transmat

        self.startprob_ = None
        self.transmat_ = None
        self.means_ = None
        self.covars_ = None
        self._model_score = None

    def _init_params(self, x: np.ndarray) -> None:
        n_samples, _ = x.shape
        rng = np.random.default_rng(self.random_state)

        if self.init_startprob is not None:
            start = np.asarray(self.init_startprob, dtype=float)
            start = np.clip(start, 1e-12, None)
            self.startprob_ = start / start.sum()
        else:
            self.startprob_ = np.ones(self.n_components) / self.n_components

        if self.init_transmat is not None:
            trans = np.asarray(self.init_transmat, dtype=float)
            trans = np.clip(trans, 1e-12, None)
            self.transmat_ = trans / trans.sum(axis=1, keepdims=True)
        else:
            self.transmat_ = rng.dirichlet(np.ones(self.n_components), size=self.n_components)

        self.means_ = x[rng.choice(n_samples, self.n_components, replace=False)]
        self.covars_ = np.tile(np.var(x, axis=0), (self.n_components, 1))

    def _compute_log_likelihood(self, x: np.ndarray) -> np.ndarray:
        log_prob = np.zeros((x.shape[0], self.n_components))
        for i in range(self.n_components):
            log_prob[:, i] = norm.logpdf(
                x,
                loc=self.means_[i],
                scale=np.sqrt(self.covars_[i]),
            ).ravel()
        return log_prob

    def _viterbi(self, x: np.ndarray, log_transmat: np.ndarray, log_startprob: np.ndarray):
        n_samples = x.shape[0]
        log_prob = self._compute_log_likelihood(x)
        viterbi = np.zeros((n_samples, self.n_components))
        backpointer = np.zeros((n_samples, self.n_components), dtype=int)
        viterbi[0] = log_startprob + log_prob[0]

        for t in range(1, n_samples):
            for j in range(self.n_components):
                scores = viterbi[t - 1] + log_transmat[:, j]
                backpointer[t, j] = np.argmax(scores)
                viterbi[t, j] = np.max(scores) + log_prob[t, j]

        best_path = np.zeros(n_samples, dtype=int)
        best_path[-1] = np.argmax(viterbi[-1])
        for t in range(n_samples - 2, -1, -1):
            best_path[t] = backpointer[t + 1, best_path[t + 1]]
        return best_path, np.max(viterbi[-1])

    def fit(self, x: np.ndarray):
        x = np.atleast_2d(x)
        n_samples, _ = x.shape
        self._init_params(x)
        log_transmat = np.log(self.transmat_ + 1e-10)
        log_startprob = np.log(self.startprob_ + 1e-10)

        for _ in range(self.n_iter):
            log_prob = self._compute_log_likelihood(x)
            log_fwd = np.zeros((n_samples, self.n_components))
            log_fwd[0] = log_startprob + log_prob[0]
            for t in range(1, n_samples):
                for j in range(self.n_components):
                    log_fwd[t, j] = np.max(log_fwd[t - 1] + log_transmat[:, j]) + log_prob[t, j]
                log_fwd[t] -= np.max(log_fwd[t])

            log_backward = np.zeros((n_samples, self.n_components))
            for t in range(n_samples - 2, -1, -1):
                for i in range(self.n_components):
                    log_backward[t, i] = np.max(log_transmat[i] + log_prob[t + 1] + log_backward[t + 1])
                log_backward[t] -= np.max(log_backward[t])

            log_gamma = log_fwd + log_backward
            log_gamma -= np.max(log_gamma, axis=1, keepdims=True)
            gamma = np.exp(log_gamma)

            self.startprob_ = gamma[0] / gamma[0].sum()
            log_startprob = np.log(self.startprob_ + 1e-10)

            for i in range(self.n_components):
                self.means_[i] = (gamma[:, i].dot(x)) / (gamma[:, i].sum() + 1e-10)
                diff = x - self.means_[i]
                self.covars_[i] = (gamma[:, i].dot(diff * diff)) / (gamma[:, i].sum() + 1e-10)

            xi_sum = np.zeros((self.n_components, self.n_components))
            for t in range(n_samples - 1):
                for i in range(self.n_components):
                    for j in range(self.n_components):
                        xi_sum[i, j] += np.exp(
                            log_fwd[t, i]
                            + log_transmat[i, j]
                            + log_prob[t + 1, j]
                            + log_backward[t + 1, j]
                            - np.max(log_fwd[t] + log_backward[t])
                        )

            xi_sum += 1e-10
            self.transmat_ = xi_sum / xi_sum.sum(axis=1, keepdims=True)
            log_transmat = np.log(self.transmat_ + 1e-10)
            current_score = np.max(log_fwd[-1])
            if self._model_score is not None and abs(current_score - self._model_score) < self.tol:
                break
            self._model_score = current_score

        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        x = np.atleast_2d(x)
        log_transmat = np.log(self.transmat_ + 1e-10)
        log_startprob = np.log(self.startprob_ + 1e-10)
        return self._viterbi(x, log_transmat, log_startprob)[0]


class AnalyzeSequenceRequest(BaseModel):
    observations: List[float] = Field(..., min_length=2)
    n_components: int = Field(default=3, ge=1)

    @field_validator("observations")
    @classmethod
    def validate_observations(cls, values: List[float]) -> List[float]:
        arr = np.asarray(values, dtype=float)
        if np.any(~np.isfinite(arr)):
            raise ValueError("observations must not contain NaN or Inf")
        return values


class AnalyzeFileRequest(BaseModel):
    file_id: str
    sheet_name: str
    column_name: str
    n_components: int = Field(default=3, ge=1)


class Segment(BaseModel):
    state: int
    start: int
    end: int


class AnalyzeSequenceResponse(BaseModel):
    observations: List[float]
    hidden_states: List[int]
    transition_matrix: List[List[float]]
    means: List[float]
    variances: List[float]
    segments: List[Segment]


app = FastAPI(title="Gaussian HMM Sequence API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _cleanup_expired_files() -> None:
    now = time.time()
    expired = [fid for fid, meta in _FILE_REGISTRY.items() if now > meta["expires_at"]]
    for fid in expired:
        path = Path(_FILE_REGISTRY[fid]["path"])
        if path.exists():
            try:
                path.unlink()
            except OSError:
                pass
        del _FILE_REGISTRY[fid]


def _coerce_cell(v: Any) -> Any:
    if pd.isna(v):
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return float(v)
    return str(v)


def _read_file_to_sheets(file_path: Path, suffix: str) -> Dict[str, pd.DataFrame]:
    if suffix == ".csv":
        try:
            df = pd.read_csv(file_path)
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding="gbk")
        return {"CSV": df}

    if suffix in {".xlsx", ".xls"}:
        engine = "openpyxl" if suffix == ".xlsx" else "xlrd"
        try:
            return pd.read_excel(file_path, sheet_name=None, engine=engine)
        except ImportError as exc:
            raise HTTPException(
                status_code=500,
                detail=f"Missing Excel dependency for {suffix}: {exc}",
            ) from exc

    raise HTTPException(status_code=400, detail="Unsupported file type. Use csv/xls/xlsx")


def _build_segments(hidden_states: List[int]) -> List[Segment]:
    if not hidden_states:
        return []
    segments: List[Segment] = []
    start = 0
    for i in range(1, len(hidden_states)):
        if hidden_states[i] != hidden_states[i - 1]:
            segments.append(Segment(state=hidden_states[start], start=start, end=i - 1))
            start = i
    segments.append(Segment(state=hidden_states[start], start=start, end=len(hidden_states) - 1))
    return segments


def _run_hmm(observations: np.ndarray, n_components: int) -> AnalyzeSequenceResponse:
    n_samples = observations.shape[0]
    if n_components > n_samples:
        raise HTTPException(
            status_code=400,
            detail=f"n_components={n_components} cannot exceed n_samples={n_samples}",
        )

    x = observations.reshape(-1, 1)
    try:
        init_startprob = np.zeros(n_components)
        init_startprob[0] = 1.0
        init_transmat = np.full((n_components, n_components), 0.05 / max(n_components - 1, 1))
        np.fill_diagonal(init_transmat, 0.95)

        model = GaussianHMM(
            n_components=n_components,
            covariance_type="diag",
            n_iter=800,
            tol=1e-4,
            random_state=42,
            init_startprob=init_startprob,
            init_transmat=init_transmat,
        )
        model.fit(x)
        hidden_states = model.predict(x).astype(int).tolist()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"HMM training/decoding failed: {exc}") from exc

    variances = model.covars_.reshape(-1).tolist()
    return AnalyzeSequenceResponse(
        observations=observations.astype(float).tolist(),
        hidden_states=hidden_states,
        transition_matrix=model.transmat_.tolist(),
        means=model.means_.reshape(-1).tolist(),
        variances=variances,
        segments=_build_segments(hidden_states),
    )


@app.post("/api/file_preview")
async def file_preview(file: UploadFile = File(...)) -> Dict[str, Any]:
    _cleanup_expired_files()
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in {".csv", ".xls", ".xlsx"}:
        raise HTTPException(status_code=400, detail="Only csv/xls/xlsx files are supported")

    file_id = uuid.uuid4().hex
    safe_name = f"{file_id}{suffix}"
    save_path = TEMP_DIR / safe_name
    content = await file.read()
    save_path.write_bytes(content)

    _FILE_REGISTRY[file_id] = {
        "path": str(save_path),
        "suffix": suffix,
        "expires_at": time.time() + TTL_SECONDS,
        "original_name": file.filename,
    }

    sheets = _read_file_to_sheets(save_path, suffix)
    columns_map: Dict[str, List[str]] = {}
    preview_map: Dict[str, List[Dict[str, Any]]] = {}

    for sheet_name, df in sheets.items():
        cols = [str(c) for c in df.columns.tolist()]
        columns_map[sheet_name] = cols
        preview_df = df.head(8).copy()
        preview_records = []
        for _, row in preview_df.iterrows():
            preview_records.append({str(k): _coerce_cell(v) for k, v in row.to_dict().items()})
        preview_map[sheet_name] = preview_records

    return {
        "file_id": file_id,
        "file_name": file.filename,
        "file_type": suffix.replace(".", ""),
        "sheets": list(sheets.keys()),
        "columns_map": columns_map,
        "preview_map": preview_map,
    }


@app.post("/api/analyze_sequence", response_model=AnalyzeSequenceResponse)
def analyze_sequence(req: AnalyzeSequenceRequest) -> AnalyzeSequenceResponse:
    obs = np.asarray(req.observations, dtype=float)
    return _run_hmm(obs, req.n_components)


@app.post("/api/analyze_file", response_model=AnalyzeSequenceResponse)
def analyze_file(req: AnalyzeFileRequest) -> AnalyzeSequenceResponse:
    _cleanup_expired_files()
    meta = _FILE_REGISTRY.get(req.file_id)
    if not meta:
        raise HTTPException(status_code=404, detail="file_id not found or expired")

    file_path = Path(meta["path"])
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Uploaded file does not exist")

    sheets = _read_file_to_sheets(file_path, meta["suffix"])
    if req.sheet_name not in sheets:
        raise HTTPException(status_code=400, detail=f"sheet_name '{req.sheet_name}' not found")

    df = sheets[req.sheet_name]
    if req.column_name not in df.columns:
        raise HTTPException(status_code=400, detail=f"column_name '{req.column_name}' not found")

    series = pd.to_numeric(df[req.column_name], errors="coerce").dropna()
    obs = series.to_numpy(dtype=float)
    if obs.size < 2:
        raise HTTPException(status_code=400, detail="Selected column has fewer than 2 valid numeric values")
    if np.any(~np.isfinite(obs)):
        raise HTTPException(status_code=400, detail="Selected column contains non-finite values")

    return _run_hmm(obs, req.n_components)


@app.get("/")
def health_check() -> Dict[str, str]:
    return {"status": "ok", "message": "Gaussian HMM API is running"}
