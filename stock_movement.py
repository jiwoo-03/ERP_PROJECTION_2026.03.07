import streamlit as st
import pandas as pd
from datetime import date, timedelta
from database import df_query, execute

TYPE_STYLE = {
    "입고": "background-color:#d4edda;color:#155724",
    "출고": "background-color:#f8d7da;color:#721c24",
}


def show():
    st.title("🔄 입출고 기록 및 조회")

    tab_hist, tab_in, tab_out = st.tabs(["📋 이력 조회", "📥 입고 등록", "📤 출고 등록"])

    # ── 이력 조회 ──────────────────────────────────────────────────────────────
    with tab_hist:
        fc1, fc2, fc3 = st.columns([2, 2, 1])
        with fc1:
            start_d = st.date_input("시작일", value=date.today() - timedelta(days=30))
        with fc2:
            end_d   = st.date_input("종료일", value=date.today())
        with fc3:
            type_f  = st.selectbox("구분", ["전체", "입고", "출고"])

        sql    = "SELECT * FROM stock_movements WHERE movement_date BETWEEN ? AND ?"
        params = [str(start_d), str(end_d)]
        if type_f != "전체":
            sql += " AND movement_type=?"; params.append(type_f)
        sql += " ORDER BY movement_date DESC, id DESC"

        df = df_query(sql, params)

        if df.empty:
            st.info("해당 기간에 입출고 기록이 없습니다.")
        else:
            inbound  = int(df[df["movement_type"]=="입고"]["quantity"].sum())
            outbound = int(df[df["movement_type"]=="출고"]["quantity"].sum())
            net      = inbound - outbound

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("조회 건수",  len(df))
            k2.metric("📥 총 입고량", f"{inbound:,}")
            k3.metric("📤 총 출고량", f"{outbound:,}")
            k4.metric("🔢 순 증감",   f"{net:+,}")

            st.divider()

            display = df[["movement_date","movement_type","item_name","quantity",
                          "source_destination","manager","notes"]].copy()
            display.columns = ["날짜","구분","품목","수량","입출고처","담당자","비고"]

            def style_type(s):
                return [TYPE_STYLE.get(v, "") for v in s]

            styled = display.style.apply(style_type, subset=["구분"])
            st.dataframe(styled, use_container_width=True, hide_index=True)

            st.divider()
            st.subheader("품목별 입출고 현황 요약")
            summary = (
                df.groupby(["item_name", "movement_type"])["quantity"]
                .sum()
                .unstack(fill_value=0)
                .reset_index()
            )
            if "입고" not in summary.columns: summary["입고"] = 0
            if "출고" not in summary.columns: summary["출고"] = 0
            summary.columns.name = None
            summary["순증감"] = summary["입고"] - summary["출고"]
            summary = summary.rename(columns={"item_name": "품목"})
            st.dataframe(summary, use_container_width=True, hide_index=True)

    # ── 입고 등록 ──────────────────────────────────────────────────────────────
    with tab_in:
        st.subheader("입고 등록")
        inv_items = df_query("SELECT item_name, current_stock FROM inventory ORDER BY item_name")

        with st.form("inbound_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                in_date    = st.date_input("입고 날짜", value=date.today())
                in_item    = st.selectbox("품목 *", inv_items["item_name"].tolist())
                in_qty     = st.number_input("수량 *", min_value=1, value=100, step=10)
            with c2:
                in_source  = st.text_input("입고처 *")
                in_manager = st.text_input("담당자 *")
                in_notes   = st.text_area("비고", height=80)

            # 현재고 표시
            if not inv_items.empty:
                cur = inv_items[inv_items["item_name"] == in_item]["current_stock"].values
                if len(cur):
                    st.info(f"현재 재고: **{cur[0]:,}개** → 입고 후: **{cur[0] + in_qty:,}개**")

            if st.form_submit_button("입고 등록", type="primary"):
                if not in_source.strip() or not in_manager.strip():
                    st.error("입고처와 담당자를 입력해주세요.")
                else:
                    execute(
                        """INSERT INTO stock_movements
                           (movement_date,movement_type,item_name,quantity,
                            source_destination,manager,notes)
                           VALUES (?,?,?,?,?,?,?)""",
                        [str(in_date), "입고", in_item, in_qty, in_source, in_manager, in_notes],
                    )
                    execute(
                        """UPDATE inventory
                           SET current_stock = current_stock + ?,
                               last_updated  = CURRENT_TIMESTAMP
                           WHERE item_name = ?""",
                        [in_qty, in_item],
                    )
                    st.success(f"입고 완료: **{in_item}** {in_qty:,}개")
                    st.rerun()

    # ── 출고 등록 ──────────────────────────────────────────────────────────────
    with tab_out:
        st.subheader("출고 등록")
        inv_items2 = df_query("SELECT item_name, current_stock FROM inventory ORDER BY item_name")

        with st.form("outbound_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                out_date    = st.date_input("출고 날짜", value=date.today())
                out_item    = st.selectbox("품목 *", inv_items2["item_name"].tolist())
                out_qty     = st.number_input("수량 *", min_value=1, value=10, step=5)
            with c2:
                out_dest    = st.text_input("출고처 *")
                out_manager = st.text_input("담당자 *")
                out_notes   = st.text_area("비고", height=80)

            if not inv_items2.empty:
                cur2 = inv_items2[inv_items2["item_name"] == out_item]["current_stock"].values
                if len(cur2):
                    remaining = cur2[0] - out_qty
                    color = "⚠" if remaining < 0 else "ℹ"
                    st.info(f"현재 재고: **{cur2[0]:,}개** → 출고 후 예상: **{remaining:,}개** {color}")

            if st.form_submit_button("출고 등록", type="primary"):
                if not out_dest.strip() or not out_manager.strip():
                    st.error("출고처와 담당자를 입력해주세요.")
                else:
                    stock_row = df_query(
                        "SELECT current_stock FROM inventory WHERE item_name=?", [out_item]
                    )
                    cur_stock = int(stock_row["current_stock"].iloc[0]) if not stock_row.empty else 0
                    if cur_stock < out_qty:
                        st.error(f"재고 부족! 현재 재고 **{cur_stock:,}개** < 출고 요청 **{out_qty:,}개**")
                    else:
                        execute(
                            """INSERT INTO stock_movements
                               (movement_date,movement_type,item_name,quantity,
                                source_destination,manager,notes)
                               VALUES (?,?,?,?,?,?,?)""",
                            [str(out_date), "출고", out_item, out_qty, out_dest, out_manager, out_notes],
                        )
                        execute(
                            """UPDATE inventory
                               SET current_stock = current_stock - ?,
                                   last_updated  = CURRENT_TIMESTAMP
                               WHERE item_name = ?""",
                            [out_qty, out_item],
                        )
                        st.success(f"출고 완료: **{out_item}** {out_qty:,}개")
                        st.rerun()
