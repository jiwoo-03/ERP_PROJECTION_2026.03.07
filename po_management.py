import streamlit as st
import pandas as pd
from datetime import date, timedelta
from database import df_query, execute

STATUS_COLORS = {
    "대기": "background-color:#fff3cd",
    "승인": "background-color:#d4edda",
    "완료": "background-color:#d1ecf1",
    "취소": "background-color:#f8d7da",
}


def _gen_po_number() -> str:
    today_str = date.today().strftime("%Y%m%d")
    cnt = df_query(
        "SELECT COUNT(*) AS n FROM purchase_orders WHERE po_number LIKE ?",
        [f"PO-{today_str}-%"],
    )["n"].iloc[0]
    return f"PO-{today_str}-{int(cnt)+1:03d}"


def show():
    st.title("📦 구매 발주 관리")

    tab_list, tab_new = st.tabs(["📋 발주 조회 · 상태 변경", "➕ 신규 발주 등록"])

    # ── 발주 조회 ──────────────────────────────────────────────────────────────
    with tab_list:
        col_f, col_s = st.columns([2, 5])
        with col_f:
            status_f = st.selectbox("상태 필터", ["전체", "대기", "승인", "완료", "취소"])

        if status_f == "전체":
            df = df_query("SELECT * FROM purchase_orders ORDER BY created_at DESC")
        else:
            df = df_query(
                "SELECT * FROM purchase_orders WHERE status=? ORDER BY created_at DESC",
                [status_f],
            )

        # KPI
        all_df = df_query("SELECT * FROM purchase_orders")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("전체 발주",     len(all_df))
        m2.metric("총 발주금액",   f"₩{all_df['total_amount'].sum():,.0f}")
        m3.metric("🟡 대기",       int((all_df["status"] == "대기").sum()))
        m4.metric("🟢 승인",       int((all_df["status"] == "승인").sum()))
        m5.metric("✅ 완료",       int((all_df["status"] == "완료").sum()))

        st.divider()

        if df.empty:
            st.info("해당 조건의 발주 건이 없습니다.")
        else:
            display = df[["po_number","vendor_name","item_name","quantity",
                          "unit_price","total_amount","delivery_date","manager","status","created_at"]].copy()
            display.columns = ["발주번호","협력사","품목","수량","단가","합계금액","납기일","담당자","상태","등록일시"]

            def style_status(s):
                return [STATUS_COLORS.get(v, "") for v in s]

            styled = (
                display.style
                .apply(style_status, subset=["상태"])
                .format({"단가": "{:,.0f}", "합계금액": "{:,.0f}"})
            )
            st.dataframe(styled, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("상태 변경")

        all_pos = df_query(
            "SELECT po_number, status FROM purchase_orders ORDER BY created_at DESC"
        )
        if not all_pos.empty:
            po_labels = [
                f"{r['po_number']}  [{r['status']}]"
                for _, r in all_pos.iterrows()
            ]
            with st.form("status_form"):
                fc1, fc2 = st.columns([3, 2])
                with fc1:
                    sel_label = st.selectbox("발주번호 선택", po_labels)
                with fc2:
                    new_status = st.selectbox("변경할 상태", ["대기", "승인", "완료", "취소"])
                if st.form_submit_button("변경 적용", type="primary"):
                    sel_po = sel_label.split("  ")[0]
                    execute(
                        "UPDATE purchase_orders SET status=? WHERE po_number=?",
                        [new_status, sel_po],
                    )
                    st.success(f"**{sel_po}** 상태 → **{new_status}** 변경 완료")
                    st.rerun()

    # ── 신규 발주 등록 ─────────────────────────────────────────────────────────
    with tab_new:
        vendors = df_query("SELECT company_name FROM vendors ORDER BY company_name")["company_name"].tolist()
        items   = df_query("SELECT item_name FROM inventory ORDER BY item_name")["item_name"].tolist()

        po_num = _gen_po_number()
        st.info(f"자동 발주번호: **{po_num}**")

        with st.form("po_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                vendor  = st.selectbox("협력사명 *", vendors)
                item    = st.selectbox("품목 *", items)
                qty     = st.number_input("수량 *", min_value=1, value=100, step=10)
            with c2:
                price   = st.number_input("단가 (원) *", min_value=0, value=1000, step=100)
                deliv   = st.date_input("납기일 *", value=date.today() + timedelta(days=7))
                manager = st.text_input("담당자 *")

            total = qty * price
            st.metric("합계금액 (자동계산)", f"₩{total:,}")

            if st.form_submit_button("발주 등록", type="primary"):
                if not manager.strip():
                    st.error("담당자를 입력해주세요.")
                else:
                    execute(
                        """INSERT INTO purchase_orders
                           (po_number,vendor_name,item_name,quantity,unit_price,
                            total_amount,delivery_date,manager,status)
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        [po_num, vendor, item, qty, price, total, str(deliv), manager, "대기"],
                    )
                    st.success(f"발주 **{po_num}** 등록 완료!")
                    st.rerun()
