import json
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="2026 ЭЕШ Dashboard",
    page_icon="📊",
    layout="wide",
)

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

GRADE_ORDER = ["A", "A-", "B", "B-", "C", "C-", "D", "D-", "F"]

# Mongolian state name → GeoJSON prefecture key
STATE_TO_GEO = {
    "Улаанбаатар":    "Ulaanbaatar",
    "Архангай аймаг": "Arkhangai",
    "Баян-Өлгий аймаг": "Bayan-Ulgii",
    "Баянхонгор аймаг": "Bayankhongor",
    "Булган аймаг":   "Bulgan",
    "Говь-Алтай аймаг": "GoviAltai",
    "Говьсүмбэр аймаг": "Govisumber",
    "Дархан-Уул аймаг": "Darkhan-Uul",
    "Дорноговь аймаг": "Dornogovi",
    "Дорнод аймаг":   "Dornod",
    "Дундговь аймаг": "Dundgovi",
    "Завхан аймаг":   "Zavkhan",
    "Орхон аймаг":    "Orkhon",
    "Сэлэнгэ аймаг":  "Selenge",
    "Сүхбаатар аймаг": "Sukhbaatar",
    "Төв аймаг":      "Tuv",
    "Увс аймаг":      "uvs",
    "Ховд аймаг":     "Khovd",
    "Хэнтий аймаг":   "Khentii",
    "Хөвсгөл аймаг":  "Khuvsgul",
    "Өвөрхангай аймаг": "Uvurkhangai",
    "Өмнөговь аймаг": "Umnugovi",
}

# Passing threshold (minimum D- scaled score) per subject, derived from data
PASS_THRESHOLDS = {
    "Түүх":           {"scaled": 401, "raw": 23, "max_raw": 89},
    "Физик":          {"scaled": 402, "raw": 19, "max_raw": 97},
    "Хими":           {"scaled": 407, "raw": 18, "max_raw": 89},
    "Газар зүй":      {"scaled": 407, "raw": 29, "max_raw": 97},
    "Англи хэл":      {"scaled": 400, "raw": 19, "max_raw": 98},
    "Биологи":        {"scaled": 401, "raw": 16, "max_raw": 76},
    "Математик":      {"scaled": 411, "raw": 14, "max_raw": 99},
    "Монгол хэл":     {"scaled": 410, "raw": 32, "max_raw": 87},
    "Орос хэл":       {"scaled": 401, "raw": 43, "max_raw": 100},
    "Нийгэм судлал":  {"scaled": 404, "raw": 25, "max_raw": 97},
}


@st.cache_data
def load_data():
    df = pd.read_csv(
        "2026_EEC_All_220_Datasets_Combined.csv", encoding="utf-8-sig"
    )
    # Combine Баганур дүүрэг into Улаанбаатар
    df["state"] = df["state"].replace("Багануур дүүрэг", "Улаанбаатар")
    df["subject_short"] = df["subject"].map(SUBJECT_LABELS)
    df["scaled_score"] = pd.to_numeric(df["scaled_score"], errors="coerce")
    df["raw_score"] = pd.to_numeric(df["raw_score"], errors="coerce")
    df["percentile"] = pd.to_numeric(df["percentile"], errors="coerce")
    df["grade"] = pd.Categorical(df["grade"], categories=GRADE_ORDER, ordered=True)
    df["geo_key"] = df["state"].map(STATE_TO_GEO)
    return df


@st.cache_data
def load_geojson():
    with open("mongolia.geojson", encoding="utf-8-sig") as f:
        return json.load(f)


df = load_data()
geojson = load_geojson()
all_states = sorted(df["state"].unique())
all_subjects = list(SUBJECT_LABELS.keys())

# ── Sidebar filters ──────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 2026 ЭЕШ")
    st.caption("Элсэлтийн Ерөнхий Шалгалт")
    st.divider()

    selected_states = st.multiselect(
        "Аймаг / Дүүрэг",
        options=all_states,
        default=all_states,
        placeholder="Бүгдийг сонгох",
    )
    selected_subjects = st.multiselect(
        "Хичээл",
        options=all_subjects,
        format_func=lambda x: SUBJECT_LABELS[x],
        default=all_subjects,
        placeholder="Бүгдийг сонгох",
    )

    st.divider()
    st.caption(f"Нийт: {len(df):,} бичлэг")

# ── Filter ───────────────────────────────────────────────────────────────────
filtered = df[
    df["state"].isin(selected_states if selected_states else all_states)
    & df["subject"].isin(selected_subjects if selected_subjects else all_subjects)
]

# ── KPI row ──────────────────────────────────────────────────────────────────
st.title("2026 ЭЕШ — Үр дүнгийн Dashboard")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Нийт шалгуулагч", f"{filtered['reg_number'].nunique():,}")
k2.metric("Дундаж оноо", f"{filtered['scaled_score'].mean():.1f}")
k3.metric("Хамгийн өндөр оноо", f"{filtered['scaled_score'].max():.0f}")
k4.metric(
    "Тэнцсэн хувь (D- дээш)",
    f"{(filtered['grade'] != 'F').sum() / len(filtered) * 100:.1f}%",
)

st.divider()

# ── Tab layout ───────────────────────────────────────────────────────────────
tab1, tab_map, tab2, tab3, tab4 = st.tabs(
    ["📦 Оноо хуваарилалт", "🗺️ Газрын зураг", "📊 Аймаг харьцуулалт", "🏅 Дүн", "📋 Дэлгэрэнгүй"]
)

# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — Score distribution per subject
# ════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("Хичээл тус бүрийн оноо тархалт")

    chart_type = st.radio(
        "Графикийн төрөл",
        ["Box plot", "Violin", "Histogram"],
        horizontal=True,
    )

    subject_order = (
        filtered.groupby("subject_short")["scaled_score"]
        .median()
        .sort_values(ascending=False)
        .index.tolist()
    )

    if chart_type == "Box plot":
        fig = px.box(
            filtered,
            x="subject_short",
            y="scaled_score",
            category_orders={"subject_short": subject_order},
            color="subject_short",
            points=False,
            labels={"subject_short": "Хичээл", "scaled_score": "Хэмжээст оноо"},
            height=500,
        )
        fig.update_layout(showlegend=False, xaxis_title=None)

    elif chart_type == "Violin":
        fig = px.violin(
            filtered,
            x="subject_short",
            y="scaled_score",
            category_orders={"subject_short": subject_order},
            color="subject_short",
            box=True,
            labels={"subject_short": "Хичээл", "scaled_score": "Хэмжээст оноо"},
            height=500,
        )
        fig.update_layout(showlegend=False, xaxis_title=None)

    else:  # Histogram
        fig = px.histogram(
            filtered,
            x="scaled_score",
            facet_col="subject_short",
            facet_col_wrap=5,
            color="subject_short",
            nbins=30,
            labels={"scaled_score": "Хэмжээст оноо", "subject_short": "Хичээл"},
            height=600,
        )
        fig.update_layout(showlegend=False)
        fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))

    st.plotly_chart(fig, use_container_width=True)

    # ── Passing threshold section ─────────────────────────────────────────
    st.divider()
    st.subheader("🎓 Тэнцэх босго оноо (их сургуульд элсэх)")

    st.info(
        "**D-** нь хамгийн доод тэнцэх дүн юм. "
        "Хэмжээст оноогоор **≈400 / 800** буюу **50%** тэнцэх босго болно. "
        "Хичээл бүрийн цэвэр асуулт тоо өөр тул хамгийн бага зөв хариулт тоо ялгаатай."
    )

    thresh_rows = []
    for subj_short, t in PASS_THRESHOLDS.items():
        raw_pct = t["raw"] / t["max_raw"] * 100
        scaled_pct = t["scaled"] / 800 * 100
        thresh_rows.append({
            "Хичээл": subj_short,
            "Хамгийн бага хэмжээст оноо": t["scaled"],
            "800-аас хувь (%)": f"{scaled_pct:.1f}%",
            "Хамгийн бага цэвэр оноо": t["raw"],
            "Нийт асуулт": t["max_raw"],
            "Цэвэр онооны хувь (%)": f"{raw_pct:.1f}%",
            "Дүн": "D-",
        })
    thresh_df = pd.DataFrame(thresh_rows)
    st.dataframe(thresh_df, use_container_width=True, hide_index=True)

    # Bar chart: passing raw score % per subject
    thresh_chart = thresh_df.copy()
    thresh_chart["raw_pct"] = [
        t["raw"] / t["max_raw"] * 100 for t in PASS_THRESHOLDS.values()
    ]
    fig_thresh = px.bar(
        thresh_chart.sort_values("raw_pct"),
        x="Хичээл",
        y="raw_pct",
        color="raw_pct",
        color_continuous_scale="RdYlGn",
        text=thresh_chart.sort_values("raw_pct")["Цэвэр онооны хувь (%)"],
        labels={"raw_pct": "Тэнцэх цэвэр онооны хувь (%)"},
        title="Хичээл тус бүрийн тэнцэх хамгийн бага цэвэр оноо (%)",
        height=380,
    )
    fig_thresh.update_layout(coloraxis_showscale=False, xaxis_title=None)
    fig_thresh.update_traces(textposition="outside")
    st.plotly_chart(fig_thresh, use_container_width=True)

    # Summary stats table
    st.divider()
    st.subheader("Хичээл тус бүрийн статистик")
    stats = (
        filtered.groupby("subject_short")["scaled_score"]
        .agg(["count", "mean", "median", "std", "min", "max"])
        .rename(
            columns={
                "count": "Тоо",
                "mean": "Дундаж",
                "median": "Медиан",
                "std": "Std",
                "min": "Min",
                "max": "Max",
            }
        )
        .sort_values("Дундаж", ascending=False)
        .round(1)
    )
    st.dataframe(stats, use_container_width=True)

# ════════════════════════════════════════════════════════════════════════════
# TAB MAP — Province choropleth map
# ════════════════════════════════════════════════════════════════════════════
with tab_map:
    st.subheader("Аймаг / Дүүргийн газрын зураг")

    map_metric = st.radio(
        "Харуулах үзүүлэлт",
        ["Дундаж хэмжээст оноо", "Тэнцсэн хувь (%)", "Нийт шалгуулагч"],
        horizontal=True,
    )

    map_subject = st.selectbox(
        "Хичээл (зураг)",
        ["Бүгд хичээл"] + all_subjects,
        format_func=lambda x: SUBJECT_LABELS.get(x, x),
        key="map_subj",
    )

    map_df = filtered.copy()
    if map_subject != "Бүгд хичээл":
        map_df = map_df[map_df["subject"] == map_subject]

    if map_metric == "Дундаж хэмжээст оноо":
        state_vals = map_df.groupby("state")["scaled_score"].mean().reset_index()
        state_vals.columns = ["state", "value"]
        color_label = "Дундаж оноо"
        color_scale = "RdYlGn"
    elif map_metric == "Тэнцсэн хувь (%)":
        pass_rate = map_df.groupby("state").apply(
            lambda x: (x["grade"] != "F").sum() / len(x) * 100, include_groups=False
        ).reset_index()
        pass_rate.columns = ["state", "value"]
        state_vals = pass_rate
        color_label = "Тэнцсэн хувь (%)"
        color_scale = "RdYlGn"
    else:
        state_vals = map_df.groupby("state")["reg_number"].nunique().reset_index()
        state_vals.columns = ["state", "value"]
        color_label = "Шалгуулагчийн тоо"
        color_scale = "Blues"

    state_vals["geo_key"] = state_vals["state"].map(STATE_TO_GEO)
    state_vals["value"] = state_vals["value"].round(1)

    fig_map = px.choropleth(
        state_vals,
        geojson=geojson,
        locations="geo_key",
        featureidkey="properties.prefecture",
        color="value",
        color_continuous_scale=color_scale,
        hover_name="state",
        hover_data={"value": True, "geo_key": False},
        labels={"value": color_label},
        height=600,
    )
    fig_map.update_geos(
        fitbounds="locations",
        visible=False,
    )
    fig_map.update_layout(
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        coloraxis_colorbar=dict(title=color_label),
    )
    st.plotly_chart(fig_map, use_container_width=True)

    # Table below map
    st.subheader("Аймгийн үзүүлэлт")
    display_vals = state_vals[["state", "value"]].rename(
        columns={"state": "Аймаг / Дүүрэг", "value": color_label}
    ).sort_values(color_label, ascending=False).reset_index(drop=True)
    st.dataframe(display_vals, use_container_width=True, hide_index=True)

# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — State comparison heatmap
# ════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("Аймаг × Хичээл — Дундаж оноо (Heatmap)")

    pivot = (
        filtered.groupby(["state", "subject_short"])["scaled_score"]
        .mean()
        .unstack("subject_short")
        .round(1)
    )

    fig2 = px.imshow(
        pivot,
        text_auto=True,
        color_continuous_scale="RdYlGn",
        aspect="auto",
        labels={"color": "Дундаж оноо"},
        height=700,
    )
    fig2.update_layout(xaxis_title="Хичээл", yaxis_title="Аймаг / Дүүрэг")
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Аймаг тус бүрийн нийт дундаж оноо")
    state_avg = (
        filtered.groupby("state")["scaled_score"]
        .mean()
        .sort_values(ascending=True)
        .reset_index()
    )
    fig3 = px.bar(
        state_avg,
        x="scaled_score",
        y="state",
        orientation="h",
        color="scaled_score",
        color_continuous_scale="RdYlGn",
        labels={"scaled_score": "Дундаж оноо", "state": ""},
        height=600,
    )
    fig3.update_layout(coloraxis_showscale=False)
    st.plotly_chart(fig3, use_container_width=True)

# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — Grade distribution
# ════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("Дүнгийн хуваарилалт")

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("**Нийт дүнгийн хуваарилалт**")
        grade_counts = (
            filtered["grade"]
            .value_counts()
            .reindex(GRADE_ORDER)
            .dropna()
            .reset_index()
        )
        grade_counts.columns = ["grade", "count"]
        fig4 = px.bar(
            grade_counts,
            x="grade",
            y="count",
            color="grade",
            labels={"grade": "Дүн", "count": "Тоо"},
            height=400,
        )
        fig4.update_layout(showlegend=False)
        st.plotly_chart(fig4, use_container_width=True)

    with col_b:
        st.markdown("**Хичээл тус бүрийн дүн (stacked %)**")
        grade_subj = (
            filtered.groupby(["subject_short", "grade"], observed=True)
            .size()
            .reset_index(name="count")
        )
        total_per_subj = grade_subj.groupby("subject_short")["count"].transform("sum")
        grade_subj["pct"] = grade_subj["count"] / total_per_subj * 100

        fig5 = px.bar(
            grade_subj,
            x="subject_short",
            y="pct",
            color="grade",
            category_orders={"grade": GRADE_ORDER},
            labels={"subject_short": "Хичээл", "pct": "%", "grade": "Дүн"},
            height=400,
        )
        fig5.update_layout(xaxis_title=None, yaxis_title="Хувь (%)")
        st.plotly_chart(fig5, use_container_width=True)

    st.subheader("Дүнгийн хуваарилалт аймгаар")
    grade_state = (
        filtered.groupby(["state", "grade"], observed=True)
        .size()
        .reset_index(name="count")
    )
    total_per_state = grade_state.groupby("state")["count"].transform("sum")
    grade_state["pct"] = grade_state["count"] / total_per_state * 100

    fig6 = px.bar(
        grade_state,
        x="state",
        y="pct",
        color="grade",
        category_orders={"grade": GRADE_ORDER},
        labels={"state": "Аймаг / Дүүрэг", "pct": "%", "grade": "Дүн"},
        height=450,
    )
    fig6.update_layout(xaxis_tickangle=-45, yaxis_title="Хувь (%)", xaxis_title=None)
    st.plotly_chart(fig6, use_container_width=True)

# ════════════════════════════════════════════════════════════════════════════
# TAB 4 — Raw data table
# ════════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("Дэлгэрэнгүй мэдээлэл")

    col1, col2 = st.columns(2)
    with col1:
        search_state = st.selectbox("Аймаг / Дүүрэг", ["Бүгд"] + all_states)
    with col2:
        search_subject = st.selectbox(
            "Хичээл",
            ["Бүгд"] + all_subjects,
            format_func=lambda x: SUBJECT_LABELS.get(x, x),
        )

    table_df = filtered.copy()
    if search_state != "Бүгд":
        table_df = table_df[table_df["state"] == search_state]
    if search_subject != "Бүгд":
        table_df = table_df[table_df["subject"] == search_subject]

    st.caption(f"{len(table_df):,} бичлэг харагдаж байна")
    st.dataframe(
        table_df[["state", "subject_short", "rank", "reg_number", "raw_score", "scaled_score", "percentile", "grade"]]
        .rename(columns={
            "state": "Аймаг",
            "subject_short": "Хичээл",
            "rank": "Эрэмбэ",
            "reg_number": "Бүртгэлийн дугаар",
            "raw_score": "Цэвэр оноо",
            "scaled_score": "Хэмжээст оноо",
            "percentile": "Хувь тооцоо",
            "grade": "Дүн",
        })
        .reset_index(drop=True),
        use_container_width=True,
        height=500,
    )
