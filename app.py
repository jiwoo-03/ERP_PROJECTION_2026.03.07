import sys
from pathlib import Path

# 실행 위치에 관계없이 erp_app/ 디렉토리를 sys.path 최우선으로 추가
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import streamlit as st
from database import init_db

st.set_page_config(
    page_title="경량 ERP 시스템",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

PAGES = {
    "📦 구매 발주 관리":      "modules.po_management",
    "📊 재고 현황 대시보드":  "modules.inventory",
    "🏢 협력사 관리":         "modules.vendor",
    "💰 원가 분석 리포트":    "modules.cost_analysis",
    "🔄 입출고 기록":         "modules.stock_movement",
    "⚙️ MRP 계산기":          "modules.mrp_calculator",
}

with st.sidebar:
    st.title("🏭 경량 ERP 시스템")
    st.caption("제조업 통합 관리 플랫폼")
    st.divider()
    page = st.radio("메뉴 선택", list(PAGES.keys()), label_visibility="collapsed")
    st.divider()
    st.caption("SQLite 기반 · Streamlit")

import importlib
mod = importlib.import_module(PAGES[page])
mod.show()
