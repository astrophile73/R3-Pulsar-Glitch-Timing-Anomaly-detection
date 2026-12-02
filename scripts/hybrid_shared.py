"""Task 2.7 diagnostic: baseline completeness with glitches injected into REAL residuals.

    python scripts/hybrid_shared.py

For the five shared pulsars of the Dunn comparison: the published-model residuals (real noise,
whatever it is) replace the simulated noise; the v2 thresholds from task 2.6 are kept; 500
injection epochs per size, uniform between the 2nd and second-to-last TOA; same detection
definition. A single real noise realisation per pulsar, so Pd varies only over epochs.
This separates "optimism from knowing the noise model" (simulated noise drawn from the model
the test assumes) from a genuine difference between methods. Development pulsars only.
Writes results/phase2/hybrid_shared.txt.
"""

import copy
import csv
import warnings
import zlib
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
PSRS = ["J1257-1027", "J1452-6036", "J1703-4851", "J1731-4744", "J1740-3015"]
LOG_GRID = np.arange(-12.0, -5.0 + 1e-9, 0.125)
N_INJ = 500


def main():
    warnings.filterwarnings("ignore")
    from pint.residuals import Residuals

    from psrglitch.baseline import StepTest
    from psrglitch.io import load_pulsar
    from psrglitch.simulate import SimSetup, draw_epochs, fit_wrap_fit, glitch_signal

    import importlib.util
    spec = importlib.util.spec_from_file_location("cb", ROOT / "scripts/completeness_baseline.py")
    cb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cb)

    cfg = yaml.safe_load((ROOT / "configs/data.yaml").read_text())
    v2 = {r["psr"]: r for r in csv.DictReader(open(ROOT / "results/phase2/baseline_completeness_v2.csv"))}
    dunn = {r["psr"]: float(r["dfof90_1e9"]) * 1e-9 for r in csv.DictReader(open(ROOT / "data/external/dunn2022_table6.csv"))}
    lines = ["pulsar        Dunn HMM    baseline(sim)  baseline(real noise)  real/sim  real-noise event z (thr)"]
    for psr in PSRS:
        src = cfg["version_overrides"].get(psr, "pulsars")
        par = ROOT / cfg["timing_overrides"][psr] if psr in cfg["timing_overrides"] else ROOT / f"data/raw/utmost/{src}/{psr}/{psr}.par"
        model, toas, _ = load_pulsar(par, ROOT / f"data/raw/utmost/{src}/{psr}/{psr}.tim")
        m = copy.deepcopy(model)
        if "PLRedNoise" in m.components:
            m.remove_component("PLRedNoise")
        r_real = Residuals(toas, m, track_mode="use_pulse_numbers").time_resids.to_value("s")
        s = SimSetup.load(ROOT / f"data/interim/sim_cache/{psr}.npz")
        assert np.allclose(toas.get_mjds().value, s.mjd), "TOA order differs from the cache"
        T = StepTest(s)
        thr = float(v2[psr]["threshold_z"])
        d0 = T.detect(fit_wrap_fit(s, r_real))
        rng = np.random.default_rng([20261202, zlib.crc32(psr.encode())])
        ep, gap = draw_epochs(s, N_INJ, rng)
        unit = glitch_signal(s.bmjd, ep, np.ones(N_INJ))
        pd = []
        for lg in LOG_GRID:
            d = T.detect(fit_wrap_fit(s, r_real[None, :] + 10**lg * unit))
            z = T.z_at_gap(d["scores"], gap)
            pd.append(np.mean((np.nan_to_num(z, nan=-np.inf) > thr) & d["glitch_wins"]))
        l90 = cb.crossing(LOG_GRID, np.array(pd), 0.9)
        sim = 10 ** float(v2[psr]["log10_limit90"])
        lines.append(f"{psr:12s} {dunn[psr]:.2e}   {sim:.2e}       {10**l90:.2e}            {10**l90 / sim:5.2f}     "
                     f"{d0['z'][0]:+.2f} ({thr:.2f}), glitch wins: {bool(d0['glitch_wins'][0])}")
    (ROOT / "results/phase2/hybrid_shared.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
