"""Centralized colors, typography and native-navigation styling."""
import streamlit as st

COLORS = {
    'background': '#0B1220', 'sidebar': '#101B30', 'card': '#192842',
    'border': '#355073', 'primary': '#2563EB', 'text': '#F8FAFC',
    'muted': '#B9C7DD', 'green': '#22C55E', 'yellow': '#F59E0B',
    'red': '#EF4444',
}


def apply_theme():
    st.markdown('''<style>
    [data-testid="stAppViewContainer"]{background:#0B1220;color:#F8FAFC}
    [data-testid="stSidebar"]{background:#101B30;border-right:1px solid #355073}
    [data-testid="stSidebarNav"]{padding-top:.45rem}
    [data-testid="stSidebarNav"] a{border-radius:10px;margin:3px 7px;transition:background .15s ease}
    [data-testid="stSidebarNav"] a[aria-current="page"]{background:#1D4ED8!important;color:white!important;font-weight:700}
    [data-testid="stSidebarNav"] a:hover{background:#1C3555}
    .block-container{max-width:1240px;padding-top:1.6rem;padding-bottom:3rem}
    .t121-hero{background:linear-gradient(115deg,#203B63,#14233C);border:1px solid #355073;
       border-radius:16px;padding:22px 27px;margin-bottom:20px}
    .t121-hero h1{font-size:2rem;line-height:1.2;color:#F8FAFC;margin:0}
    .t121-hero p{color:#B9C7DD;margin:9px 0 0}
    div[data-testid="stVerticalBlockBorderWrapper"] > div{border-color:#355073}
    div[data-testid="stMetric"]{padding:0}
    .t122-card{height:100%;background:#192842;border:1px solid #355073;border-radius:14px;
       padding:18px 16px;min-height:128px}
    .t122-label{font-size:.82rem;color:#B9C7DD;margin-bottom:14px}
    .t122-value{font-size:clamp(1.05rem,1.65vw,1.6rem);font-weight:800;line-height:1.25;
       overflow-wrap:anywhere;color:#F8FAFC}
    .t122-sub{font-size:.75rem;color:#B9C7DD;margin-top:10px}
    .t122-green .t122-value{color:#4ADE80}
    .t122-yellow .t122-value{color:#FBBF24}
    .t122-red .t122-value{color:#FB7185}
    .t122-blue .t122-value{color:#93C5FD}
    @media(max-width:640px){.t121-hero{padding:16px}.t121-hero h1{font-size:1.5rem}}
    </style>''', unsafe_allow_html=True)


def sidebar_brand():
    with st.sidebar:
        st.markdown('### :material/account_balance: AI Credit')
        st.caption('Decisioning Copilot | MVP local')
        st.divider()
        st.caption(':material/verified_user: Uso demonstrativo')
