import streamlit as st
import pandas as pd
from datetime import date, timedelta
from database import df_query


def show():
    st.title("⚙️ MRP 계산기")
    st.caption("완제품 수량 → BOM 기반 순소요량 자동 계산 → 발주 권고")

    # ── 입력 ──────────────────────────────────────────────────────────────────
    products = df_query(
        "SELECT DISTINCT product_name FROM bom ORDER BY product_name"
    )["product_name"].tolist()

    if not products:
        st.warning("BOM 데이터가 없습니다. DB를 초기화해주세요.")
        return

    c1, c2 = st.columns([3, 2])
    with c1:
        product = st.selectbox("완제품 선택", products)
    with c2:
        prod_qty = st.number_input("생산 목표 수량", min_value=1, value=10, step=1)

    # ── BOM 표시 ───────────────────────────────────────────────────────────────
    bom = df_query(
        """SELECT material_name, required_qty_per_unit, current_stock, lead_time_days, unit
           FROM bom WHERE product_name=? ORDER BY material_name""",
        [product],
    )

    if bom.empty:
        st.warning("선택한 제품의 BOM 정보가 없습니다.")
        return

    st.subheader(f"BOM 구성표 — {product}")
    bom_disp = bom.copy()
    bom_disp.columns = ["자재명", "단위소요량", "현재고", "리드타임(일)", "단위"]
    bom_disp["총소요량(예상)"] = (bom_disp["단위소요량"] * prod_qty).astype(int)
    st.dataframe(bom_disp, use_container_width=True, hide_index=True)

    st.divider()

    # ── MRP 계산 ───────────────────────────────────────────────────────────────
    if st.button("📊 MRP 계산 실행", type="primary"):
        today   = date.today()
        results = []

        for _, row in bom.iterrows():
            gross_req = float(row["required_qty_per_unit"]) * prod_qty
            net_req   = max(0.0, gross_req - float(row["current_stock"]))
            need_order = net_req > 0

            order_by = (
                (today - timedelta(days=int(row["lead_time_days"]))).strftime("%Y-%m-%d")
                if need_order else "—"
            )
            results.append({
                "자재명":      row["material_name"],
                "총소요량":    int(gross_req),
                "현재고":      int(row["current_stock"]),
                "순소요량":    int(net_req),
                "권고발주량":  int(net_req) if need_order else 0,
                "발주 필요":   "✅ 발주 필요" if need_order else "— 재고 충분",
                "발주 기한":   order_by,
                "단위":        row["unit"],
            })

        res_df  = pd.DataFrame(results)
        need_df = res_df[res_df["순소요량"] > 0]

        # KPI
        k1, k2, k3 = st.columns(3)
        k1.metric("전체 자재 수",    len(res_df))
        k2.metric("⚠ 발주 필요",    len(need_df))
        k3.metric("✅ 재고 충분",    len(res_df) - len(need_df))

        st.subheader("MRP 계산 결과")

        def style_need(s):
            styles = []
            for v in s:
                if "발주 필요" in str(v):
                    styles.append("background-color:#fff3cd;color:#856404;font-weight:bold")
                else:
                    styles.append("background-color:#d4edda;color:#155724")
            return styles

        styled = res_df.style.apply(style_need, subset=["발주 필요"])
        st.dataframe(styled, use_container_width=True, hide_index=True)

        st.divider()

        # ── 발주 권고 목록 ─────────────────────────────────────────────────────
        if not need_df.empty:
            st.subheader("📋 발주 권고 목록")
            st.warning(f"총 **{len(need_df)}개** 자재에 대해 발주가 필요합니다.")

            order_table = need_df[["자재명", "권고발주량", "단위", "발주 기한"]].copy()
            st.dataframe(order_table, use_container_width=True, hide_index=True)

            # 리드타임 시각화
            st.subheader("리드타임 현황 (발주 기한 → 납기일)")
            import plotly.express as px

            lt_df = need_df[need_df["발주 기한"] != "—"].copy()
            if not lt_df.empty:
                lt_df["발주 기한 dt"] = pd.to_datetime(lt_df["발주 기한"])
                lt_df["리드타임(일)"]  = bom.set_index("material_name")["lead_time_days"].reindex(
                    lt_df["자재명"].values
                ).values

                fig = px.bar(
                    lt_df, x="자재명", y="리드타임(일)",
                    color="리드타임(일)",
                    color_continuous_scale="RdYlGn_r",
                    template="plotly_dark",
                    title="자재별 리드타임 (일)",
                    text="리드타임(일)",
                )
                fig.update_layout(height=300, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

            st.info("💡 **구매 발주 관리** 메뉴에서 발주를 직접 등록하세요.")
        else:
            st.success("✅ 모든 자재의 재고가 충분합니다. 발주가 필요하지 않습니다.")
