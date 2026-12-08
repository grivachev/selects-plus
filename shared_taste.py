"""Shared taste: one taste model learned from your keep/reject decisions in ALL libraries.

Selects learns taste per library, so a new library starts from zero. Every library uses the same
image model (SigLIP 2), so its embeddings are comparable across libraries and one model can learn
from all of them. This trains Selects' own model (same maths, same file format) on the decisions
from every library in ~/.selects/libraries.json, then saves a copy into each library. Each library's
own decisions count CURRENT_WEIGHT times as much in its own copy, so a trip's taste can still differ.

Databases are only read. The old taste.npz is kept as taste.npz.bak-<time> (never deleted).
Selects picks the new model up on the next page load. Note: pressing Train in Selects' own
taste card retrains that library on its own decisions only, replacing the shared model there.

Run it from the Timeline (button "Train taste · all libraries") or on its own:
    <selects python> shared_taste.py
"""
import json, os, shutil, sqlite3
from datetime import datetime, timezone

import numpy as np
from selects.ml import taste as T   # Selects' own taste maths, so the result is exactly what Selects expects

REGISTRY = os.path.expanduser('~/.selects/libraries.json')
CURRENT_WEIGHT = 2.0   # how much more a library's own decisions count in its own copy
POS, NEG = ('keep', 'silver'), ('reject',)


def libraries():
    with open(REGISTRY) as f: return json.load(f).get('libraries', [])


def decisions(lib_path):
    """(X, y) from one library's swipes + SigLIP embeddings, read-only."""
    db = os.path.join(lib_path, '.selects', 'index.db')
    if not os.path.isfile(db): return np.zeros((0, 0), np.float32), np.zeros(0)
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    try:
        rows = con.execute(f"""select s.decision, e.siglip from swipes s join embeddings e on e.photo_id = s.photo_id
                               where e.siglip is not null and s.decision in ({','.join('?' * len(POS + NEG))})""",
                           POS + NEG).fetchall()
    finally: con.close()
    if not rows: return np.zeros((0, 0), np.float32), np.zeros(0)
    return np.stack([T._decode_embedding(b) for _, b in rows]), np.array([1.0 if d in POS else 0.0 for d, _ in rows])


def _fit(X, y, extra):
    """Selects' training: class-balanced weights, 20 % holdout for the AUC, then a final fit on everything."""
    n, n_pos = len(y), int(y.sum()); n_neg = n - n_pos
    sw = np.where(y == 1, n / (2.0 * n_pos), n / (2.0 * n_neg)) * extra
    rng = np.random.default_rng(T.RANDOM_SEED); hold = np.zeros(n, bool)
    for cls in (0.0, 1.0):
        idx = np.flatnonzero(y == cls); rng.shuffle(idx); hold[idx[:max(1, round(len(idx) * T.HOLDOUT_FRACTION))]] = True
    w, b = T._fit_logreg(X[~hold], y[~hold], sw[~hold])
    auc = T._auc(y[hold], T._sigmoid(X[hold] @ w + b))
    w, b = T._fit_logreg(X, y, sw)
    return w, b, auc


def train_all():
    libs = [l for l in libraries() if os.path.isdir(l.get('path', ''))]
    data = [(l, *decisions(l['path'])) for l in libs]
    data = [(l, X, y) for l, X, y in data if len(y)]
    per_lib = {l['name']: {'decisions': len(y), 'keeps': int(y.sum())} for l, X, y in data}
    if not data: raise T.TasteTrainingError('no keep/reject decisions in any library yet')
    dims = {X.shape[1] for _, X, _ in data}
    if len(dims) != 1: raise T.TasteTrainingError(f'libraries use different image models (embedding sizes {sorted(dims)})')
    X = np.concatenate([X for _, X, _ in data]); y = np.concatenate([y for _, _, y in data])
    src = np.concatenate([np.full(len(yy), i) for i, (_, _, yy) in enumerate(data)])
    n, n_pos = len(y), int(y.sum())
    if n < T.MIN_SAMPLES:
        raise T.TasteTrainingError(f'need at least {T.MIN_SAMPLES} keep/reject decisions across all libraries, have {n}')
    if min(n_pos, n - n_pos) < T.MIN_PER_CLASS:
        raise T.TasteTrainingError(f'need at least {T.MIN_PER_CLASS} keeps and {T.MIN_PER_CLASS} rejects (have {n_pos} and {n - n_pos})')

    stamp = datetime.now(timezone.utc); out = []
    for lib in libs:   # every library gets a copy, even one with no decisions yet
        i = next((k for k, (l, _, _) in enumerate(data) if l is lib), None)
        extra = np.where(src == i, CURRENT_WEIGHT, 1.0) if i is not None else np.ones(n)
        w, b, auc = _fit(X, y, extra)
        state = os.path.join(lib['path'], '.selects')
        old = os.path.join(state, T.TASTE_FILENAME)
        if os.path.isfile(old): shutil.copy2(old, f"{old}.bak-{stamp.strftime('%Y%m%d-%H%M%S')}")
        model = T.TasteModel(w=w.astype(np.float32), b=float(b), n_samples=n, auc=auc, trained_at=stamp.isoformat())
        tmp = os.path.join(state, 'taste.shared-tmp.npz')
        np.savez(tmp, w=model.w, b=np.float64(model.b), n_samples=np.int64(n),
                 auc=np.float64(auc if auc is not None else np.nan), trained_at=np.str_(model.trained_at))
        os.replace(tmp, old)   # atomic: Selects never reads a half-written file
        out.append({'library': lib['name'], 'auc': auc, 'weight': model.weight})
    return {'decisions': n, 'keeps': n_pos, 'per_library': per_lib, 'saved': out}


if __name__ == '__main__':
    print(json.dumps(train_all(), indent=2))
