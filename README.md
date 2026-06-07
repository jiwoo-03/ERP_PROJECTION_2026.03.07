# 경량 ERP 시스템

Streamlit + SQLite 기반 제조업 경량 ERP 웹 애플리케이션

## 기술 스택

| 구분 | 기술 |
|------|------|
| Frontend | Streamlit |
| Backend | Python 3.10+ |
| DB | SQLite (자동 생성) |
| 시각화 | Plotly |
| 데이터 처리 | Pandas |

## 모듈 구성

| 메뉴 | 기능 |
|------|------|
| 📦 구매 발주 관리 | PO 생성 · 조회 · 상태 변경 |
| 📊 재고 현황 대시보드 | KPI 카드 · 안전재고 경고 · 입출고 추이 |
| 🏢 협력사 관리 | 협력사 등록 · 검색 · 등급 필터 |
| 💰 원가 분석 리포트 | 월별 구매금액 · 협력사 비중 · 단가 변동률 |
| 🔄 입출고 기록 | 입고/출고 등록 · 이력 조회 · 품목별 요약 |
| ⚙️ MRP 계산기 | 순소요량 계산 · 발주 권고 · 리드타임 시각화 |

## 설치 및 실행

### 1. 의존성 설치

```bash
pip install -r erp_app/requirements.txt
```

### 2. 앱 실행

```bash
# 프로젝트 루트(erp_app 상위 폴더)에서 실행
streamlit run erp_app/app.py
```

브라우저에서 자동으로 `http://localhost:8501` 이 열립니다.

### 3. 최초 실행 시 자동 처리

- `erp_app/erp.db` SQLite 파일 자동 생성
- 6개 테이블 자동 생성
- 샘플 데이터 자동 삽입 (협력사 5개, 재고 10종, 발주 8건 등)

## 파일 구조

```
erp_app/
├── app.py                   # 메인 진입점, 사이드바 네비게이션
├── database.py              # DB 연결, DDL, 샘플 데이터
├── erp.db                   # SQLite DB (최초 실행 시 자동 생성)
├── requirements.txt
├── README.md
└── modules/
    ├── __init__.py
    ├── po_management.py     # 구매 발주 관리
    ├── inventory.py         # 재고 현황 대시보드
    ├── vendor.py            # 협력사 관리
    ├── cost_analysis.py     # 원가 분석 리포트
    ├── stock_movement.py    # 입출고 기록
    └── mrp_calculator.py   # MRP 계산기
```

## DB 테이블 구조

| 테이블 | 설명 |
|--------|------|
| `vendors` | 협력사 정보 (업체명, 등급 등) |
| `purchase_orders` | 구매 발주 (PO번호, 상태 등) |
| `inventory` | 재고 현황 (현재고, 안전재고) |
| `cost_history` | 단가 이력 (품목별 월별 구매 이력) |
| `stock_movements` | 입출고 기록 |
| `bom` | BOM (완제품별 소요 자재 정보) |

## 데이터 초기화

DB를 완전히 초기화하려면 `erp_app/erp.db` 파일을 삭제 후 앱을 재실행하세요.

```bash
# Windows
del erp_app\erp.db

# Mac/Linux
rm erp_app/erp.db
```
