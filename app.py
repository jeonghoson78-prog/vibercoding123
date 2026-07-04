"""아파트 업무일지 - Streamlit 웹 애플리케이션"""

from datetime import date

import pandas as pd
import streamlit as st

import auth
import database as db
import export

st.set_page_config(
    page_title="아파트 업무일지",
    page_icon="🏢",
    layout="wide",
)

db.init_db()
auth.ensure_default_admin()

VISIT_TYPES = [
    "민원접수",
    "점검방문",
    "안내/공지",
    "수리확인",
    "기타",
]

MENU_ITEMS = [
    "대시보드",
    "공용업무일지",
    "세대방문 등록",
    "세대별 조회",
    "보고서/엑셀",
    "계정 관리",
]


def format_household(dong: str, ho: str) -> str:
    return f"{dong}동 {ho}호"


def current_user() -> dict | None:
    return st.session_state.get("user")


def require_login() -> dict:
    user = current_user()
    if not user:
        page_login()
        st.stop()
    return user


def page_login():
    st.title("🏢 아파트 업무일지")
    st.subheader("로그인")

    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        with st.form("login_form"):
            username = st.text_input("아이디")
            password = st.text_input("비밀번호", type="password")
            submitted = st.form_submit_button("로그인", type="primary", width="stretch")
            if submitted:
                user = auth.authenticate(username, password)
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("아이디 또는 비밀번호가 올바르지 않습니다.")

        st.caption("최초 관리자 계정: admin / admin123")
        st.caption("로그인 후 반드시 비밀번호를 변경하세요.")


def page_daily_log(user: dict):
    st.header("📋 금일 아파트 공용업무일지")

    col1, col2 = st.columns([1, 3])
    with col1:
        log_date = st.date_input("작성일", value=date.today(), key="daily_date")
    with col2:
        writer = st.text_input("작성자", value=user["display_name"])

    existing = db.get_daily_log(log_date)
    if existing:
        st.info(f"{log_date.strftime('%Y년 %m월 %d일')} 일지가 이미 있습니다. 수정 후 저장하면 덮어씁니다.")

    common_work = st.text_area(
        "금일 공용업무 내용",
        value=existing["common_work"] if existing else "",
        height=150,
        placeholder="예: 지하주차장 청소, 승강기 점검, 화단 정리 등",
    )
    staff_education = st.text_area(
        "직원 교육사항",
        value=existing["staff_education"] if existing else "",
        height=120,
        placeholder="예: 소방안전 교육, 민원응대 매뉴얼 교육 등",
    )
    director_instructions = st.text_area(
        "관리소장 지시사항",
        value=existing["director_instructions"] if existing else "",
        height=120,
        placeholder="예: 이번 주 집중 점검 항목, 주의사항 등",
    )

    if st.button("💾 일지 저장", type="primary", width="stretch"):
        if not common_work.strip() and not staff_education.strip() and not director_instructions.strip():
            st.warning("최소 한 항목 이상 입력해 주세요.")
        else:
            db.save_daily_log(
                log_date=log_date,
                common_work=common_work,
                staff_education=staff_education,
                director_instructions=director_instructions,
                writer=writer,
                created_by_id=user["id"],
            )
            st.success(f"{log_date.strftime('%Y-%m-%d')} 업무일지가 저장되었습니다.")

    st.divider()
    st.subheader("최근 업무일지 목록")
    logs = db.list_daily_logs(limit=20)
    if logs:
        for log in logs:
            with st.expander(f"📅 {log['log_date']}  |  작성자: {log.get('writer') or '-'}", expanded=False):
                st.markdown("**공용업무**")
                st.write(log["common_work"] or "(없음)")
                st.markdown("**직원 교육사항**")
                st.write(log["staff_education"] or "(없음)")
                st.markdown("**관리소장 지시사항**")
                st.write(log["director_instructions"] or "(없음)")
    else:
        st.caption("저장된 업무일지가 없습니다.")


def page_household_visit(user: dict):
    st.header("🚪 세대방문일지 등록")

    col1, col2, col3 = st.columns(3)
    with col1:
        dong = st.text_input("동", placeholder="예: 101")
    with col2:
        ho = st.text_input("호", placeholder="예: 1201")
    with col3:
        visit_date = st.date_input("방문일", value=date.today())

    col4, col5 = st.columns(2)
    with col4:
        visit_type = st.selectbox("방문 유형", VISIT_TYPES)
    with col5:
        visitor_name = st.text_input("방문자", value=user["display_name"])

    content = st.text_area(
        "방문 내용",
        height=150,
        placeholder="민원 내용, 처리 결과, 안내 사항 등을 기록하세요.",
    )
    notes = st.text_area("비고", height=80, placeholder="추가 메모 (선택)")

    if st.button("✅ 방문 기록 저장", type="primary", width="stretch"):
        if not dong.strip() or not ho.strip():
            st.error("동과 호를 입력해 주세요.")
        elif not content.strip():
            st.error("방문 내용을 입력해 주세요.")
        else:
            db.add_household_visit(
                dong=dong,
                ho=ho,
                visit_date=visit_date,
                visit_type=visit_type,
                content=content,
                visitor_name=visitor_name,
                notes=notes,
                created_by_id=user["id"],
            )
            st.success(f"{format_household(dong, ho)} 방문 기록이 저장되었습니다.")

    st.divider()
    st.subheader(f"📅 {visit_date.strftime('%Y-%m-%d')} 당일 방문 목록")
    today_visits = db.get_visits_by_date(visit_date)
    if today_visits:
        df = pd.DataFrame(today_visits)
        display_cols = ["dong", "ho", "visit_type", "content", "visitor_name", "notes"]
        st.dataframe(
            df[display_cols].rename(columns={
                "dong": "동", "ho": "호", "visit_type": "유형",
                "content": "내용", "visitor_name": "방문자", "notes": "비고",
            }),
            width="stretch",
            hide_index=True,
        )
    else:
        st.caption("해당 날짜의 방문 기록이 없습니다.")


def page_household_lookup():
    st.header("🔍 세대별 방문 기록 조회")

    tab1, tab2 = st.tabs(["세대별 조회", "통합 검색"])

    with tab1:
        households = db.list_all_households()
        col1, col2 = st.columns(2)
        with col1:
            dong_input = st.text_input("조회할 동", key="lookup_dong", placeholder="예: 101")
        with col2:
            ho_input = st.text_input("조회할 호", key="lookup_ho", placeholder="예: 1201")

        if households:
            st.subheader("등록된 세대 목록")
            hh_df = pd.DataFrame(households)
            hh_df["세대"] = hh_df.apply(lambda r: format_household(r["dong"], r["ho"]), axis=1)
            st.dataframe(
                hh_df[["세대", "visit_count", "last_visit"]].rename(columns={
                    "visit_count": "방문 횟수", "last_visit": "최근 방문일",
                }),
                width="stretch",
                hide_index=True,
            )

        if dong_input.strip() and ho_input.strip():
            visits = db.get_visits_by_household(dong_input, ho_input)
            st.subheader(f"🏠 {format_household(dong_input, ho_input)} 방문 이력 ({len(visits)}건)")
            if visits:
                for v in visits:
                    with st.expander(
                        f"📅 {v['visit_date']} | {v['visit_type']} | {v['visitor_name'] or '-'}",
                        expanded=False,
                    ):
                        st.markdown("**방문 내용**")
                        st.write(v["content"])
                        if v["notes"]:
                            st.markdown("**비고**")
                            st.write(v["notes"])
                        st.caption(f"등록: {v['created_at']}")
            else:
                st.info("해당 세대의 방문 기록이 없습니다.")

    with tab2:
        st.subheader("조건 검색")
        c1, c2 = st.columns(2)
        with c1:
            s_dong = st.text_input("동 (선택)", key="search_dong")
        with c2:
            s_ho = st.text_input("호 (선택)", key="search_ho")

        use_start = st.checkbox("시작일 지정", key="use_start")
        s_start = st.date_input("시작일", value=date.today(), key="search_start", disabled=not use_start)
        use_end = st.checkbox("종료일 지정", key="use_end")
        s_end = st.date_input("종료일", value=date.today(), key="search_end", disabled=not use_end)

        results = db.search_visits(
            dong=s_dong,
            ho=s_ho,
            start_date=s_start if use_start else None,
            end_date=s_end if use_end else None,
        )

        st.caption(f"검색 결과: {len(results)}건")
        if results:
            rdf = pd.DataFrame(results)
            rdf["세대"] = rdf.apply(lambda r: format_household(r["dong"], r["ho"]), axis=1)
            st.dataframe(
                rdf[["visit_date", "세대", "visit_type", "content", "visitor_name", "notes"]].rename(columns={
                    "visit_date": "방문일", "visit_type": "유형",
                    "content": "내용", "visitor_name": "방문자", "notes": "비고",
                }),
                width="stretch",
                hide_index=True,
            )


def page_reports():
    st.header("📊 보고서 / 엑셀보내기")

    tab1, tab2, tab3 = st.tabs(["일일 보고서", "엑셀보내기", "세대별 보고서"])

    with tab1:
        st.subheader("인쇄용 일일 업무일지")
        report_date = st.date_input("보고서 날짜", value=date.today(), key="report_date")
        daily = db.get_daily_log(report_date)
        visits = db.get_visits_by_date(report_date)

        if not daily and not visits:
            st.warning("해당 날짜에 데이터가 없습니다.")
        else:
            st.markdown(f"**{report_date.strftime('%Y년 %m월 %d일')}** — "
                        f"공용업무일지 {'있음' if daily else '없음'}, "
                        f"세대방문 {len(visits)}건")

            html_content = export.generate_daily_report_html(report_date)
            st.download_button(
                "📄 인쇄용 HTML 보고서 다운로드",
                data=html_content.encode("utf-8"),
                file_name=f"업무일지_{report_date.isoformat()}.html",
                mime="text/html",
                type="primary",
                width="stretch",
            )
            st.caption("다운로드한 HTML 파일을 브라우저로 열고 Ctrl+P 로 인쇄하세요.")

            with st.expander("미리보기", expanded=False):
                st.html(html_content)

    with tab2:
        st.subheader("엑셀 파일보내기")

        col1, col2 = st.columns(2)
        with col1:
            excel_start = st.date_input("시작일", value=date.today().replace(day=1), key="excel_start")
        with col2:
            excel_end = st.date_input("종료일", value=date.today(), key="excel_end")

        c1, c2, c3 = st.columns(3)

        with c1:
            daily_bytes = export.export_daily_logs_excel(excel_start, excel_end)
            st.download_button(
                "📗 공용업무일지 엑셀",
                data=daily_bytes,
                file_name=f"공용업무일지_{excel_start}_{excel_end}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )

        with c2:
            visit_bytes = export.export_visits_excel(excel_start, excel_end)
            st.download_button(
                "📘 세대방문일지 엑셀",
                data=visit_bytes,
                file_name=f"세대방문일지_{excel_start}_{excel_end}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )

        with c3:
            combined_date = st.date_input("통합 날짜", value=date.today(), key="combined_date")
            combined_bytes = export.export_combined_excel(combined_date)
            st.download_button(
                "📙 일일 통합 엑셀",
                data=combined_bytes,
                file_name=f"일일통합_{combined_date.isoformat()}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )

    with tab3:
        st.subheader("세대별 인쇄용 보고서")
        col1, col2 = st.columns(2)
        with col1:
            rpt_dong = st.text_input("동", key="rpt_dong", placeholder="예: 101")
        with col2:
            rpt_ho = st.text_input("호", key="rpt_ho", placeholder="예: 1201")

        if rpt_dong.strip() and rpt_ho.strip():
            visits = db.get_visits_by_household(rpt_dong, rpt_ho)
            st.caption(f"{format_household(rpt_dong, rpt_ho)} — {len(visits)}건")

            html_content = export.generate_household_report_html(rpt_dong, rpt_ho)
            st.download_button(
                "📄 세대방문 이력 보고서 다운로드",
                data=html_content.encode("utf-8"),
                file_name=f"세대방문_{rpt_dong}동_{rpt_ho}호.html",
                mime="text/html",
                width="stretch",
            )

            excel_bytes = export.export_visits_excel(dong=rpt_dong, ho=rpt_ho)
            st.download_button(
                "📗 세대방문 엑셀 다운로드",
                data=excel_bytes,
                file_name=f"세대방문_{rpt_dong}동_{rpt_ho}호.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch",
            )


def page_account_management(user: dict):
    st.header("👤 계정 관리")

    tab1, tab2 = st.tabs(["내 비밀번호 변경", "직원 계정 관리"])

    with tab1:
        with st.form("change_pw"):
            old_pw = st.text_input("현재 비밀번호", type="password")
            new_pw = st.text_input("새 비밀번호", type="password")
            new_pw2 = st.text_input("새 비밀번호 확인", type="password")
            if st.form_submit_button("비밀번호 변경", type="primary"):
                if new_pw != new_pw2:
                    st.error("새 비밀번호가 일치하지 않습니다.")
                else:
                    ok, msg = auth.change_password(user["id"], old_pw, new_pw)
                    st.success(msg) if ok else st.error(msg)

    with tab2:
        if not auth.is_admin(user):
            st.warning("관리소장(관리자)만 직원 계정을 관리할 수 있습니다.")
            return

        st.subheader("신규 직원 등록")
        with st.form("create_user"):
            c1, c2 = st.columns(2)
            with c1:
                new_username = st.text_input("아이디")
                new_display = st.text_input("이름")
            with c2:
                new_password = st.text_input("비밀번호", type="password")
                new_role = st.selectbox(
                    "역할",
                    [auth.ROLE_STAFF, auth.ROLE_ADMIN],
                    format_func=lambda r: auth.ROLE_LABELS[r],
                )
            if st.form_submit_button("계정 생성", type="primary"):
                ok, msg = auth.create_user(new_username, new_password, new_display, new_role)
                st.success(msg) if ok else st.error(msg)

        st.divider()
        st.subheader("등록된 계정 목록")
        users = auth.list_users()
        for u in users:
            role_label = auth.ROLE_LABELS.get(u["role"], u["role"])
            status = "활성" if u["is_active"] else "비활성"
            with st.expander(f"{u['display_name']} ({u['username']}) — {role_label} / {status}"):
                with st.form(f"edit_user_{u['id']}"):
                    edit_name = st.text_input("이름", value=u["display_name"])
                    edit_role = st.selectbox(
                        "역할",
                        [auth.ROLE_STAFF, auth.ROLE_ADMIN],
                        index=0 if u["role"] == auth.ROLE_STAFF else 1,
                        format_func=lambda r: auth.ROLE_LABELS[r],
                        key=f"role_{u['id']}",
                    )
                    edit_active = st.checkbox("활성", value=bool(u["is_active"]))
                    reset_pw = st.text_input("새 비밀번호 (변경 시만 입력)", type="password", key=f"pw_{u['id']}")
                    if st.form_submit_button("저장"):
                        ok, msg = auth.update_user(u["id"], edit_name, edit_role, edit_active, reset_pw)
                        st.success(msg) if ok else st.error(msg)
                        st.rerun()


def page_dashboard(user: dict):
    st.header("🏢 아파트 업무일지")
    st.markdown(f"**{user['display_name']}** ({auth.ROLE_LABELS.get(user['role'], '')}) 님, 환영합니다.")

    today = date.today()
    today_log = db.get_daily_log(today)
    today_visits = db.get_visits_by_date(today)
    all_households = db.list_all_households()

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("오늘 방문 세대", len(today_visits))
    with c2:
        st.metric("등록 세대 수", len(all_households))
    with c3:
        st.metric("오늘 일지 작성", "완료" if today_log else "미작성")

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("📋 오늘의 업무일지")
        if today_log:
            st.markdown("**공용업무**")
            st.write(today_log["common_work"] or "(없음)")
            st.markdown("**직원 교육사항**")
            st.write(today_log["staff_education"] or "(없음)")
            st.markdown("**관리소장 지시사항**")
            st.write(today_log["director_instructions"] or "(없음)")
        else:
            st.info("오늘 업무일지가 아직 작성되지 않았습니다.")

    with col_right:
        st.subheader("🚪 오늘의 세대방문")
        if today_visits:
            for v in today_visits[:5]:
                st.markdown(
                    f"**{format_household(v['dong'], v['ho'])}** — "
                    f"{v['visit_type']}: {v['content'][:50]}{'...' if len(v['content']) > 50 else ''}"
                )
            if len(today_visits) > 5:
                st.caption(f"외 {len(today_visits) - 5}건 더 있음")
        else:
            st.info("오늘 방문 기록이 없습니다.")


def main():
    user = require_login()

    st.sidebar.title("🏢 아파트 업무일지")
    st.sidebar.markdown(f"**{user['display_name']}**")
    st.sidebar.caption(auth.ROLE_LABELS.get(user["role"], ""))
    st.sidebar.markdown("---")

    menu_items = MENU_ITEMS.copy()
    if not auth.is_admin(user):
        menu_items = [m for m in menu_items if m != "계정 관리"]
        menu_items.append("내 계정")

    menu = st.sidebar.radio("메뉴", menu_items, label_visibility="collapsed")
    st.sidebar.markdown("---")

    if st.sidebar.button("로그아웃", width="stretch"):
        st.session_state.user = None
        st.rerun()

    st.sidebar.caption("데이터는 로컬 SQLite DB에 저장됩니다.")

    pages = {
        "대시보드": lambda: page_dashboard(user),
        "공용업무일지": lambda: page_daily_log(user),
        "세대방문 등록": lambda: page_household_visit(user),
        "세대별 조회": page_household_lookup,
        "보고서/엑셀": page_reports,
        "계정 관리": lambda: page_account_management(user),
        "내 계정": lambda: page_account_management(user),
    }
    pages[menu]()


if __name__ == "__main__":
    main()
