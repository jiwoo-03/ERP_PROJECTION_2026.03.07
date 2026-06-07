import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from database import df_query


def show():
    st.title("📊 재고 현황 대시보드")

    df = df_query("SELECT * FROM inventory ORDER BY item_name")
    if df.empty:
        st.info("재고 데이터가 없습니다.")
        return

    df["재고금액"] = df["current_stock"] * df["unit_price"]

    # ── KPI 카드 ───────────────────────────────────────────────────────────────
    total_val    = df["재고금액"].sum()
    below_safety = int((df["current_stock"] < df["safety_stock"]).sum())
    total_items  = len(df)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("💰 총 재고 금액",    f"₩{total_val:,.0f}")
    k2.metric("📦 전체 품목 수",    f"{total_items} 종")
    k3.metric("⚠ 안전재고 미달",   f"{below_safety} 건",
              delta=str(-below_safety) if below_safety else None, delta_color="inverse")
    k4.metric("✅ 정상 품목",       f"{total_items - below_safety} 건")

    st.divider()

    # ── 재고 테이블 ────────────────────────────────────────────────────────────
    st.subheader("품목별 재고 현황")

    display = df[["item_code","item_name","category","current_stock",
                  "safety_stock","unit_price","unit","재고금액"]].copy()
    display.columns = ["품목코드","품목명","분류","현재고","안전재고","단가","단위","재고금액"]
    display["상태"] = display.apply(
        lambda r: "⚠ 부족" if r["현재고"] < r["안전재고"] else "✅ 정상", axis=1
    )

    def row_style(row):
        if row["현재고"] < row["안전재고"]:
            return ["background-color:#ffe4e4"] * len(row)
        return [""] * len(row)

    styled = (
        display.style
        .apply(row_style, axis=1)
        .format({"단가": "{:,.0f}", "재고금액": "{:,.0f}"})
    )
    st.dataframe(styled, use_container_width=True, hide_index=True)

    st.divider()

    # ── 차트 ──────────────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("품목별 현재고")
        display["색상"] = display["상태"].map({"⚠ 부족": "#ef4444", "✅ 정상": "#22c55e"})
        fig1 = go.Figure(go.Bar(
            x=display["품목명"],
            y=display["현재고"],
            marker_color=display["색상"].tolist(),
            text=display["현재고"],
            textposition="outside",
        ))
        fig1.add_scatter(
            x=display["품목명"], y=display["안전재고"],
            mode="lines+markers",
            name="안전재고", line=dict(color="#f59e0b", dash="dash", width=2),
        )
        fig1.update_layout(
            template="plotly_dark", height=360,
            xaxis_tickangle=-30, showlegend=True,
            legend=dict(orientation="h", y=1.1),
        )
        st.plotly_chart(fig1, use_container_width=True)

    with col2:
        st.subheader("재고 금액 구성")
        fig2 = px.pie(
            display, values="재고금액", names="품목명",
            template="plotly_dark", hole=0.4,
        )
        fig2.update_traces(textposition="inside", textinfo="percent+label")
        fig2.update_layout(height=360, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    # ── 입출고 추이 ────────────────────────────────────────────────────────────
    st.subheader("입출고 추이 (최근 30일)")

    mv = df_query("""
        SELECT
            movement_date,
            SUM(CASE WHEN movement_type='입고' THEN quantity ELSE 0 END) AS 입고,
            SUM(CASE WHEN movement_type='출고' THEN quantity ELSE 0 END) AS 출고
        FROM stock_movements
        WHERE movement_date >= date('now','-30 days')
        GROUP BY movement_date
        ORDER BY movement_date
    """)

    if not mv.empty:
        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(
            x=mv["movement_date"], y=mv["입고"],
            name="입고", mode="lines+markers",
            line=dict(color="#22c55e", width=2),
        ))
        fig3.add_trace(go.Scatter(
            x=mv["movement_date"], y=mv["출고"],
            name="출고", mode="lines+markers",
            line=dict(color="#ef4444", width=2),
        ))
        fig3.update_layout(
            template="plotly_dark", height=300,
            xaxis_title="날짜", yaxis_title="수량",
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("최근 30일 입출고 데이터가 없습니다.")
