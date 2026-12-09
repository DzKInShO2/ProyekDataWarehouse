import os
import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="XianxiaUniverse — BI Dashboard",
    layout="wide",
)

CUSTOM_CSS = """
<style>
    .stApp {
        background-color: #F8FAFC;
        color: #0F172A;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    h1, h2, h3, h4 {
        color: #0F172A !important;
        font-weight: 700 !important;
    }
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 14px 16px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }
    div[data-testid="stMetricLabel"] {
        color: #475569 !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
    }
    div[data-testid="stMetricValue"] {
        color: #0F172A !important;
        font-size: 1.5rem !important;
        font-weight: 700 !important;
    }
    .hero {
        background: linear-gradient(135deg, #FFFFFF, #EFF6FF);
        border: 1px solid #DBEAFE;
        border-left: 5px solid #2563EB;
        border-radius: 12px;
        padding: 16px 22px;
        margin-bottom: 16px;
    }
    .hero h2 {
        margin: 0 0 4px 0;
        font-size: 1.6rem;
    }
    .hero p {
        margin: 0;
        color: #475569;
        font-size: 0.93rem;
    }
    .insight {
        background: #ECFDF5;
        border: 1px solid #A7F3D0;
        border-left: 5px solid #059669;
        color: #064E3B;
        padding: 14px 16px;
        border-radius: 10px;
        margin: 8px 0 14px;
        font-size: 0.93rem;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

DB_PATH = "xianxia_dwh.db"
RANK_ORDER = [
    "Mortal",
    "Qi Condensation",
    "Void Master",
    "True Monarch",
    "Immortal Emperor",
]
RANK_COLORS = {
    "Mortal": "#94A3B8",
    "Qi Condensation": "#60A5FA",
    "Void Master": "#2563EB",
    "True Monarch": "#4F46E5",
    "Immortal Emperor": "#B45309",
}
TX_COLORS = {
    "Rank Subscription": "#2563EB",
    "Spirit Stone Pack": "#0D9488",
    "Chapter Unlock": "#6366F1",
    "Author Tip": "#D97706",
}


def style_fig(fig, height: int = 390):
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Segoe UI, sans-serif", color="#1E293B", size=12),
        title_font=dict(size=15, color="#0F172A"),
        margin=dict(l=20, r=20, t=50, b=30),
        xaxis=dict(gridcolor="#F1F5F9", linecolor="#CBD5E1"),
        yaxis=dict(gridcolor="#F1F5F9", linecolor="#CBD5E1"),
    )
    return fig


def ordered_rank(df: pd.DataFrame, col: str = "reader_rank") -> pd.DataFrame:
    df[col] = pd.Categorical(df[col], categories=RANK_ORDER, ordered=True)
    return df


@st.cache_data(show_spinner=False)
def load_dwh_data(db_path: str) -> dict[str, pd.DataFrame]:
    """Membaca tabel bersih dan Data Mart dari Data Warehouse untuk visualisasi BI."""
    with sqlite3.connect(db_path) as conn:
        return {
            "dim_readers": pd.read_sql_query("SELECT * FROM dim_readers", conn),
            "dim_rank_benefits": pd.read_sql_query(
                "SELECT * FROM dim_rank_benefits ORDER BY rank_order", conn
            ),
            "dm_scd2": pd.read_sql_query(
                "SELECT * FROM dm_scd2_rank_progression", conn
            ),
            "fact_read": pd.read_sql_query(
                """
                SELECT
                    d.month,
                    fr.reader_id,
                    r.name AS reader_name,
                    r.reader_rank,
                    r.country,
                    fr.novel_id,
                    n.title AS novel_title,
                    n.genre,
                    n.rating,
                    w.name AS writer_name,
                    fr.total_read_time,
                    fr.chapters_read,
                    fr.fav_novel
                FROM fact_readtime fr
                JOIN dim_readers r ON fr.reader_sk = r.reader_sk
                JOIN dim_novels n ON fr.novel_id = n.novel_id
                JOIN dim_writers w ON fr.writer_id = w.writer_id
                JOIN dim_date d ON fr.date_id = d.date_id
                """,
                conn,
            ),
            "fact_tx": pd.read_sql_query(
                """
                SELECT
                    ft.transaction_id,
                    d.month,
                    ft.reader_id,
                    r.reader_rank,
                    r.country,
                    COALESCE(n.genre, 'Platform') AS genre,
                    ft.transaction_type,
                    ft.net_amount_usd,
                    ft.payment_method
                FROM fact_transactions ft
                JOIN dim_readers r ON ft.reader_sk = r.reader_sk
                JOIN dim_date d ON ft.date_id = d.date_id
                LEFT JOIN dim_novels n ON ft.novel_id = n.novel_id
                """,
                conn,
            ),
        }


st.markdown(
    """
    <div class="hero">
        <h2>XianxiaUniverse — Business Intelligence Dashboard</h2>
        <p>
            Platform Pembaca Novel Digital (Model WuxiaWorld) &bull;
            Hasil Data Warehouse: <b>Relasi Rank &amp; Jam Baca</b>,
            <b>Transaksi Pengguna</b>, dan <b>Performa Novel</b>
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

if not os.path.exists(DB_PATH):
    st.error(
        f"Database `{DB_PATH}` belum ditemukan. "
        "Jalankan seluruh cell pada `XianxiaUniverse_DWH_BI.ipynb` terlebih dahulu."
    )
    st.stop()

data = load_dwh_data(DB_PATH)
fact_read = data["fact_read"]
fact_tx = data["fact_tx"]
dim_readers = data["dim_readers"]
dim_benefits = data["dim_rank_benefits"]
dm_scd2 = data["dm_scd2"]

# Sidebar Filter
st.sidebar.markdown("### Filter Analitik")
months = sorted(fact_read["month"].unique().tolist())
m_range = st.sidebar.slider(
    "Rentang Bulan (2025)",
    int(months[0]),
    int(months[-1]),
    (int(months[0]), int(months[-1])),
)
sel_ranks = st.sidebar.multiselect("Reader Rank", RANK_ORDER, default=RANK_ORDER)
countries = sorted(fact_read["country"].unique().tolist())
sel_countries = st.sidebar.multiselect("Negara Pembaca", countries, default=countries)
genres = sorted(fact_read["genre"].unique().tolist())
sel_genres = st.sidebar.multiselect("Genre Novel", genres, default=genres)

st.sidebar.markdown(
    "---\n"
    "**Tim Proyek XianxiaUniverse**\n"
    "- Dzakanov Inshoofi (`F1D02310110`)\n"
    "- Wicaksono Hadidul Mannan (`F1D02310095`)\n"
    "- Rakasya Yoga Surya Pratama (`F1D02310022`)"
)
st.sidebar.info(
    "**Target User Dashboard:**\n"
    "Monetization & Product Manager serta Content Curator & Marketing Lead."
)

fr_f = fact_read[
    fact_read["month"].between(*m_range)
    & fact_read["reader_rank"].isin(sel_ranks)
    & fact_read["country"].isin(sel_countries)
    & fact_read["genre"].isin(sel_genres)
].copy()

ft_f = fact_tx[
    fact_tx["month"].between(*m_range)
    & fact_tx["reader_rank"].isin(sel_ranks)
    & fact_tx["country"].isin(sel_countries)
    & (fact_tx["genre"].isin(sel_genres) | (fact_tx["genre"] == "Platform"))
].copy()

# KPI Ringkasan Eksekutif
active_cnt = fr_f["reader_id"].nunique()
total_hrs = fr_f["total_read_time"].sum()
total_rev = ft_f["net_amount_usd"].sum()

kpi_items = [
    ("Pembaca Aktif", f"{active_cnt:,}"),
    ("Total Jam Baca", f"{total_hrs:,.1f} jam"),
    ("Rata-rata Jam Baca / User", f"{total_hrs / max(active_cnt, 1):,.1f} jam"),
    ("Total Transaksi (Revenue)", f"${total_rev:,.2f}"),
    ("ARPU (Revenue / User)", f"${total_rev / max(active_cnt, 1):,.2f}"),
]
for col, (label, value) in zip(st.columns(5), kpi_items):
    col.metric(label, value)

tab1, tab2, tab3 = st.tabs(
    [
        "1. Rank & Jam Baca (SCD Type 2)",
        "2. Transaksi & Benefit Rank",
        "3. Performa Novel, Genre & Penulis",
    ]
)

# TAB 1: RANK & JAM BACA
with tab1:
    st.subheader("Relasi Reader Rank terhadap Aktivitas & Jam Baca Pengguna")

    reader_read = ordered_rank(
        fr_f.groupby(["reader_id", "reader_rank"], as_index=False).agg(
            total_hours=("total_read_time", "sum")
        )
    )
    rank_summary = reader_read.groupby(
        "reader_rank", observed=True, as_index=False
    ).agg(avg_hours=("total_hours", "mean"))

    col1, col2 = st.columns(2)
    with col1:
        fig_bar = px.bar(
            rank_summary,
            x="reader_rank",
            y="avg_hours",
            color="reader_rank",
            color_discrete_map=RANK_COLORS,
            text=rank_summary["avg_hours"].map("{:.1f} j".format),
            title="Rata-rata Jam Baca per Pembaca Berdasarkan Reader Rank",
            labels={"reader_rank": "Reader Rank", "avg_hours": "Rata-rata Jam Baca (Jam)"},
        )
        fig_bar.update_traces(textposition="outside")
        fig_bar.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig_bar), width="stretch")

    with col2:
        fig_box = px.box(
            reader_read.sort_values("reader_rank"),
            x="reader_rank",
            y="total_hours",
            color="reader_rank",
            color_discrete_map=RANK_COLORS,
            title="Distribusi Sebaran Jam Baca per Pembaca Antar Rank",
            labels={"reader_rank": "Reader Rank", "total_hours": "Total Jam Baca (Jam)"},
        )
        fig_box.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig_box), width="stretch")

    monthly_read = ordered_rank(
        fr_f.groupby(["month", "reader_rank"], as_index=False).agg(
            total_hours=("total_read_time", "sum")
        )
    )
    fig_trend = px.area(
        monthly_read.sort_values(["month", "reader_rank"]),
        x="month",
        y="total_hours",
        color="reader_rank",
        color_discrete_map=RANK_COLORS,
        title="Tren Total Jam Baca Bulanan per Reader Rank (2025)",
        labels={
            "month": "Bulan (2025)",
            "total_hours": "Total Jam Baca (Jam)",
            "reader_rank": "Rank",
        },
    )
    fig_trend.update_xaxes(dtick=1)
    st.plotly_chart(style_fig(fig_trend, height=360), width="stretch")

    st.markdown("---")
    st.subheader("Analisis Historis SCD Type 2: Dampak Kenaikan Rank Pengguna")
    st.caption(
        "Melacak perubahan perilaku pembaca yang naik rank "
        "(Void Master -> True Monarch) dari histori `dim_readers`."
    )

    if not dm_scd2.empty:
        col1, col2 = st.columns([1.3, 1.0])
        vm_tm = dm_scd2[
            (dm_scd2["old_rank"] == "Void Master")
            & (dm_scd2["new_rank"] == "True Monarch")
        ]

        with col1:
            choice = st.radio(
                "Pilih Fokus Transisi Rank:",
                ["Semua Kenaikan Rank", "Void Master -> True Monarch"],
                index=1 if not vm_tm.empty else 0,
                horizontal=True,
            )
            scd = vm_tm if (choice == "Void Master -> True Monarch" and not vm_tm.empty) else dm_scd2
            comp = pd.DataFrame(
                {
                    "Metrik": [
                        "Rata-rata Jam Baca / Bulan",
                        "Rata-rata Jam Baca / Bulan",
                        "Rata-rata Belanja / Bulan (USD)",
                        "Rata-rata Belanja / Bulan (USD)",
                    ],
                    "Fase": [
                        "Sebelum Naik Rank (is_active=0)",
                        "Sesudah Naik Rank (is_active=1)",
                        "Sebelum Naik Rank (is_active=0)",
                        "Sesudah Naik Rank (is_active=1)",
                    ],
                    "Nilai": [
                        scd["avg_monthly_read_before"].mean(),
                        scd["avg_monthly_read_after"].mean(),
                        scd["avg_monthly_spend_before"].mean(),
                        scd["avg_monthly_spend_after"].mean(),
                    ],
                }
            )
            fig_scd = px.bar(
                comp,
                x="Metrik",
                y="Nilai",
                color="Fase",
                barmode="group",
                text=comp["Nilai"].map("{:.1f}".format),
                color_discrete_map={
                    "Sebelum Naik Rank (is_active=0)": "#94A3B8",
                    "Sesudah Naik Rank (is_active=1)": "#2563EB",
                },
                title=f"Perbandingan Historis SCD Type 2 ({len(scd)} Pembaca yang Naik Rank)",
            )
            fig_scd.update_traces(textposition="outside")
            st.plotly_chart(style_fig(fig_scd, height=380), width="stretch")

        with col2:
            read_lift = (
                scd["avg_monthly_read_after"].mean()
                / max(scd["avg_monthly_read_before"].mean(), 0.01)
                - 1
            ) * 100
            spend_lift = (
                scd["avg_monthly_spend_after"].mean()
                / max(scd["avg_monthly_spend_before"].mean(), 0.01)
                - 1
            ) * 100
            st.markdown(
                "<div class='insight'>"
                "<b>Insight Keputusan Bisnis (SCD Type 2):</b><br>"
                f"Pembaca yang naik rank mengalami kenaikan jam baca "
                f"<b>+{read_lift:.1f}%/bulan</b> dan transaksi "
                f"<b>+{spend_lift:.1f}%/bulan</b>.<br><br>"
                "<b>Rekomendasi:</b> Program <i>rank-up promotion</i> "
                "(trial 7 hari <i>Void Master -> True Monarch</i>) efektif mendorong "
                "retensi baca dan ARPU."
                "</div>",
                unsafe_allow_html=True,
            )
            st.markdown("**Riwayat Kenaikan Rank per Pembaca (`dim_readers`):**")
            labels_map = {
                row.reader_id: f"Reader #{row.reader_id} ({row.reader_name}: {row.old_rank} -> {row.new_rank})"
                for row in scd.head(20).itertuples()
            }
            pick = st.selectbox("Pilih pembaca:", list(labels_map), format_func=labels_map.get)
            hist_cols = [
                "reader_sk",
                "reader_id",
                "name",
                "reader_rank",
                "start_date",
                "end_date",
                "is_active",
            ]
            st.dataframe(
                dim_readers.loc[dim_readers["reader_id"] == pick, hist_cols],
                width="stretch",
                hide_index=True,
            )

# TAB 2: TRANSAKSI & BENEFIT RANK
with tab2:
    st.subheader("Analisis Monetisasi & Transaksi Pengguna (Model WuxiaWorld)")

    tx_rank = ordered_rank(
        ft_f.groupby(["reader_rank", "transaction_type"], as_index=False).agg(
            revenue=("net_amount_usd", "sum")
        )
    )

    col1, col2 = st.columns(2)
    with col1:
        fig_rev = px.bar(
            tx_rank.sort_values("reader_rank"),
            x="reader_rank",
            y="revenue",
            color="transaction_type",
            color_discrete_map=TX_COLORS,
            title="Total Revenue (USD) per Reader Rank & Jenis Transaksi",
            labels={
                "reader_rank": "Reader Rank",
                "revenue": "Total Revenue (USD)",
                "transaction_type": "Jenis Transaksi",
            },
        )
        st.plotly_chart(style_fig(fig_rev), width="stretch")

    with col2:
        active_by_rank = fr_f.groupby("reader_rank")["reader_id"].nunique().rename("active")
        pay_by_rank = ft_f.groupby("reader_rank").agg(
            payers=("reader_id", "nunique"),
            rev=("net_amount_usd", "sum"),
        )
        monet = ordered_rank(
            pd.concat([active_by_rank, pay_by_rank], axis=1).fillna(0).reset_index()
        ).sort_values("reader_rank")
        monet["arpu"] = monet["rev"] / monet["active"].replace(0, 1)
        monet["rate"] = monet["payers"] / monet["active"].replace(0, 1) * 100

        fig_arpu = go.Figure(
            [
                go.Bar(
                    x=monet["reader_rank"],
                    y=monet["arpu"],
                    name="ARPU (USD)",
                    marker_color="#2563EB",
                    text=monet["arpu"].map("${:.1f}".format),
                    textposition="outside",
                ),
                go.Scatter(
                    x=monet["reader_rank"],
                    y=monet["rate"],
                    name="Paying Rate (%)",
                    yaxis="y2",
                    mode="lines+markers+text",
                    text=monet["rate"].map("{:.0f}%".format),
                    textposition="top center",
                    line=dict(color="#0D9488", width=3),
                    marker=dict(size=8),
                ),
            ]
        )
        fig_arpu.update_layout(
            title="ARPU (USD) vs Paying Conversion Rate (%) per Reader Rank",
            yaxis=dict(title="ARPU (USD)"),
            yaxis2=dict(
                title="Paying Rate (%)",
                overlaying="y",
                side="right",
                range=[0, 118],
                showgrid=False,
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(style_fig(fig_arpu), width="stretch")

    user_read = fr_f.groupby(["reader_id", "reader_name", "country"], as_index=False).agg(
        total_read_hours=("total_read_time", "sum"),
        total_chapters=("chapters_read", "sum"),
        reader_rank=("reader_rank", "last"),
        fav_novel=("fav_novel", "first"),
    )
    user_tx = ft_f.groupby("reader_id", as_index=False).agg(
        total_spend_usd=("net_amount_usd", "sum"),
        tx_count=("transaction_id", "count"),
    )
    user_comb = ordered_rank(
        user_read.merge(user_tx, on="reader_id", how="left").fillna(
            {"total_spend_usd": 0.0, "tx_count": 0}
        )
    )
    corr_val = (
        user_comb["total_read_hours"].corr(user_comb["total_spend_usd"])
        if len(user_comb) > 2
        else 0.0
    )

    col1, col2 = st.columns([1.45, 1.0])
    with col1:
        fig_scatter = px.scatter(
            user_comb.sort_values("reader_rank"),
            x="total_read_hours",
            y="total_spend_usd",
            color="reader_rank",
            size="total_chapters",
            color_discrete_map=RANK_COLORS,
            hover_data=["reader_name", "country", "fav_novel", "tx_count"],
            title=f"Hubungan Jam Baca vs Total Belanja Pengguna per Rank (Pearson r = {corr_val:.3f})",
            labels={
                "total_read_hours": "Total Jam Baca (Jam)",
                "total_spend_usd": "Total Transaksi (USD)",
                "reader_rank": "Reader Rank",
            },
        )
        st.plotly_chart(style_fig(fig_scatter, height=410), width="stretch")

    with col2:
        pay_dist = ft_f.groupby("payment_method", as_index=False).agg(
            total_revenue=("net_amount_usd", "sum")
        )
        fig_pie = px.pie(
            pay_dist.sort_values("total_revenue", ascending=False),
            names="payment_method",
            values="total_revenue",
            hole=0.48,
            color_discrete_sequence=["#2563EB", "#0D9488", "#6366F1", "#60A5FA", "#D97706"],
            title="Distribusi Revenue Menurut Metode Pembayaran",
        )
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(style_fig(fig_pie, height=410), width="stretch")

    st.markdown("---")
    st.subheader("Struktur Tier & Benefit per Reader Rank")
    st.dataframe(
        dim_benefits.rename(
            columns={
                "rank_id": "Rank ID",
                "reader_rank": "Reader Rank",
                "rank_order": "Urutan",
                "monthly_fee_usd": "Biaya / Bulan ($)",
                "free_vip_chapters_per_day": "Free VIP Ch / Hari",
                "coin_discount_pct": "Diskon Koin (%)",
                "early_access_chapters": "Early Access (Ch)",
                "ad_free": "Bebas Iklan",
                "benefit_score": "Skor Benefit",
            }
        ),
        width="stretch",
        hide_index=True,
    )

# TAB 3: PERFORMA NOVEL, GENRE & PENULIS
with tab3:
    st.subheader("Data Mart Content Curator & Marketing: Popularitas Genre, Novel & Penulis")

    col1, col2 = st.columns([1.2, 1.0])
    with col1:
        genre_heat = (
            fr_f.groupby(["genre", "reader_rank"])["total_read_time"]
            .sum()
            .unstack(fill_value=0)
        )
        genre_heat = genre_heat[[col for col in RANK_ORDER if col in genre_heat.columns]]
        fig_heat = px.imshow(
            genre_heat,
            text_auto=".0f",
            color_continuous_scale="Blues",
            aspect="auto",
            title="Heatmap Total Jam Baca: Genre Novel x Reader Rank",
            labels={"x": "Reader Rank", "y": "Genre Novel", "color": "Jam Baca"},
        )
        st.plotly_chart(style_fig(fig_heat), width="stretch")

    with col2:
        genre_tot = (
            fr_f.groupby("genre", as_index=False)
            .agg(total_read_hours=("total_read_time", "sum"))
            .sort_values("total_read_hours")
        )
        fig_genre = px.bar(
            genre_tot,
            x="total_read_hours",
            y="genre",
            orientation="h",
            color_discrete_sequence=["#2563EB"],
            text=genre_tot["total_read_hours"].map("{:,.0f} j".format),
            title="Total Jam Baca Berdasarkan Genre Novel",
            labels={"total_read_hours": "Total Jam Baca (Jam)", "genre": "Genre Novel"},
        )
        fig_genre.update_traces(textposition="outside")
        st.plotly_chart(style_fig(fig_genre), width="stretch")

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### Top 10 Novel Berdasarkan Total Jam Baca")
        top_novels = (
            fr_f.groupby(["novel_title", "genre", "writer_name", "rating"], as_index=False)
            .agg(
                total_read_hours=("total_read_time", "sum"),
                unique_readers=("reader_id", "nunique"),
                chapters_read=("chapters_read", "sum"),
            )
            .sort_values("total_read_hours", ascending=False)
            .head(10)
        )
        st.dataframe(
            top_novels.rename(
                columns={
                    "novel_title": "Judul Novel",
                    "genre": "Genre",
                    "writer_name": "Penulis",
                    "rating": "Rating",
                    "total_read_hours": "Total Jam Baca",
                    "unique_readers": "Pembaca Unik",
                    "chapters_read": "Chapter Dibaca",
                }
            ),
            width="stretch",
            hide_index=True,
        )

    with col2:
        st.markdown("#### Top 10 Penulis Berdasarkan Total Jam Baca")
        top_writers = (
            fr_f.groupby("writer_name", as_index=False)
            .agg(
                novels_read=("novel_id", "nunique"),
                unique_readers=("reader_id", "nunique"),
                total_read_hours=("total_read_time", "sum"),
                chapters_read=("chapters_read", "sum"),
            )
            .sort_values("total_read_hours", ascending=False)
            .head(10)
        )
        st.dataframe(
            top_writers.rename(
                columns={
                    "writer_name": "Nama Penulis",
                    "novels_read": "Jumlah Novel",
                    "unique_readers": "Pembaca Unik",
                    "total_read_hours": "Total Jam Baca",
                    "chapters_read": "Chapter Dibaca",
                }
            ),
            width="stretch",
            hide_index=True,
        )
