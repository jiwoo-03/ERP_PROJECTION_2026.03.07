import streamlit as st
import pandas as pd
from database import df_query, execute

GRADE_STYLE = {
    "A": "background-color:#d4edda;color:#155724;font-weight:bold",
    "B": "background-color:#fff3cd;color:#856404;font-weight:bold",
    "C": "background-color:#f8d7da;color:#721c24;font-weight:bold",
}


def show():
    st.title("🏢 협력사 관리")

    tab_list, tab_new = st.tabs(["📋 협력사 목록", "➕ 협력사 등록"])

    # ── 협력사 목록 ────────────────────────────────────────────────────────────
    with tab_list:
        fc1, fc2 = st.columns([3, 2])
        with fc1:
            search = st.text_input("🔍 검색", placeholder="업체명 또는 담당자 이름")
        with fc2:
            grade_f = st.selectbox("평가등급 필터", ["전체", "A", "B", "C"])

        sql    = "SELECT * FROM vendors WHERE 1=1"
        params = []
        if search.strip():
            sql += " AND (company_name LIKE ? OR contact_person LIKE ?)"
            params += [f"%{search}%", f"%{search}%"]
        if grade_f != "전체":
            sql += " AND grade=?"
            params.append(grade_f)
        sql += " ORDER BY grade, company_name"

        df = df_query(sql, params if params else None)

        # KPI
        grade_cnt = df_query("SELECT grade, COUNT(*) AS n FROM vendors GROUP BY grade")
        g = grade_cnt.set_index("grade")["n"].to_dict()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("전체 협력사", df_query("SELECT COUNT(*) AS n FROM vendors")["n"].iloc[0])
        k2.metric("🟢 A등급", g.get("A", 0))
        k3.metric("🟡 B등급", g.get("B", 0))
        k4.metric("🔴 C등급", g.get("C", 0))

        st.divider()

        if df.empty:
            st.info("검색 결과가 없습니다.")
        else:
            display = df[["company_name","industry","contact_person","phone",
                          "email","supplied_items","grade","created_at"]].copy()
            display.columns = ["업체명","업종","담당자","연락처","이메일","납품품목","평가등급","등록일"]

            def style_grade(s):
                return [GRADE_STYLE.get(v, "") for v in s]

            styled = display.style.apply(style_grade, subset=["평가등급"])
            st.dataframe(styled, use_container_width=True, hide_index=True)

    # ── 협력사 등록 ────────────────────────────────────────────────────────────
    with tab_new:
        st.subheader("신규 협력사 등록")

        with st.form("vendor_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                company  = st.text_input("업체명 *")
                industry = st.text_input("업종")
                contact  = st.text_input("담당자 *")
                phone    = st.text_input("연락처")
            with c2:
                email    = st.text_input("이메일")
                items    = st.text_area("납품 품목 (쉼표로 구분)", height=100)
                grade    = st.selectbox("평가등급 *", ["A", "B", "C"])

            if st.form_submit_button("협력사 등록", type="primary"):
                if not company.strip() or not contact.strip():
                    st.error("업체명과 담당자는 필수 항목입니다.")
                else:
                    execute(
                        """INSERT INTO vendors
                           (company_name,industry,contact_person,phone,email,supplied_items,grade)
                           VALUES (?,?,?,?,?,?,?)""",
                        [company, industry, contact, phone, email, items, grade],
                    )
                    st.success(f"**{company}** 협력사가 등록되었습니다!")
                    st.rerun()
