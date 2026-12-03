"""Task 2.7b: GPU port (PyTorch, float64) of the first detection stage of ldunn/glitch_hmm.

    ../pulsar_env/bin/python scripts/hmm/hmm_gpu.py --list <work>/list.txt [--device cuda]

Reads the same input directories that run_hmm_stage1.py prepares for Octave (kappas.dat,
freqs.dat, fdots.dat, zs.dat, params.txt, optional gaps.txt) and writes lnbf.dat in the same
format, so the two engines see identical inputs. Line-by-line port of the forward recursion in
matlab_code_logs_stable: HMM_Pulse_3dcol (forward part only; the Bayes factor uses only the
forward evidence), HMM_Pulse_3dcol_seq, fokker_plank_f, fokker_plank_pdf, colmaxf2d_r, shift_q,
logsumexp; stage1_bf.m defines what is computed.

What differs from the reference is only the order of work, not the arithmetic of the model:
- every glitch hypothesis k (glitch at step k) is advanced in one batch with the no-glitch track,
  each starting from the no-glitch state after step k-1, as HMM_Pulse_3dcol_seq does;
- several datasets are batched together, each with its own kernels.
MATLAB details kept: round() is half away from zero; arrays are flattened column-major; the
quadratic form uses a Cholesky solve (as Octave's X/V for a symmetric matrix); the glitch kernel uses a direct convolution (exact
zeros) and the reference's column trimming. The log I_0(kappa) term is common to both models at
every step and cancels in ln K.
Accepted for use only after matching Octave (docs/decisions.md, 2026-12-03).
"""

import argparse
import fcntl
import math
import os
from pathlib import Path

import numpy as np
import scipy.linalg
import scipy.special
import torch
import torch.nn.functional as F

NEG = -math.inf
BUDGET = 6e7          # elements per chunked log-sum-exp (float64: ~0.5 GB)


def mround(x):
    """MATLAB round: half away from zero."""
    return np.sign(x) * np.floor(np.abs(x) + 0.5)


def mlogsumexp(v):
    """Utilities/logsumexp.m on a vector."""
    m = np.max(v)
    m = 0.0 if np.isinf(m) else m
    return m + np.log(np.sum(np.exp(v - m)))


def fokker_plank_f(sigma, z, x, y, df):
    """Utilities/fokker_plank_f.m without the glitch part: log kernel q (Kq x m), mu, m."""
    Kq, N = len(y), len(x)
    K = (Kq - 1) // 4
    d = 3
    m = int(max(1, min(N, math.ceil(sigma * z ** 1.5 / 3 ** 0.5 * (2 * d + 1) / df))))
    if m % 2 == 0:
        m -= 1
    xq = x[:m]
    V = np.array([[z ** 3 / 3, z ** 2 / 2], [z ** 2 / 2, z]]) * sigma ** 2
    s0, s1 = xq[(m + 1) // 2 - 1], y[(Kq + 1) // 2 - 1]
    xx, yy = np.meshgrid(xq, y)                                   # (Kq, m), as MATLAB meshgrid
    # fokker_plank_pdf.m: c = 1/(2 pi)/sqrt(det V); v = sum((X/V).*X, 2); f = log(c) - v/2
    c = 1 / (2 * np.pi) / np.sqrt(np.linalg.det(V))
    X = np.column_stack([(xx - s0).ravel(order="F"), (yy - s1).ravel(order="F")])
    try:                       # X/V = (V.' \ X.').'; Octave/MATLAB try Cholesky for a symmetric V
        XV = scipy.linalg.cho_solve(scipy.linalg.cho_factor(V, lower=False), X.T).T
    except np.linalg.LinAlgError:
        XV = scipy.linalg.lu_solve(scipy.linalg.lu_factor(V.T), X.T).T
    v = np.sum(XV * X, axis=1)
    q = (np.log(c) + (-1 / 2 * v)).reshape((Kq, m), order="F")
    if np.sum(q) == 0:
        q[(Kq + 1) // 2 - 1, (m + 1) // 2 - 1] = 1
    q = q - mlogsumexp(q.ravel(order="F"))
    mu = mround(-z * y / df)[K:3 * K + 1].astype(np.int64)        # mu(K+(1:2K+1))
    return q, mu, m


def glitch_kernel(q, m, z, y, df, N, dev):
    """The glitch part of fokker_plank_f.m: log r (Kfd x 2N)."""
    Kq = len(y)
    K = (Kq - 1) // 4
    gb = mround(z * y / df) - 1
    gb0 = gb + N + m
    ind = np.arange(1, 2 * N + m + 1)[None, :]
    r0 = ((ind <= gb0[:, None]) & (ind > gb0[:, None] - 1e4)).astype(np.float64)
    # convn(r0, exp(q), 'same'): direct convolution, centred (odd kernel)
    ker = torch.from_numpy(np.exp(q)[::-1, ::-1].copy()).to(dev)[None, None]
    r = F.conv2d(torch.from_numpy(r0).to(dev)[None, None], ker, padding=(Kq // 2, m // 2))[0, 0]
    keep = list(range(0, 2 * N - 1)) + [2 * N + m - 1]            # r(:, 2N+m-(1:m)) = []
    r = r[K:3 * K + 1][:, keep]
    r = r / r.sum()
    return torch.log(r)


def log_i0(kappa):
    v = scipy.special.i0(kappa)
    return math.log(v) if np.isfinite(v) else kappa - 0.5 * math.log(2 * math.pi * kappa)


def normal_step(alpha, row_sim, QN, MU, M):
    """colmaxf2d_r.m, mode L, batched. alpha [R,K,N]; QN [S,K,K,M] (shift_q applied, -inf padded);
    MU [S,K]; out[r,k,t] = LSE_{i,j} alpha[r,i,t-mu+j-h] + QN[s,k,i,j]."""
    R, K, N = alpha.shape
    h = (M - 1) // 2
    W = F.pad(alpha, (h, h), value=NEG).unfold(2, M, 1)          # [R, K_in, N, M]
    Q = QN[row_sim]                                               # [R, K_out, K_in, M]
    D = torch.empty_like(alpha)
    C = max(1, int(BUDGET // (R * K * K * M)))
    for c0 in range(0, N, C):
        t = W[:, None, :, c0:c0 + C, :] + Q[:, :, :, None, :]
        D[:, :, c0:c0 + C] = torch.logsumexp(t, dim=(2, 4))
    idx = torch.arange(N, device=alpha.device)[None, None, :] - MU[row_sim][:, :, None]
    out = torch.gather(D, 2, idx.clamp(0, N - 1))
    return out.masked_fill((idx < 0) | (idx >= N), NEG)


def glitch_step(alpha, logr):
    """colmaxf2d_r.m, mode G: out[k, o] = LSE_{i,j} alpha[i,j] + r[i, j+N-1-o] (same for all k)."""
    K, N = alpha.shape
    W = logr.unfold(1, N, 1)                                      # [K, N+1, N], start 0..N
    starts = torch.arange(N - 1, -1, -1, device=alpha.device)     # o = 0..N-1 -> start N-1-o
    out = torch.empty(N, dtype=alpha.dtype, device=alpha.device)
    C = max(1, int(BUDGET // (K * N)))
    for o0 in range(0, N, C):
        t = alpha[:, None, :] + W[:, starts[o0:o0 + C], :]
        out[o0:o0 + C] = torch.logsumexp(t, dim=(0, 2))
    return out[None, :].expand(K, N).clone()


def stage1(datasets, dev):
    """datasets: list of dicts (z, kappa, freqs, fdots, f0, fd0, fdd, sigma, ks with MATLAB
    1-based glitch steps). All must share T and the grids. Returns ln K arrays (length T, NaN
    where not evaluated), index k-1 = 0-based gap."""
    S = len(datasets)
    fran, fdran = datasets[0]["freqs"], datasets[0]["fdots"]
    T, K, N = len(datasets[0]["z"]), len(fdran), len(fran)
    assert all(len(d["z"]) == T and np.array_equal(d["freqs"], fran) and np.array_equal(d["fdots"], fdran)
               for d in datasets)
    df, dfdot, k = fran[1] - fran[0], fdran[1] - fdran[0], (K - 1) // 2
    fdran_ext = dfdot * np.arange(-2 * k, 2 * k + 1) + fdran[(K + 1) // 2 - 1]
    fran_t = torch.from_numpy(fran).to(dev)
    fdran_t = torch.from_numpy(fdran).to(dev)
    alpha = torch.zeros((S, K, N), dtype=torch.float64, device=dev)   # no-glitch tracks
    rows = torch.empty((0, K, N), dtype=torch.float64, device=dev)    # glitch hypotheses
    row_sim = torch.empty(0, dtype=torch.long, device=dev)
    row_k = []
    sims = torch.arange(S, device=dev)
    frun = [d["f0"] for d in datasets]
    fdrun = [d["fd0"] for d in datasets]
    spawn = {}
    for b, d in enumerate(datasets):
        for kk in d["ks"]:
            spawn.setdefault(int(kk), []).append(b)
    for n in range(1, T + 1):
        ker = [fokker_plank_f(d["sigma"], float(d["z"][n - 1]), fran, fdran_ext, df) for d in datasets]
        M = max(m for _, _, m in ker)
        QN = np.full((S, K, K, M), NEG)
        for b, (q, _, m) in enumerate(ker):
            o = (M - m) // 2
            for kout in range(K):                                  # shift_q: Q(2K+1+(1:2K+1)-k, :)
                QN[b, kout, :, o:o + m] = q[2 * k + np.arange(K) - kout, :]
        QN = torch.from_numpy(QN).to(dev)
        MU = torch.from_numpy(np.stack([mu for _, mu, _ in ker])).to(dev)
        new_alpha = normal_step(alpha, sims, QN, MU, M)
        if len(row_k):
            rows = normal_step(rows, row_sim, QN, MU, M)
        if n in spawn:                                             # glitch at step n, from state n-1
            new = []
            for b in spawn[n]:
                q, _, m = ker[b]
                lr = glitch_kernel(q, m, float(datasets[b]["z"][n - 1]), fdran_ext, df, N, dev)
                new.append(glitch_step(alpha[b], lr))
            rows = torch.cat([rows, torch.stack(new)])
            row_sim = torch.cat([row_sim, torch.tensor(spawn[n], device=dev)])
            row_k += [n] * len(spawn[n])
        # emission (HMM_Pulse_3dcol.m), per dataset
        logs = torch.empty((S, K, N), dtype=torch.float64, device=dev)
        for b, d in enumerate(datasets):
            z = float(d["z"][n - 1])
            kap = float(d["kappa"][n - 1])
            fdd = d["fdd"]
            frun[b] = frun[b] - fdrun[b] * z + 0.5 * fdd * z ** 2
            fdrun[b] = fdrun[b] - fdd * z
            xf = 2 * math.pi * (z * frun[b] + 0.5 * fdrun[b] * z ** 2 + 1 / 6 * fdd * z ** 3)
            x = 2 * math.pi * (z * fran_t[None, :] + (1 / 2 * z ** 2) * fdran_t[:, None]) + xf
            logs[b] = kap * torch.cos(x) - log_i0(kap) - math.log(2 * math.pi)
        alpha = new_alpha + logs
        if len(row_k):
            rows = rows + logs[row_sim]
    E0 = torch.logsumexp(alpha.reshape(S, -1), dim=1).cpu().numpy()
    Eg = torch.logsumexp(rows.reshape(len(row_k), -1), dim=1).cpu().numpy() if row_k else []
    out = [np.full(T, np.nan) for _ in range(S)]
    for i, (b, kk) in enumerate(zip(row_sim.cpu().numpy(), row_k)):
        out[b][kk - 1] = Eg[i] - E0[b]
    return out


def load_dir(w):
    w = Path(w)
    p = np.loadtxt(w / "params.txt")
    z = np.atleast_1d(np.loadtxt(w / "zs.dat"))
    T = len(z)
    ks = np.atleast_1d(np.loadtxt(w / "gaps.txt", dtype=int)) if (w / "gaps.txt").exists() else np.arange(2, T)
    return {"z": z, "kappa": np.atleast_1d(np.loadtxt(w / "kappas.dat")), "freqs": np.loadtxt(w / "freqs.dat"),
            "fdots": np.loadtxt(w / "fdots.dat"), "f0": float(p[0]), "fd0": float(p[1]), "fdd": float(p[2]),
            "sigma": float(p[3]), "ks": [int(x) for x in ks]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--lock", default=str(Path(os.environ.get("TMPDIR", "/tmp")) / "psrglitch_gpu.lock"))
    args = ap.parse_args()
    dirs = [l.strip() for l in Path(args.list).read_text().splitlines() if l.strip()]
    data = [load_dir(w) for w in dirs]
    dev = torch.device(args.device)
    with open(args.lock, "w") as lk:                               # one GPU job at a time (4 GB card)
        fcntl.flock(lk, fcntl.LOCK_EX)
        groups = {}
        for i, d in enumerate(data):
            groups.setdefault(len(d["z"]), []).append(i)
        res = {}
        for idx in groups.values():
            for i, r in zip(idx, stage1([data[i] for i in idx], dev)):
                res[i] = r
        if dev.type == "cuda":
            torch.cuda.empty_cache()
    for i, w in enumerate(dirs):
        with open(Path(w) / "lnbf.dat", "w") as fh:
            fh.write("".join(f"{v:.10g}\n" for v in res[i]))


if __name__ == "__main__":
    main()
