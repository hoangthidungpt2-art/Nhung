#!/usr/bin/env python3
"""Exact-statevector QAOA for the 9-bit intervention QUBO.

Reproduces the Hamiltonian convention in the 2026-11-03 report.
Run from any directory: python scripts/qaoa_qubo_9q.py
Dependencies: numpy, scipy, matplotlib.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Save figures; never open an interactive window.
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import differential_evolution

# Resolve output paths relative to this script, so execution is independent
# of the caller's current working directory.
ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "ket_qua"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Problem data and canonical bit order: x1,...,x5,y0,...,y3.
COSTS = np.array([3, 4, 2, 5, 3], dtype=int)
VALUES = np.array([6, 7, 3, 10, 4], dtype=int)
BUDGET = 9
PENALTY = 31
SLACK_WEIGHTS = np.array([1, 2, 4, 8], dtype=int)
R = np.concatenate([COSTS, SLACK_WEIGHTS])
W = np.concatenate([-VALUES, np.zeros(4, dtype=int)])
N = 9
SEED = 20261103
POPsize = 16
MAXITER = 550
TOL = 1e-9

# Enumerate all computational basis states in canonical left-to-right order.
STATES = np.array(
    [[(k >> (N - 1 - j)) & 1 for j in range(N)] for k in range(2**N)],
    dtype=np.int8,
)
X_BITS = STATES[:, :5]
Y_BITS = STATES[:, 5:]
COST_TOTAL = X_BITS @ COSTS
SLACK_TOTAL = Y_BITS @ SLACK_WEIGHTS
BENEFIT = X_BITS @ VALUES
RESIDUAL = COST_TOTAL + SLACK_TOTAL - BUDGET
VALID = RESIDUAL == 0
OPT_BITS = "010100000"
OPT_INDEX = int(OPT_BITS, 2)
OPT_MASK = STATES[OPT_INDEX].copy()
OPT_ENERGY = -17

# Original QUBO energy E = -v.x + P(cost + slack - B)^2.
ENERGY = -BENEFIT + PENALTY * RESIDUAL**2

# Symmetric Q convention from the report: E = 2511 + u.T @ Q @ u.
Q = np.empty((N, N), dtype=float)
for i in range(N):
    Q[i, i] = PENALTY * (R[i] ** 2 - 2 * BUDGET * R[i]) + W[i]
    for j in range(N):
        if i != j:
            Q[i, j] = PENALTY * R[i] * R[j]
Q_CONSTANT = PENALTY * BUDGET**2

# Pauli-Z Hamiltonian after u_i=(1-Z_i)/2.
# H_C = 2651 I + sum_i h_i Z_i + sum_(i<j) J_ij Z_i Z_j.
H_CONSTANT = 2651.0
H_LINEAR = -0.5 * (Q_CONSTANT * 0 + (PENALTY * (R**2 - 2 * BUDGET * R) + W))
# The expression above is -Q_ii/2. Cross terms in u.T Q u contribute
# to each Z_i field: -1/2 * sum_(j != i) Q_ij.
H_LINEAR -= 0.5 * (Q.sum(axis=1) - np.diag(Q))
H_COUPLING = np.zeros((N, N), dtype=float)
for i in range(N):
    for j in range(i + 1, N):
        H_COUPLING[i, j] = Q[i, j] / 2.0

# Independently derive h,J from the compact squared-penalty expression;
# these are the report's exact coefficients.
EXPECTED_H = np.array([-648, -864.5, -432.5, -1080, -649, -217, -434, -868, -1736], dtype=float)
EXPECTED_J = PENALTY / 2.0 * np.outer(R, R)
np.fill_diagonal(EXPECTED_J, 0.0)
if not np.allclose(H_LINEAR, EXPECTED_H):
    raise RuntimeError(f"Pauli-Z linear coefficients mismatch: {H_LINEAR}")
if not np.allclose(H_COUPLING, np.triu(EXPECTED_J, 1)):
    raise RuntimeError("Pauli-Z coupling coefficients mismatch")

# Computational-basis eigenvalues of H_C, evaluated from the Pauli-Z form.
Z_STATES = 1 - 2 * STATES
HC_FROM_Z = np.full(2**N, H_CONSTANT, dtype=float) + Z_STATES @ H_LINEAR
for i in range(N):
    for j in range(i + 1, N):
        HC_FROM_Z += H_COUPLING[i, j] * Z_STATES[:, i] * Z_STATES[:, j]
if not np.allclose(HC_FROM_Z, ENERGY):
    raise RuntimeError("Pauli-Z Hamiltonian does not reproduce original QUBO energy")

# Positive affine normalization used in the report. The constant shift is
# irrelevant to probabilities; scale is retained for numerical angle search.
E_MIN = int(ENERGY.min())
E_MAX = int(ENERGY.max())
ENERGY_RANGE = E_MAX - E_MIN
if (E_MIN, E_MAX, ENERGY_RANGE) != (-17, 16369, 16386):
    raise RuntimeError(f"Unexpected energy range: {E_MIN}, {E_MAX}")
H_TILDE_EIGENVALUES = (ENERGY - OPT_ENERGY) / ENERGY_RANGE

# Precompute mixer rotation matrix and apply RX(2 beta) to each qubit.
def apply_mixer(state: np.ndarray, beta: float) -> np.ndarray:
    c, s = np.cos(beta), np.sin(beta)
    rx = np.array([[c, -1j * s], [-1j * s, c]], dtype=np.complex128)
    tensor = state.reshape((2,) * N)
    for axis in range(N):
        tensor = np.tensordot(rx, tensor, axes=(1, axis))
        tensor = np.moveaxis(tensor, 0, axis)
    return tensor.reshape(-1)

PLUS_STATE = np.full(2**N, 1 / np.sqrt(2**N), dtype=np.complex128)


def statevector(angles: np.ndarray, p: int) -> np.ndarray:
    """angles = [gamma_1..gamma_p, beta_1..beta_p]."""
    gammas = np.asarray(angles[:p], dtype=float)
    betas = np.asarray(angles[p:], dtype=float)
    state = PLUS_STATE.copy()
    for gamma, beta in zip(gammas, betas):
        state *= np.exp(-1j * gamma * H_TILDE_EIGENVALUES)
        state = apply_mixer(state, beta)
    return state


def metrics(probabilities: np.ndarray) -> dict[str, float]:
    probabilities = np.asarray(probabilities, dtype=float)
    probabilities = probabilities / probabilities.sum()
    expected_hc = float(probabilities @ ENERGY)
    p_opt = float(probabilities[OPT_INDEX])
    p_valid = float(probabilities[VALID].sum())
    # Approximation ratio is explicitly conditional on a strictly valid
    # (cost + measured slack = budget) output, avoiding rewarding invalid bits.
    conditional_benefit = (
        float(probabilities[VALID] @ BENEFIT[VALID] / p_valid)
        if p_valid > 0 else float("nan")
    )
    approx_ratio = conditional_benefit / float(VALUES[1] + VALUES[3])
    return {
        "expected_hc": expected_hc,
        "approx_ratio": approx_ratio,
        "p_opt": p_opt,
        "p_valid": p_valid,
    }


def objective(angles: np.ndarray, p: int) -> float:
    probs = np.abs(statevector(angles, p)) ** 2
    return float(probs @ H_TILDE_EIGENVALUES)


def optimize_depth(p: int):
    bounds = [(0.0, 4.0 * np.pi)] * p + [(0.0, np.pi)] * p
    result = differential_evolution(
        objective,
        bounds=bounds,
        args=(p,),
        seed=SEED,
        popsize=POPsize,
        maxiter=MAXITER,
        tol=TOL,
        polish=True,
        workers=1,
        updating="immediate",
        disp=False,
    )
    probs = np.abs(statevector(result.x, p)) ** 2
    return result, metrics(probs), probs


def plot_distribution(probabilities: np.ndarray, p: int) -> Path:
    # Top 10 plus the optimum even when it is outside the top 10.
    top = list(np.argsort(probabilities)[::-1][:10])
    if OPT_INDEX not in top:
        top.append(OPT_INDEX)
    # Keep descending probability order, with the forced optimum retained.
    top = sorted(set(top), key=lambda idx: probabilities[idx], reverse=True)
    labels = [format(idx, f"0{N}b") for idx in top]
    vals = probabilities[top] * 100.0
    colors = [
        "#16803c" if idx == OPT_INDEX else
        ("#4c78a8" if VALID[idx] else "#b8b8b8")
        for idx in top
    ]
    fig_width = max(11, 0.72 * len(top))
    fig, ax = plt.subplots(figsize=(fig_width, 6.2))
    bars = ax.bar(np.arange(len(top)), vals, color=colors, edgecolor="black", linewidth=0.45)
    ax.set_xticks(np.arange(len(top)))
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=9)
    ax.set_ylabel("Xác suất đo (%)")
    ax.set_xlabel("Trạng thái theo thứ tự x1 x2 x3 x4 x5 y0 y1 y2 y3")
    ax.set_title(f"Phân phối đo QAOA 9 qubit — p={p} (top 10 + nghiệm tối ưu)")
    ax.grid(axis="y", alpha=0.25)
    max_val = max(float(vals.max()), 0.05)
    ax.set_ylim(0, max_val * 1.24 + 0.02)
    for bar, value in zip(bars, vals):
        if value > 0:
            ax.annotate(
                f"{value:.3f}%",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 5), textcoords="offset points",
                ha="center", va="bottom", fontsize=8,
                clip_on=True,
            )
    from matplotlib.patches import Patch
    ax.legend(handles=[
        Patch(facecolor="#16803c", edgecolor="black", label="Nghiệm tối ưu"),
        Patch(facecolor="#4c78a8", edgecolor="black", label="Trạng thái hợp lệ khác"),
        Patch(facecolor="#b8b8b8", edgecolor="black", label="Trạng thái không hợp lệ"),
    ], loc="upper right", frameon=True)
    fig.tight_layout()
    path = OUT_DIR / f"qaoa_9q_p{p}.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return path


def print_result(p: int, result, m: dict[str, float], figure: Path) -> None:
    angles = result.x
    gammas = angles[:p]
    betas = angles[p:]
    print(f"\n===== QAOA p={p} =====")
    print("gamma =", np.array2string(gammas, precision=10, separator=", "))
    print("beta  =", np.array2string(betas, precision=10, separator=", "))
    print(f"<H_C>                 = {m['expected_hc']:.10f}")
    print(f"Tỷ số xấp xỉ          = {m['approx_ratio']:.10%}")
    print(f"P(nghiệm tối ưu)      = {m['p_opt']:.10%}")
    print(f"P(trạng thái hợp lệ)  = {m['p_valid']:.10%}")
    print(f"DE success={result.success}; message={result.message}")
    print(f"Hình: {figure}")


def main() -> None:
    print("QUBO 9 qubit — statevector NumPy, tối ưu Differential Evolution")
    print(f"Seed Differential Evolution: {SEED}")
    print(f"QUBO constant={Q_CONSTANT}; Pauli-Z constant={H_CONSTANT}")
    print("h =", H_LINEAR.tolist())
    print("J_ij = 15.5 * r_i * r_j, i < j; r =", R.tolist())
    print(f"Vét cạn: {2**N} trạng thái; nghiệm tối ưu={OPT_BITS}; E_min={ENERGY.min()}")
    print(f"Số trạng thái hợp lệ cost + slack = {BUDGET}: {int(VALID.sum())}")

    rows = []
    for p in (1, 2):
        result, m, probs = optimize_depth(p)
        figure = plot_distribution(probs, p)
        print_result(p, result, m, figure)
        row = {
            "p": p,
            "gamma1": result.x[0],
            "beta1": result.x[p],
            "gamma2": result.x[1] if p == 2 else "",
            "beta2": result.x[3] if p == 2 else "",
            "expected_HC": m["expected_hc"],
            "approx_ratio": m["approx_ratio"],
            "p_optimal": m["p_opt"],
            "p_valid": m["p_valid"],
        }
        rows.append(row)

    # Uniform random computational-basis measurement baseline.
    random_probs = np.full(2**N, 1.0 / (2**N), dtype=float)
    random_m = metrics(random_probs)
    print("\n===== Mốc đoán ngẫu nhiên (phân phối đều 512 trạng thái) =====")
    print(f"<H_C>                 = {random_m['expected_hc']:.10f}")
    print(f"Tỷ số xấp xỉ          = {random_m['approx_ratio']:.10%}")
    print(f"P(nghiệm tối ưu)      = {random_m['p_opt']:.10%} (1/512)")
    print(f"P(trạng thái hợp lệ)  = {random_m['p_valid']:.10%} (19/512)")
    rows.append({
        "p": "random",
        "gamma1": "", "beta1": "", "gamma2": "", "beta2": "",
        "expected_HC": random_m["expected_hc"],
        "approx_ratio": random_m["approx_ratio"],
        "p_optimal": random_m["p_opt"],
        "p_valid": random_m["p_valid"],
    })

    csv_path = OUT_DIR / "qaoa_9q.csv"
    fields = ["p", "gamma1", "beta1", "gamma2", "beta2", "expected_HC",
              "approx_ratio", "p_optimal", "p_valid"]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nCSV đã lưu: {csv_path}")
    print("Định nghĩa tỷ số xấp xỉ: E[lợi ích | trạng thái hợp lệ] / 17.")


if __name__ == "__main__":
    main()
