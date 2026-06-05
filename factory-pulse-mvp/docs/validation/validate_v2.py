"""Real-data validation v2: one reading per cycle, sampled from the
steady-state (30-50s) window of the rig load profile.

This mirrors what we'd actually capture from an injection molding press —
one peak/steady pressure measurement per shot, not 100 Hz raw stream.
"""
from __future__ import annotations
import sys, types
from dataclasses import dataclass
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

# --- import production module ---
ROOT = Path("/sessions/eloquent-tender-tesla/mnt/factory-pulse-mvp/backend")
sys.path.insert(0, str(ROOT))
sys.modules['app'] = types.ModuleType('app')
sys.modules['app.models'] = types.ModuleType('app.models')

@dataclass
class Reading: hydraulic_pressure_bar: float

sys.modules['app.models'].Reading = Reading
sys.modules['app.ml'] = types.ModuleType('app.ml')
import importlib.util
spec = importlib.util.spec_from_file_location('app.ml.degradation', ROOT / 'app/ml/degradation.py')
deg = importlib.util.module_from_spec(spec)
sys.modules['app.ml.degradation'] = deg
spec.loader.exec_module(deg)

# --- load real data ---
UCI = Path("/sessions/eloquent-tender-tesla/mnt/outputs/uci_hydraulic")
ps1 = np.loadtxt(UCI/'PS1.txt')        # (2205, 6000) — pump-outlet pressure
profile = np.loadtxt(UCI/'profile.txt')
leak = profile[:,2].astype(int)        # 0=none 1=weak 2=severe

# Steady-state window: seconds 30-50 of each cycle = samples 3000..5000
window = ps1[:, 3000:5000]
cycle_pressure = window.mean(axis=1)   # one reading per cycle
print(f"Per-cycle steady-state pressure: shape={cycle_pressure.shape}")
print(f"  healthy mean={cycle_pressure[leak==0].mean():.2f} std={cycle_pressure[leak==0].std():.2f}")
print(f"  weak    mean={cycle_pressure[leak==1].mean():.2f} std={cycle_pressure[leak==1].std():.2f}")
print(f"  severe  mean={cycle_pressure[leak==2].mean():.2f} std={cycle_pressure[leak==2].std():.2f}")

# --- run the detector ---
deg.reset_machine("UCI")
buf = []
risk = np.full(len(cycle_pressure), np.nan)
slope = np.full(len(cycle_pressure), np.nan)
drift = np.full(len(cycle_pressure), np.nan)

for i, p in enumerate(cycle_pressure):
    buf.append(Reading(hydraulic_pressure_bar=float(p)))
    if len(buf) > 200: buf = buf[-200:]
    r = deg.score("UCI", buf)
    if r is not None:
        risk[i]  = r['risk_score']
        slope[i] = r['slope_bar_per_min']
        drift[i] = r['drift_pct']

# --- evaluate ---
print("\n=== Cycle-level detector scores ===")
THRESH = 0.65
predicted = (risk >= THRESH)
predicted[np.isnan(risk)] = False
warmup_mask = np.arange(len(cycle_pressure)) >= 40   # skip detector warm-up

def confmat(pred, truth, mask):
    tp = int((pred & truth & mask).sum())
    fp = int((pred & ~truth & mask).sum())
    tn = int((~pred & ~truth & mask).sum())
    fn = int((~pred & truth & mask).sum())
    prec = tp/(tp+fp) if (tp+fp) else 0
    rec = tp/(tp+fn) if (tp+fn) else 0
    f1 = 2*prec*rec/(prec+rec) if (prec+rec) else 0
    acc = (tp+tn)/(tp+fp+tn+fn) if (tp+fp+tn+fn) else 0
    return tp,fp,tn,fn,prec,rec,f1,acc

print(f"\nThreshold risk >= {THRESH} (after 40-cycle warmup)")
for name, truth in [('any leak (1 or 2)', leak>0), ('severe only (=2)', leak==2)]:
    tp,fp,tn,fn,prec,rec,f1,acc = confmat(predicted, truth, warmup_mask)
    print(f"  {name:<22} TP={tp:<4} FP={fp:<4} TN={tn:<4} FN={fn:<4}  P={prec:.2f}  R={rec:.2f}  F1={f1:.2f}  Acc={acc:.2f}")

# Time-to-detect for each leak block
print("\n=== Time-to-detect across leak blocks ===")
# Find leak blocks
runs = []; prev=leak[0]; start=0
for i in range(1,len(leak)):
    if leak[i] != prev:
        runs.append((int(prev), start, i-1)); start=i; prev=leak[i]
runs.append((int(prev), start, len(leak)-1))

leak_blocks = [r for r in runs if r[0]>0]
print(f"{'label':<6} {'start':<6} {'end':<6} {'first_cross':<12} {'lead_cycles':<12} {'mean_risk':<10}")
detect_lead = []
for lbl, s, e in leak_blocks:
    sub = risk[s:e+1]
    cross_idx = np.where(sub >= THRESH)[0]
    first_cross = s + int(cross_idx[0]) if len(cross_idx) else None
    lead = first_cross - s if first_cross is not None else None
    mean_r = np.nanmean(sub)
    print(f"{lbl:<6} {s:<6} {e:<6} {first_cross if first_cross is not None else '—':<12} {lead if lead is not None else '—':<12} {mean_r:<10.2f}")
    if lead is not None: detect_lead.append(lead)

if detect_lead:
    print(f"\nMean lead to detection across {len(detect_lead)} leak blocks: {np.mean(detect_lead):.1f} cycles")

# --- chart ---
fig, axes = plt.subplots(3, 1, figsize=(13, 8), sharex=True)

ax = axes[0]
ax.plot(cycle_pressure, lw=0.8, color='#374151')
ax.set_ylabel('PS1 steady-state\npressure (bar)')
ax.set_title('Real hydraulic test rig — pressure vs detector output (2205 cycles)')

ax = axes[1]
ax.plot(risk, lw=0.9, color='#c2410c', label='risk_score')
ax.axhline(THRESH, color='#dc2626', ls='--', lw=0.8, label=f'threshold {THRESH}')
ax.set_ylabel('risk_score'); ax.set_ylim(0, 1.02)
ax.legend(loc='upper right')

ax = axes[2]
# Color band per pump-leakage label
colors = {0:'#dcfce7', 1:'#fef3c7', 2:'#fee2e2'}
for lbl, s, e in runs:
    ax.axvspan(s, e+1, color=colors[lbl], alpha=0.9)
ax.set_ylabel('pump-leak\nlabel (truth)'); ax.set_xlabel('cycle index')
ax.set_yticks([])
# Legend
from matplotlib.patches import Patch
ax.legend(handles=[
    Patch(color=colors[0], label='label 0 — healthy'),
    Patch(color=colors[1], label='label 1 — weak'),
    Patch(color=colors[2], label='label 2 — severe'),
], loc='upper right', ncol=3)

plt.tight_layout()
out = '/sessions/eloquent-tender-tesla/mnt/outputs/uci_hydraulic/detector_vs_truth.png'
plt.savefig(out, dpi=120)
print(f"\nSaved chart → {out}")
