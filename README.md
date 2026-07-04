# 아파트 업무일지

관리사무소 일일 업무와 세대방문 기록을 관리하는 Python 웹 애플리케이션입니다.

## 주요 기능

- **금일 아파트 공용업무일지**: 공용업무, 직원 교육사항, 관리소장 지시사항 기록
- **세대방문일지**: 동/호별 방문 내용 등록
- **세대별 조회**: 세대 단위 방문 이력 확인 및 조건 검색
- **대시보드**: 오늘의 업무 현황 한눈에 보기
- **엑셀보내기**: 공용업무일지, 세대방문일지, 일일 통합 엑셀 다운로드
- **인쇄용 보고서**: HTML 보고서 생성 후 브라우저 인쇄 (Ctrl+P)
- **직원 계정 관리**: 관리소장/관리직원 로그인, 계정 생성 및 권한 관리

## 최초 로그인

- 아이디: `admin`
- 비밀번호: `admin123`
- 로그인 후 **계정 관리** 메뉴에서 비밀번호를 변경하세요.

## 설치 및 실행

```bash
cd apartment-work-log
pip install -r requirements.txt
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 로 접속합니다.

## 데이터 저장

- SQLite 데이터베이스: `data/apartment_log.db`
- 별도 서버 없이 로컬 PC에서 동작합니다.

## 프로젝트 구조

```
apartment-work-log/
├── app.py          # Streamlit 웹 UI
├── database.py     # DB 저장/조회 로직
├── requirements.txt
├── data/           # DB 파일 (자동 생성)
└── README.md
```
