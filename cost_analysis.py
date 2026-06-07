import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from database import df_query


def show():
    st.title("💰 원가 분석 리포트")

    # ── 월별 구매금액 + 협력사 비중 ────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("월별 구매금액")
        monthly = df_query("""
            SELECT strftime('%Y-%m', purchase_date) AS month, SUM(total_amount) AS total
            FROM cost_history
            GROUP BY month ORDER BY month
        """)
        if not monthly.empty:
            fig1 = px.bar(
                monthly, x="month", y="total",
                labels={"month": "월", "total": "구매금액 (원)"},
                color_discrete_sequence=["#3b82f6"],
                template="plotly_dark",
                text_auto=".3s",
            )
            fig1.update_layout(height=360, xaxis_tickangle=-45)
            st.plotly_chart(fig1, use_container_width=True)
        else:
            st.info("데이터가 없습니다.")

    with col2:
        st.subheader("협력사별 구매비중")
        vendor_share = df_query("""
            SELECT vendor_name, SUM(total_amount) AS total
            FROM cost_history GROUP BY vendor_name ORDER BY total DESC
        """)
        if not vendor_share.empty:
            fig2 = px.pie(
                vendor_share, values="total", names="vendor_name",
                template="plotly_dark", hole=0.38,
            )
            fig2.update_traces(textposition="inside", textinfo="percent+label")
            fig2.update_layout(height=360, showlegend=True)
            st.plotly_chart(fig2, use_container_width=True)

    st.divider()

    # ── 전월 대비 단가 변동률 ──────────────────────────────────────────────────
    st.subheader("품목별 단가 변동 분석 (전월 대비)")

    price_chg = df_query("""
        WITH ranked AS (
            SELECT item_name, vendor_name, unit_price, purchase_date,
                   ROW_NUMBER() OVER (PARTITION BY item_name ORDER BY purchase_date DESC) AS rn
            FROM cost_history
        )
        SELECT
            c.item_name   AS 품목명,
            c.vendor_name AS 협력사,
            c.unit_price  AS 현재단가,
            p.unit_price  AS 전월단가,
            ROUND((c.unit_price - p.unit_price) * 100.0 / p.unit_price, 2) AS 변동률
        FROM ranked c
        LEFT JOIN ranked p ON c.item_name = p.item_name AND p.rn = 2
        WHERE c.rn = 1
    """)

    if not price_chg.empty:
        def style_change(s):
            styles = []
            for v in s:
                if pd.isna(v):
                    styles.append("")
                elif v > 0:
                    styles.append("color:#ef4444;font-weight:bold")
                elif v < 0:
                    styles.append("color:#22c55e;font-weight:bold")
                else:
                    styles.append("")
            return styles

        styled = (
            price_chg.style
            .format({"현재단가": "{:,.0f}", "전월단가": "{:,.0f}",
                     "변동률": lambda v: f"{v:+.2f}%" if pd.notna(v) else "—"})
            .apply(style_change, subset=["변동률"])
        )
        st.dataframe(styled, use_container_width=True, hide_index=True)

    st.divider()

    # ── 단가 이력 조회 ─────────────────────────────────────────────────────────
    st.subheader("단가 이력 전체 조회")

    item_list = df_query("SELECT DISTINCT item_name FROM cost_history ORDER BY item_name")["item_name"].tolist()
    fc1, fc2 = st.columns([3, 2])
    with fc1:
        sel_item = st.selectbox("품목 선택", ["전체"] + item_list)
    with fc2:
        sel_vendor = st.selectbox(
            "협력사 선택",
            ["전체"] + df_query("SELECT DISTINCT vendor_name FROM cost_history ORDER BY vendor_name")["vendor_name"].tolist(),
        )

    sql    = "SELECT * FROM cost_history WHERE 1=1"
    params = []
    if sel_item != "전체":
        sql += " AND item_name=?"; params.append(sel_item)
    if sel_vendor != "전체":
        sql += " AND vendor_name=?"; params.append(sel_vendor)
    sql += " ORDER BY purchase_date DESC"

    hist = df_query(sql, params if params else None)

    if not hist.empty:
        hist = hist.drop(columns=["id"]).rename(columns={
            "item_name":     "품목명",
            "vendor_name":   "협력사",
            "unit_price":    "단가",
            "quantity":      "수량",
            "total_amount":  "합계금액",
            "purchase_date": "구매일",
        })
        st.dataframe(
            hist.style.format({"단가": "{:,.0f}", "합계금액": "{:,.0f}"}),
            use_container_width=True, hide_index=True,
        )

        # Line chart for selected item
        if sel_item != "전체":
            fig3 = px.line(
                hist.sort_values("구매일"), x="구매일", y="단가",
                markers=True, template="plotly_dark",
                title=f"{sel_item} 단가 추이",
                color_discrete_sequence=["#f59e0b"],
            )
            fig3.update_layout(height=300)
            st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("조회된 데이터가 없습니다.")
