import pandas as pd
import numpy as np
import json

SUBJECT_LABELS = {
    "Бүлэг I. Түүх": "Түүх",
    "Бүлэг II. Физик": "Физик",
    "Бүлэг III. Хими": "Хими",
    "Бүлэг IV. Газар зүй": "Газар зүй",
    "Бүлэг V. Англи хэл": "Англи хэл",
    "Бүлэг VI. Биологи": "Биологи",
    "Бүлэг VII. Математик": "Математик",
    "Бүлэг VIII. Монгол хэл": "Монгол хэл",
    "Бүлэг IX. Орос хэл": "Орос хэл",
    "Бүлэг X. Нийгэм судлал": "Нийгэм судлал",
}
GRADE_ORDER = ["A","A-","B","B-","C","C-","D","D-","F"]
STATE_TO_GEO = {
    "Улаанбаатар":      "Ulaanbaatar",
    "Архангай аймаг":   "Arkhangai",
    "Баян-Өлгий аймаг": "Bayan-Ulgii",
    "Баянхонгор аймаг": "Bayankhongor",
    "Булган аймаг":     "Bulgan",
    "Говь-Алтай аймаг": "GoviAltai",
    "Говьсүмбэр аймаг": "Govisumber",
    "Дархан-Уул аймаг": "Darkhan-Uul",
    "Дорноговь аймаг":  "Dornogovi",
    "Дорнод аймаг":     "Dornod",
    "Дундговь аймаг":   "Dundgovi",
    "Завхан аймаг":     "Zavkhan",
    "Орхон аймаг":      "Orkhon",
    "Сэлэнгэ аймаг":    "Selenge",
    "Сүхбаатар аймаг":  "Sukhbaatar",
    "Төв аймаг":        "Tuv",
    "Увс аймаг":        "uvs",
    "Ховд аймаг":       "Khovd",
    "Хэнтий аймаг":     "Khentii",
    "Хөвсгөл аймаг":    "Khuvsgul",
    "Өвөрхангай аймаг": "Uvurkhangai",
    "Өмнөговь аймаг":   "Umnugovi",
}
PASS_THRESHOLDS = {
    "Түүх":          {"scaled": 401, "raw": 23,  "max_raw": 89},
    "Физик":         {"scaled": 402, "raw": 19,  "max_raw": 97},
    "Хими":          {"scaled": 407, "raw": 18,  "max_raw": 89},
    "Газар зүй":     {"scaled": 407, "raw": 29,  "max_raw": 97},
    "Англи хэл":     {"scaled": 400, "raw": 19,  "max_raw": 98},
    "Биологи":       {"scaled": 401, "raw": 16,  "max_raw": 76},
    "Математик":     {"scaled": 411, "raw": 14,  "max_raw": 99},
    "Монгол хэл":    {"scaled": 410, "raw": 32,  "max_raw": 87},
    "Орос хэл":      {"scaled": 401, "raw": 43,  "max_raw": 100},
    "Нийгэм судлал": {"scaled": 404, "raw": 25,  "max_raw": 97},
}

df = pd.read_csv("2026_EEC_All_220_Datasets_Combined.csv", encoding="utf-8-sig")
df["state"] = df["state"].replace("Багануур дүүрэг", "Улаанбаатар")
df["subject_short"] = df["subject"].map(SUBJECT_LABELS)
df["scaled_score"] = pd.to_numeric(df["scaled_score"], errors="coerce")
df["raw_score"]    = pd.to_numeric(df["raw_score"],    errors="coerce")

subjects = list(SUBJECT_LABELS.values())
states   = sorted(df["state"].unique().tolist())

# ── Histograms (20 bins, 200-800, each 30pts wide) ────────────────────────────
histogram = {}
for long, short in SUBJECT_LABELS.items():
    s = df[df["subject"] == long]["scaled_score"].dropna()
    counts, edges = np.histogram(s, bins=20, range=(200, 800))
    histogram[short] = {
        "bins": [[round(float(edges[i]),1), round(float(edges[i+1]),1), int(counts[i])]
                 for i in range(len(counts))],
        "stats": {
            "min":    float(s.min()),
            "q1":     float(s.quantile(0.25)),
            "median": float(s.median()),
            "q3":     float(s.quantile(0.75)),
            "max":    float(s.max()),
            "mean":   float(s.mean()),
            "std":    float(s.std()),
            "n":      int(len(s)),
        }
    }

# ── Raw score histograms (20 bins, 0-100% of max_raw per subject) ─────────────
raw_histogram = {}
for long, short in SUBJECT_LABELS.items():
    max_raw = PASS_THRESHOLDS[short]["max_raw"]
    s = (df[df["subject"] == long]["raw_score"].dropna() / max_raw * 100)
    counts, edges = np.histogram(s, bins=20, range=(0, 100))
    raw_histogram[short] = {
        "bins": [[round(float(edges[i]),1), round(float(edges[i+1]),1), int(counts[i])]
                 for i in range(len(counts))],
        "stats": {
            "min":    float(s.min()),
            "q1":     float(s.quantile(0.25)),
            "median": float(s.median()),
            "q3":     float(s.quantile(0.75)),
            "max":    float(s.max()),
            "mean":   float(s.mean()),
            "std":    float(s.std()),
            "n":      int(len(s)),
        }
    }

# ── Heatmap: state × subject averages ────────────────────────────────────────
heatmap = []
for state in states:
    for long, short in SUBJECT_LABELS.items():
        s = df[(df["state"] == state) & (df["subject"] == long)]["scaled_score"].dropna()
        if len(s) > 0:
            heatmap.append({"state": state, "subject": short, "avg": round(float(s.mean()), 1), "n": int(len(s))})

# ── Grade × subject ───────────────────────────────────────────────────────────
grade_subject = []
for long, short in SUBJECT_LABELS.items():
    s = df[df["subject"] == long]
    total = len(s)
    for g in GRADE_ORDER:
        count = int((s["grade"] == g).sum())
        grade_subject.append({"subject": short, "grade": g, "count": count,
                               "pct": round(count / total * 100, 2) if total else 0})

# ── Grade × state ─────────────────────────────────────────────────────────────
grade_state = []
for state in states:
    s = df[df["state"] == state]
    total = len(s)
    for g in GRADE_ORDER:
        count = int((s["grade"] == g).sum())
        grade_state.append({"state": state, "grade": g, "count": count,
                             "pct": round(count / total * 100, 2) if total else 0})

# ── Map data ─────────────────────────────────────────────────────────────────
map_data = {}
for state in states:
    s = df[df["state"] == state]
    total_exams = len(s)
    map_data[state] = {
        "avg":          round(float(s["scaled_score"].mean()), 1),
        "pass_rate":    round(float((s["grade"] != "F").sum() / total_exams * 100), 1),
        "above640_pct": round(float((s["scaled_score"] >= 640).sum() / total_exams * 100), 1) if total_exams else 0,
        "count":        int(s["reg_number"].nunique()),
        "geo":          STATE_TO_GEO.get(state, ""),
    }

# ── Grade heatmap: state × subject grade rates ───────────────────────────────
grade_heatmap = []
for state in states:
    for long, short in SUBJECT_LABELS.items():
        s = df[(df["state"] == state) & (df["subject"] == long)]
        total = len(s)
        if total == 0:
            continue
        max_raw = PASS_THRESHOLDS[short]["max_raw"]
        raw_pct = s["raw_score"] / max_raw * 100
        grade_heatmap.append({
            "state":        state,
            "subject":      short,
            "n":            total,
            "pass_rate":    round(float((s["grade"] != "F").sum()) / total * 100, 1),
            "fail_rate":    round(float((s["grade"] == "F").sum()) / total * 100, 1),
            "a_rate":       round(float(((s["grade"] == "A") | (s["grade"] == "A-")).sum()) / total * 100, 1),
            "above50_rate": round(float((raw_pct >= 50).sum()) / total * 100, 1),
            "above70_rate": round(float((raw_pct >= 70).sum()) / total * 100, 1),
            "above90_rate": round(float((raw_pct >= 90).sum()) / total * 100, 1),
        })

# ── Raw score stats by subject ────────────────────────────────────────────────
raw_stats = {}
for long, short in SUBJECT_LABELS.items():
    s = df[df["subject"] == long]["raw_score"].dropna()
    if len(s) > 0:
        raw_stats[short] = {
            "mean":    round(float(s.mean()), 2),
            "median":  round(float(s.median()), 2),
            "max_raw": PASS_THRESHOLDS[short]["max_raw"],
        }

# ── Raw heatmap: state × subject avg/min/max raw score ───────────────────────
raw_heatmap = []
for state in states:
    for long, short in SUBJECT_LABELS.items():
        sub = df[(df["state"] == state) & (df["subject"] == long)]["raw_score"].dropna()
        if len(sub) > 0:
            mr = PASS_THRESHOLDS[short]["max_raw"]
            raw_heatmap.append({
                "state":   state,
                "subject": short,
                "avg_raw": round(float(sub.mean()), 2),
                "min_pct": round(float(sub.min() / mr * 100), 1),
                "max_pct": round(float(sub.max() / mr * 100), 1),
            })

# ── Grade boundaries: per subject × grade, scaled + raw min/max ───────────────
grade_boundaries = {}
for long, short in SUBJECT_LABELS.items():
    s = df[df["subject"] == long][["grade", "scaled_score", "raw_score"]].copy()
    s["scaled_score"] = pd.to_numeric(s["scaled_score"], errors="coerce")
    s["raw_score"]    = pd.to_numeric(s["raw_score"],    errors="coerce")
    s = s.dropna(subset=["scaled_score"])
    total   = len(s)
    max_raw = PASS_THRESHOLDS[short]["max_raw"]
    bounds  = {}
    for g in GRADE_ORDER:
        rows = s[s["grade"] == g]
        if len(rows):
            rr = rows["raw_score"].dropna()
            bounds[g] = {
                "min":     int(rows["scaled_score"].min()),
                "max":     int(rows["scaled_score"].max()),
                "raw_min": int(rr.min()) if len(rr) else None,
                "raw_max": int(rr.max()) if len(rr) else None,
                "max_raw": max_raw,
                "count":   int(len(rows)),
                "pct":     round(len(rows) / total * 100, 1),
            }
    grade_boundaries[short] = bounds

# ── Raw score band distributions (10-point bands, 0–100) ─────────────────────
# Normalize each student's raw_score by their subject's max_raw → 0–100 scale.
BAND_LABELS = ['0–10','10–20','20–30','30–40','40–50','50–60','60–70','70–80','80–90','90–100']

df["raw_pct_norm"] = np.nan
for long, short in SUBJECT_LABELS.items():
    mask = df["subject"] == long
    df.loc[mask, "raw_pct_norm"] = pd.to_numeric(df.loc[mask, "raw_score"], errors="coerce") / PASS_THRESHOLDS[short]["max_raw"] * 100

raw_band_subject = []
for long, short in SUBJECT_LABELS.items():
    subj_df = df[df["subject"] == long]
    total   = len(subj_df)
    pct     = subj_df["raw_pct_norm"]
    for i, label in enumerate(BAND_LABELS):
        lo, hi  = i * 10, (i + 1) * 10
        count   = int((pct >= lo).sum() if i == 9 else ((pct >= lo) & (pct < hi)).sum())
        raw_band_subject.append({"subject": short, "band": label, "count": count,
                                  "pct": round(count / total * 100, 2) if total else 0})

raw_band_state = []
for state in states:
    state_df = df[df["state"] == state]
    total    = len(state_df)
    pct      = state_df["raw_pct_norm"]
    for i, label in enumerate(BAND_LABELS):
        lo, hi  = i * 10, (i + 1) * 10
        count   = int((pct >= lo).sum() if i == 9 else ((pct >= lo) & (pct < hi)).sum())
        raw_band_state.append({"state": state, "band": label, "count": count,
                                "pct": round(count / total * 100, 2) if total else 0})

# ── University admission thresholds ──────────────────────────────────────────
UNIVERSITY_THRESHOLDS = {
    "Орон нутгийн ИС": 430,
    "МУБИС":           450,
    "ХААИС":           465,
    "АШУҮИС":          460,
    "МУИС":            490,
    "СЭЗИС":           510,
    "ШУТИС":           550,
}

s_all   = df["scaled_score"].dropna()
tot_all = len(s_all)
uni_national = {
    name: round(float((s_all >= thresh).sum()) / tot_all * 100, 1)
    for name, thresh in UNIVERSITY_THRESHOLDS.items()
}

uni_eligibility = []
for state in states:
    s = df[df["state"] == state]["scaled_score"].dropna()
    total = len(s)
    if total == 0:
        continue
    row = {"state": state}
    for name, thresh in UNIVERSITY_THRESHOLDS.items():
        row[name] = round(float((s >= thresh).sum()) / total * 100, 1)
    uni_eligibility.append(row)

# ── Thresholds ────────────────────────────────────────────────────────────────
thresholds = [
    {
        "subject":    s,
        "scaled":     t["scaled"],
        "scaled_pct": round(t["scaled"] / 800 * 100, 1),
        "raw":        t["raw"],
        "max_raw":    t["max_raw"],
        "raw_pct":    round(t["raw"] / t["max_raw"] * 100, 1),
    }
    for s, t in PASS_THRESHOLDS.items()
]

out = {
    "meta":          {"total": len(df), "subjects": subjects, "states": states, "grade_order": GRADE_ORDER},
    "histogram":     histogram,
    "raw_histogram": raw_histogram,
    "heatmap":       heatmap,
    "grade_subject":     grade_subject,
    "grade_state":       grade_state,
    "raw_band_subject":  raw_band_subject,
    "raw_band_state":    raw_band_state,
    "band_labels":       BAND_LABELS,
    "map_data":      map_data,
    "thresholds":    thresholds,
    "raw_stats":     raw_stats,
    "raw_heatmap":   raw_heatmap,
    "grade_heatmap":    grade_heatmap,
    "grade_boundaries": grade_boundaries,
    "uni_thresholds":   UNIVERSITY_THRESHOLDS,
    "uni_national":     uni_national,
    "uni_eligibility":  uni_eligibility,
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",",":"))

print("Done →", "data.json")
print("States:", len(states), "| Subjects:", len(subjects), "| Histogram bins: 20")
