import html
import re
import pandas as pd
import streamlit as st

# --------------------------------------------------------------------------
# 0. 기본 설정 (여기만 바꾸면 됩니다)
# --------------------------------------------------------------------------
APP_TITLE = "DSE _ Share Marketing Hub"
APP_SUBTITLE = "경영전략본부 공유용 웹앱 모음"

# ▼ 구글 시트를 열고 주소창의 URL 전체를 복사해서 아래 따옴표 안에 붙여넣으세요.
SHEET_LINK = "https://docs.google.com/spreadsheets/d/1Fzq8hkZAE9cyCjzu_S_HbpOyEALttLuDB2uPIkvGPZs/edit?gid=0#gid=0"


def build_csv_url(sheet_link: str) -> str:
    """시트 URL에서 ID와 gid를 뽑아 CSV 내보내기 주소를 만든다."""
    id_match = re.search(r"/d/([a-zA-Z0-9_-]+)", sheet_link)
    sheet_id = id_match.group(1) if id_match else sheet_link.strip()
    gid_match = re.search(r"gid=(\d+)", sheet_link)
    gid = gid_match.group(1) if gid_match else "0"
    return f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"


SHEET_URL = build_csv_url(SHEET_LINK)

st.set_page_config(layout="wide", page_title=APP_TITLE, page_icon="🔥")

# --------------------------------------------------------------------------
# 1. 디자인
# --------------------------------------------------------------------------
st.markdown("""
<style>
    body { font-family: 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif; color: #333; }

    .main-title {
        font-size: 28px; font-weight: 800; margin-bottom: 4px;
        color: #2c3e50; display: flex; align-items: center; gap: 10px;
    }
    .sub-title { font-size: 14px; color: #6b7280; margin-bottom: 24px; }

    .section-header {
        font-size: 18px; font-weight: 700; color: #1e40af;
        margin-top: 40px; margin-bottom: 10px;
        display: flex; align-items: center; gap: 8px;
    }
    .divider-top { border-top: 2px solid #1e40af; margin-bottom: 0; }

    .list-header {
        display: flex; justify-content: space-between; align-items: center;
        padding: 10px 10px; background-color: #f8f9fa;
        border-bottom: 2px solid #e9ecef;
        font-weight: 700; color: #555; font-size: 14px;
    }
    .list-row {
        display: flex; justify-content: space-between; align-items: center;
        padding: 15px 10px; border-bottom: 1px solid #e5e7eb;
    }
    .list-row:hover { background-color: #fdfdfd; }

    .content-area { flex: 3; font-size: 15px; }
    .content-title { font-weight: 700; margin-right: 8px; }
    .content-desc { color: #555; font-size: 14px; }

    .star-rating { flex: 0.5; text-align: center; font-size: 14px; letter-spacing: 2px; color: #f59e0b; }
    .link-area { flex: 0.5; text-align: center; }

    .link-btn {
        display: inline-block; padding: 6px 20px;
        border: 1px solid #d1d5db; border-radius: 6px;
        background-color: white; text-decoration: none; color: #555;
        font-size: 13px; transition: background-color 0.2s;
    }
    .link-btn:hover { background-color: #f3f4f6; }
    .no-link { color: #bbb; font-size: 13px; }

    .folder-icon { color: #fbbf24; }
    .alert-box {
        padding: 10px; background-color: #fff3cd; color: #856404;
        border: 1px solid #ffeeba; border-radius: 5px;
        margin-bottom: 20px; font-size: 14px;
    }
    .footer-note { margin-top: 30px; font-size: 12px; color: #9ca3af; text-align: right; }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------------------------------
# 2. 데이터 로드 및 정리 (1분마다 시트 변경사항 자동 반영)
# --------------------------------------------------------------------------
BACKUP_DATA = pd.DataFrame([
    {"구분": "Key Support", "내용": "샘플 데이터", "기능": "스프레드시트 연결 필요",
     "링크": "#", "활용도": "★★★"}
])


@st.cache_data(ttl=60, show_spinner=False)
def get_data():
    try:
        raw = pd.read_csv(SHEET_URL, header=None, dtype=str).fillna("")

        # '구분'과 '내용'이 같이 들어있는 줄을 헤더로 인식
        header_idx = -1
        for i, row in raw.iterrows():
            cells = [str(v).strip() for v in row]
            if "구분" in cells and "내용" in cells:
                header_idx = i
                break

        if header_idx == -1:
            return BACKUP_DATA, "⚠️ 스프레드시트 형식이 맞지 않습니다. ('구분', '내용' 헤더 없음)"

        df = raw.iloc[header_idx + 1:].copy()
        df.columns = [str(c).strip() for c in raw.iloc[header_idx]]

        # 이름 없는 열(예: 표시용 'O' 열) 제거
        df = df.loc[:, [c for c in df.columns if c]]
        df = df.loc[:, ~df.columns.duplicated()]

        # 문자열 공백 정리
        for col in df.columns:
            df[col] = df[col].astype(str).str.strip()

        # 병합 셀 대응: 구분이 비어 있으면 위쪽 값으로 채움
        if "구분" in df.columns:
            df["구분"] = df["구분"].replace("", pd.NA).ffill()

        # 헤더 반복행/빈 행 제거
        trash_words = ["상세분류", "구분", "내용", "기능", "활용도", "링크"]
        df = df[~df["내용"].isin(trash_words)]
        df = df[df["내용"] != ""]
        df = df.dropna(subset=["구분"]).reset_index(drop=True)

        if df.empty:
            return BACKUP_DATA, "⚠️ 표시할 데이터가 없습니다."

        return df, None

    except Exception as e:
        msg = str(e)
        if "404" in msg:
            hint = "시트 주소(ID)가 올바른지 확인해주세요. 구글 시트 주소창의 URL 전체를 SHEET_LINK에 붙여넣으세요."
        elif "401" in msg or "403" in msg:
            hint = "공유 설정을 '링크가 있는 모든 사용자 - 뷰어'로 바꿔주세요."
        else:
            hint = "시트 주소와 공유 설정을 확인해주세요."
        return BACKUP_DATA, f"⚠️ 시트를 불러오지 못했습니다. {hint} ({msg})"


def make_stars(value):
    """★ 문자열이든 숫자든 별점으로 변환"""
    value = str(value).strip()
    if not value:
        return "☆☆☆☆☆"
    if "★" in value:
        return value
    try:
        n = max(0, min(5, int(float(value))))
        return "★" * n if n > 0 else "☆☆☆☆☆"
    except ValueError:
        return "☆☆☆☆☆"


def make_link_html(link):
    link = str(link).strip()
    if link.lower().startswith(("http://", "https://")):
        safe = html.escape(link, quote=True)
        return f'<a href="{safe}" target="_blank" rel="noopener noreferrer" class="link-btn">Link 🔗</a>'
    return '<span class="no-link">-</span>'


# --------------------------------------------------------------------------
# 3. 화면 그리기
# --------------------------------------------------------------------------
st.markdown(f'<div class="main-title">🔥 {html.escape(APP_TITLE)}</div>', unsafe_allow_html=True)
st.markdown(f'<div class="sub-title">{html.escape(APP_SUBTITLE)}</div>', unsafe_allow_html=True)

df, alert_msg = get_data()

if alert_msg:
    st.markdown(f'<div class="alert-box">{html.escape(alert_msg)}</div>', unsafe_allow_html=True)

# 검색창
keyword = st.text_input("🔍 검색", placeholder="앱 이름이나 기능으로 검색 (예: 판매량, 기온, 배관)")
if keyword.strip():
    kw = keyword.strip().lower()
    mask = df["내용"].str.lower().str.contains(kw, regex=False)
    if "기능" in df.columns:
        mask |= df["기능"].str.lower().str.contains(kw, regex=False)
    df = df[mask]

if df.empty:
    st.info("검색 결과가 없습니다.")
else:
    for category in df["구분"].unique():
        section_data = df[df["구분"] == category]

        # 섹션 헤더 + 컬럼 헤더
        header_html = (
            f'<div class="section-header"><span class="folder-icon">📂</span> {html.escape(str(category))}</div>'
            '<div class="divider-top"></div>'
            '<div class="list-header">'
            '<div class="content-area" style="padding-left: 5px;">업무 내용</div>'
            '<div class="star-rating" style="color:#555;">활용도</div>'
            '<div class="link-area">링크</div>'
            '</div>'
        )

        # 데이터 행 (들여쓰기/빈 줄 없이 만들어야 마크다운이 코드블록으로 오해하지 않음)
        rows_html = ""
        for _, row in section_data.iterrows():
            title = html.escape(row.get("내용", ""))
            desc = html.escape(row.get("기능", ""))
            stars = make_stars(row.get("활용도", ""))
            link_html = make_link_html(row.get("링크", ""))

            rows_html += (
                '<div class="list-row">'
                '<div class="content-area">'
                f'<span class="content-title">{title}</span>'
                f'<span class="content-desc">{desc}</span>'
                '</div>'
                f'<div class="star-rating">{html.escape(stars)}</div>'
                f'<div class="link-area">{link_html}</div>'
                '</div>'
            )

        st.markdown(header_html + rows_html, unsafe_allow_html=True)

st.markdown(
    '<div class="footer-note">시트 내용은 1분마다 자동 반영됩니다.</div>',
    unsafe_allow_html=True,
)
