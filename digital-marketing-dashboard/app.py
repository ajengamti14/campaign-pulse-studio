from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Campaign Pulse Studio",
    page_icon="✨",
    layout="wide",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 3rem;
        }
        .hero-banner {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #0284c7 100%);
            color: #ffffff;
            padding: 26px 30px;
            border-radius: 20px;
            margin-bottom: 20px;
            box-shadow: 0 12px 30px rgba(15, 23, 42, 0.14);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.25);
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            margin-bottom: 10px;
        }
        .hero-title {
            font-size: 2.1rem;
            font-weight: 800;
            margin: 0 0 6px 0;
            letter-spacing: -0.02em;
        }
        .hero-sub {
            font-size: 0.98rem;
            color: rgba(255, 255, 255, 0.88);
            margin: 0;
        }
        .metric-box {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-top: 4px solid #2563eb;
            border-radius: 16px;
            padding: 18px 20px;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
            transition: transform 0.18s ease, box-shadow 0.18s ease;
        }
        .metric-box:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 22px rgba(15, 23, 42, 0.08);
        }
        .metric-name {
            font-size: 0.82rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748b;
            margin-bottom: 6px;
        }
        .metric-big {
            font-size: 1.75rem;
            font-weight: 800;
            color: #0f172a;
            line-height: 1.15;
            margin-bottom: 8px;
        }
        .metric-pill-pos {
            display: inline-block;
            background: #dcfce7;
            color: #166534;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 999px;
            margin-right: 6px;
        }
        .metric-pill-neg {
            display: inline-block;
            background: #fee2e2;
            color: #991b1b;
            font-size: 0.76rem;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 999px;
            margin-right: 6px;
        }
        .metric-sub {
            font-size: 0.78rem;
            color: #475569;
            margin-top: 8px;
        }
        .spot-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 14px 16px;
        }
        .spot-label {
            font-size: 0.75rem;
            font-weight: 700;
            color: #0284c7;
            text-transform: uppercase;
            margin-bottom: 4px;
        }
        .spot-val {
            font-size: 1.05rem;
            font-weight: 700;
            color: #0f172a;
        }
        .insight-pill {
            background: linear-gradient(90deg, #eff6ff 0%, #f8fafc 100%);
            border-left: 4px solid #2563eb;
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 10px;
            color: #1e293b;
            font-size: 0.92rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def fmt_smart(val: float) -> str:
    if pd.isna(val):
        return "n/a"
    av = abs(val)
    if av >= 1_000_000_000:
        return f"{val / 1_000_000_000:,.2f} M"
    if av >= 1_000_000:
        return f"{val / 1_000_000:,.2f} jt"
    if av >= 10_000:
        return f"{val / 1_000:,.1f} rb"
    if float(val).is_integer():
        return f"{int(val):,}"
    return f"{val:,.2f}"


candidate_dirs = [
    Path(__file__).resolve().parent / "data",
    Path("data"),
    Path("digital-marketing-dashboard/data"),
]

csv_files = []
for d in candidate_dirs:
  if d.exists():
    found = sorted(d.glob("*.csv"))
    if found:
      csv_files = found
      break

if not csv_files:
  st.error(
      "File `.csv` belum ditemukan di folder `data/`. Pastikan"
      " `digital_marketing_dataset_30k.csv` sudah terunggah ke folder `data/`"
      " di repository GitHub."
  )
  st.stop()

raw_df = pd.read_csv(csv_files[0])
raw_df.columns = [c.strip() for c in raw_df.columns]

# Deteksi tanggal
date_col = None
for c in raw_df.columns:
    if any(k in c.lower() for k in ["date", "tanggal", "time", "timestamp"]):
        conv = pd.to_datetime(raw_df[c], errors="coerce")
        if conv.notna().sum() > len(raw_df) * 0.3:
            raw_df[c] = conv
            date_col = c
            break

time_like = ["year", "month", "week", "day", "hour", "id"]
num_cols = raw_df.select_dtypes(include="number").columns.tolist()
preferred_order = ["spend", "impressions", "reach", "frequency", "clicks", "conversions", "revenue"]
non_time_nums = [c for c in num_cols if not any(k in c.lower() for k in time_like)]
ordered_nums = (
    [c for c in preferred_order if c in non_time_nums]
    + [c for c in non_time_nums if c not in preferred_order]
    + [c for c in num_cols if c not in non_time_nums]
)

cat_cols = [
    c for c in raw_df.select_dtypes(include=["object", "string", "category"]).columns
    if c != date_col and 1 < raw_df[c].nunique(dropna=True) <= 60
]

# Sidebar Filter
with st.sidebar:
    st.markdown("### 🎛️ Kontrol & Filter")
    st.caption(f"Dataset aktif: `{csv_files[0].name}`")

    if st.button("🔄 Reset Semua Filter", use_container_width=True):
        st.rerun()

    df = raw_df.copy()

    if date_col:
        valid_d = df[date_col].dropna()
        if not valid_d.empty:
            d_min, d_max = valid_d.min().date(), valid_d.max().date()
            d_sel = st.date_input(
                f"Rentang ({date_col})",
                value=(d_min, d_max),
                min_value=d_min,
                max_value=d_max,
            )
            if isinstance(d_sel, tuple) and len(d_sel) == 2:
                df = df[df[date_col].dt.date.between(d_sel[0], d_sel[1])]

    for col in cat_cols[:3]:
        opts = sorted(df[col].dropna().unique().tolist())
        picked = st.multiselect(f"Filter {col}", options=opts, default=opts)
        if picked:
            df = df[df[col].isin(picked)]

    st.divider()
    st.download_button(
        "⬇️ Unduh CSV Terfilter",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="campaign_pulse_filtered.csv",
        mime="text/csv",
        use_container_width=True,
    )

# Hero Banner
st.markdown(
    f"""
    <div class="hero-banner">
        <div class="hero-badge">DIGITAL MARKETING VISUAL STUDIO · {len(df):,} / {len(raw_df):,} BARIS</div>
        <h1 class="hero-title">Campaign Pulse Studio</h1>
        <p class="hero-sub">Eksplorasi visual kampanye, pola waktu posting, hubungan antarvariabel, dan simulasi anggaran secara interaktif.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if len(df) == 0:
    st.warning("Data kosong untuk kombinasi filter ini. Klik **Reset Semua Filter** di panel kiri.")
    st.stop()

# Kartu Metrik Utama
if ordered_nums:
    chosen_cards = st.multiselect(
        "Pilih metrik utama di baris atas (maksimal 4)",
        options=ordered_nums,
        default=ordered_nums[:4],
    )
    cards = chosen_cards[:4] if chosen_cards else ordered_nums[:4]
    m_cols = st.columns(len(cards))

    mid_idx = max(len(df) // 2, 1)
    first_half = df.iloc[:mid_idx]
    second_half = df.iloc[mid_idx:]

    for idx, col in enumerate(cards):
        tot = df[col].sum()
        avg = df[col].mean()
        med = df[col].median()

        v1 = first_half[col].sum()
        v2 = second_half[col].sum()
        if v1 != 0 and len(second_half) > 0:
            pct = ((v2 - v1) / abs(v1)) * 100
            sign = "+" if pct >= 0 else ""
            pill_cls = "metric-pill-pos" if pct >= 0 else "metric-pill-neg"
            pill_html = f'<span class="{pill_cls}">{sign}{pct:.1f}% vs paruh awal</span>'
        else:
            pill_html = '<span class="metric-pill-pos">Stabil</span>'

        with m_cols[idx]:
            st.markdown(
                f"""
                <div class="metric-box">
                    <div class="metric-name">{col}</div>
                    <div class="metric-big">{fmt_smart(tot)}</div>
                    <div>{pill_html}</div>
                    <div class="metric-sub">Rata-rata: <b>{fmt_smart(avg)}</b> · Median: {fmt_smart(med)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

# Papan Sorotan Utama
st.markdown(" ")
s1, s2, s3 = st.columns(3)
with s1:
    if cat_cols and ordered_nums:
        top_cat_s = df.groupby(cat_cols[0], dropna=False)[ordered_nums[0]].sum().sort_values(ascending=False)
        top_name = top_cat_s.index[0] if not top_cat_s.empty else "-"
        top_val = top_cat_s.iloc[0] if not top_cat_s.empty else 0
        st.markdown(
            f"""
            <div class="spot-card">
                <div class="spot-label">🏆 Tertinggi pada {cat_cols[0]}</div>
                <div class="spot-val">{top_name} ({fmt_smart(top_val)} {ordered_nums[0]})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
with s2:
    hour_cols = [c for c in df.columns if "hour" in c.lower()]
    if hour_cols and ordered_nums:
        h_series = df.groupby(hour_cols[0], dropna=False)[ordered_nums[0]].mean().sort_values(ascending=False)
        best_h = h_series.index[0] if not h_series.empty else "-"
        st.markdown(
            f"""
            <div class="spot-card">
                <div class="spot-label">⏰ Jam Rata-Rata Tertinggi ({ordered_nums[0]})</div>
                <div class="spot-val">Jam {best_h}:00 ({fmt_smart(h_series.iloc[0])})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
with s3:
    if len(ordered_nums) >= 2:
        c_val = df[ordered_nums[0]].corr(df[ordered_nums[1]])
        st.markdown(
            f"""
            <div class="spot-card">
                <div class="spot-label">🔗 Kekuatan Hubungan Utama</div>
                <div class="spot-val">{ordered_nums[0]} × {ordered_nums[1]} (r = {c_val:.2f})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.divider()

# Tab Visualisasi Utama
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "✨ Perbandingan, Komposisi & Tren",
        "🔥 Pola Waktu & Hubungan Variabel",
        "🧪 Simulator Anggaran & Insight",
        "📄 Tabel Data",
    ]
)

with tab1:
    left_g, right_g = st.columns(2)

    with left_g:
        if cat_cols and ordered_nums:
            g_cat = st.selectbox("Kelompokkan kategori", cat_cols, key="v1_cat")
            g_num = st.selectbox("Metrik angka", ordered_nums, key="v1_num")
            g_agg = st.radio("Agregasi", ["Total", "Rata-rata"], horizontal=True, key="v1_agg")

            gdf = (
                df.groupby(g_cat, dropna=False)[g_num].sum().reset_index()
                if g_agg == "Total"
                else df.groupby(g_cat, dropna=False)[g_num].mean().reset_index()
            )
            gdf = gdf.sort_values(g_num, ascending=False).head(12)

            fig_b = px.bar(
                gdf,
                x=g_num,
                y=g_cat,
                orientation="h",
                color=g_num,
                color_continuous_scale="Tealgrn",
                title=f"Peringkat {g_agg} {g_num} per {g_cat}",
            )
            fig_b.update_layout(
                yaxis={"categoryorder": "total ascending"},
                coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_b, use_container_width=True)

    with right_g:
        if date_col and ordered_nums:
            tr_num = st.selectbox("Metrik tren waktu", ordered_nums, key="v1_tr_num")
            tr_freq = st.selectbox("Interval waktu", ["Harian (D)", "Mingguan (W)", "Bulanan (ME)"], key="v1_tr_freq")
            sub_t = df.dropna(subset=[date_col]).copy()
            if not sub_t.empty:
                ts = sub_t.set_index(date_col)[tr_num].resample(tr_freq.split("(")[1][:-1]).sum().reset_index()
                ts["MA"] = ts[tr_num].rolling(window=min(7, len(ts)), min_periods=1).mean()

                fig_t = go.Figure()
                fig_t.add_trace(
                    go.Scatter(
                        x=ts[date_col],
                        y=ts[tr_num],
                        mode="lines+markers",
                        name=tr_num,
                        fill="tozeroy",
                        line={"color": "#2563eb", "width": 2.5},
                        fillcolor="rgba(37, 99, 235, 0.12)",
                    )
                )
                fig_t.add_trace(
                    go.Scatter(
                        x=ts[date_col],
                        y=ts["MA"],
                        mode="lines",
                        name="Tren Moving Avg",
                        line={"color": "#f59e0b", "width": 2.5, "dash": "dash"},
                    )
                )
                fig_t.update_layout(
                    title=f"Alur Waktu {tr_num} ({tr_freq.split(' ')[0]})",
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                )
                st.plotly_chart(fig_t, use_container_width=True)
        elif cat_cols and ordered_nums:
            tm_df = df.groupby(cat_cols[0], dropna=False)[ordered_nums[0]].sum().reset_index()
            fig_tm = px.treemap(
                tm_df,
                path=[cat_cols[0]],
                values=ordered_nums[0],
                color=ordered_nums[0],
                color_continuous_scale="Blues",
                title=f"Komposisi Proporsi {ordered_nums[0]} per {cat_cols[0]}",
            )
            st.plotly_chart(fig_tm, use_container_width=True)

with tab2:
    day_cols = [c for c in df.columns if "day" in c.lower() and c != date_col]
    hour_cols = [c for c in df.columns if "hour" in c.lower()]

    if day_cols and hour_cols and ordered_nums:
        hm_col = st.selectbox("Metrik pada Heatmap Hari × Jam", ordered_nums, key="hm_sel")
        piv = df.pivot_table(index=day_cols[0], columns=hour_cols[0], values=hm_col, aggfunc="mean")
        fig_h = px.imshow(
            piv,
            aspect="auto",
            color_continuous_scale="Turbo",
            title=f"Peta Intensitas {hm_col} ({day_cols[0]} vs {hour_cols[0]})",
        )
        st.plotly_chart(fig_h, use_container_width=True)

    sc_left, sc_right = st.columns(2)
    with sc_left:
        if len(ordered_nums) >= 2:
            x_v = st.selectbox("Variabel X", ordered_nums, index=0, key="sc_x_v")
            y_v = st.selectbox("Variabel Y", ordered_nums, index=min(1, len(ordered_nums) - 1), key="sc_y_v")
            clr_v = st.selectbox("Kelompok warna", ["(Tidak ada)"] + cat_cols, key="sc_clr_v")

            sample_s = df.sample(min(len(df), 2500), random_state=42)
            fig_sc = px.scatter(
                sample_s,
                x=x_v,
                y=y_v,
                color=None if clr_v == "(Tidak ada)" else clr_v,
                opacity=0.65,
                title=f"Hubungan {x_v} dan {y_v}",
            )
            if len(sample_s) >= 2 and sample_s[x_v].nunique() > 1:
                m_slope, b_int = np.polyfit(sample_s[x_v].fillna(0), sample_s[y_v].fillna(0), 1)
                x_line = np.linspace(sample_s[x_v].min(), sample_s[x_v].max(), 100)
                fig_sc.add_trace(
                    go.Scatter(
                        x=x_line,
                        y=m_slope * x_line + b_int,
                        mode="lines",
                        name="Garis Tren Linear",
                        line={"color": "#ef4444", "width": 2.5},
                    )
                )
            st.plotly_chart(fig_sc, use_container_width=True)

    with sc_right:
        if ordered_nums:
            dst_v = st.selectbox("Variabel sebaran", ordered_nums, key="dst_v")
            fig_d = px.histogram(
                df,
                x=dst_v,
                nbins=32,
                marginal="violin",
                color_discrete_sequence=["#0ea5e9"],
                title=f"Distribusi & Kepadatan {dst_v}",
            )
            st.plotly_chart(fig_d, use_container_width=True)

with tab3:
    st.markdown("### 🎛️ Simulator Perubahan Anggaran / Input")
    if len(ordered_nums) >= 2:
        base_col = st.selectbox("Variabel yang diubah (mis. spend)", ordered_nums, index=0, key="sim_base")
        target_col = st.selectbox("Variabel dampak yang diperkirakan (mis. impressions / reach)", ordered_nums, index=min(1, len(ordered_nums) - 1), key="sim_target")
        pct_change = st.slider("Simulasi perubahan variabel input (%)", min_value=-50, max_value=100, value=20, step=5)

        cur_base = df[base_col].sum()
        cur_target = df[target_col].sum()
        ratio_per_unit = (cur_target / cur_base) if cur_base != 0 else 0.0

        new_base = cur_base * (1 + pct_change / 100.0)
        est_target = new_base * ratio_per_unit
        delta_target = est_target - cur_target

        sim_c1, sim_c2, sim_c3 = st.columns(3)
        sim_c1.metric(f"{base_col} Simulasi", fmt_smart(new_base), f"{pct_change:+d}%")
        sim_c2.metric(f"Estimasi {target_col}", fmt_smart(est_target), f"{delta_target:+,.0f}")
        sim_c3.metric("Rasio Proporsional Saat Ini", f"{ratio_per_unit:,.2f}×")

    st.markdown("### 💡 Catatan Otomatis dari Data")
    auto_notes = []
    if cat_cols and ordered_nums:
        top_series = df.groupby(cat_cols[0], dropna=False)[ordered_nums[0]].sum().sort_values(ascending=False)
        if not top_series.empty:
            pct_share = (top_series.iloc[0] / max(top_series.sum(), 1)) * 100
            auto_notes.append(
                f"<b>{top_series.index[0]}</b> menyumbang <b>{pct_share:.1f}%</b> dari total <b>{ordered_nums[0]}</b> pada dimensi <b>{cat_cols[0]}</b>."
            )
    if len(ordered_nums) >= 2:
        corr_v = df[ordered_nums[0]].corr(df[ordered_nums[1]])
        if pd.notna(corr_v):
            auto_notes.append(
                f"Terdapat hubungan dengan koefisien korelasi <b>{corr_v:.2f}</b> antara <b>{ordered_nums[0]}</b> dan <b>{ordered_nums[1]}</b>."
            )
    auto_notes.append(
        "Catatan presentasi: simulasi anggaran memakai asumsi rasio linear proporsional dari data terpilih (belum memperhitungkan *diminishing returns* atau faktor eksternal)."
    )
    for note in auto_notes:
        st.markdown(f'<div class="insight-pill">{note}</div>', unsafe_allow_html=True)

with tab4:
    st.dataframe(df.head(200), use_container_width=True)