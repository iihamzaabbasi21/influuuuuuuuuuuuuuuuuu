import io
import random
import sqlite3
import hashlib
from datetime import datetime, timedelta

import altair as alt
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from fpdf import FPDF
from PIL import Image, ImageDraw
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics.pairwise import cosine_similarity


PRIMARY_HEX = "#7A3FFF"
SECONDARY_HEX = "#C77DFF"


# -------------------- Utility & State Helpers -------------------- #
def init_session_state():
    if "users" not in st.session_state:
        st.session_state.users = {
            "creators": [
                {
                    "name": "Sana Khan",
                    "cnic": "35202-1234567-1",
                    "email": "sana@influencepay.com",
                    "phone": "0300-1234567",
                    "role": "Creator",
                    "verified": True,
                }
            ],
            "brands": [
                {
                    "name": "Ahmed Foods",
                    "cnic": "42101-7654321-2",
                    "email": "brand@ahmedfoods.pk",
                    "phone": "042-1234567",
                    "role": "Brand",
                    "verified": True,
                }
            ],
            "admins": [
                {
                    "name": "Admin Ali",
                    "cnic": "61101-0000000-3",
                    "email": "admin@influencepay.com",
                    "phone": "051-1234567",
                    "role": "Admin",
                    "verified": True,
                }
            ],
        }

    if "invoices" not in st.session_state:
        st.session_state.invoices = []

    if "escrow" not in st.session_state:
        st.session_state.escrow = {
            "balance": 5000.0,
            "ledger": [],
            "deliverables": [],
        }

    if "payouts" not in st.session_state:
        st.session_state.payouts = []

    if "rice_entries" not in st.session_state:
        st.session_state.rice_entries = []

    if "metrics" not in st.session_state:
        st.session_state.metrics = {
            "Acquisition": 1200,
            "Activation": 780,
            "Retention": 65,
            "Referral": 120,
            "Revenue": 43000,
        }

    if "ml_models" not in st.session_state:
        st.session_state.ml_models = train_models()

    if "auth_accounts" not in st.session_state:
        st.session_state.auth_accounts = [
            {
                "name": "Sana Khan",
                "email": "sana@influencepay.com",
                "role": "Creator",
                "password": "creator123",
            },
            {
                "name": "Ahmed Foods",
                "email": "brand@ahmedfoods.pk",
                "role": "Brand",
                "password": "brand123",
            },
        ]

    if "auth_activity" not in st.session_state:
        st.session_state.auth_activity = []

    if "db" not in st.session_state:
        conn = sqlite3.connect(":memory:", check_same_thread=False)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                actor TEXT,
                action TEXT,
                timestamp TEXT
            )
            """
        )
        st.session_state.db = conn

    if "blockchain" not in st.session_state:
        st.session_state.blockchain = [create_genesis_block()]


def log_action(actor: str, action: str):
    conn = st.session_state.db
    conn.execute(
        "INSERT INTO audit_log (actor, action, timestamp) VALUES (?, ?, ?)",
        (actor, action, datetime.utcnow().isoformat()),
    )
    conn.commit()


def inject_css():
    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    :root {{
        --primary: {PRIMARY_HEX};
        --primary-dark: #5B1CE6;
        --secondary: #F3EEFF;
        --accent: #E9DEFF;
        --charcoal: #140D2A;
    }}
    .stApp {{
        background: radial-gradient(circle at top, rgba(122,63,255,0.08), transparent 45%), #FBF9FF;
        color: var(--charcoal);
        font-family: 'Inter', sans-serif;
    }}
    .main, .block-container {{
        padding-top: 1rem;
    }}
    .glass-card {{
        background: rgba(255,255,255,0.9);
        border-radius: 22px;
        border: 1px solid rgba(122,63,255,0.15);
        box-shadow: 0 25px 45px rgba(48,16,128,0.15);
        padding: 1.5rem;
        backdrop-filter: blur(14px);
    }}
    .metric-chip {{
        border-radius: 16px;
        padding: 1rem 1.2rem;
        background: linear-gradient(135deg, #B589FF, {PRIMARY_HEX});
        color: white;
        box-shadow: inset 0 0 8px rgba(255,255,255,0.3);
        text-align: center;
    }}
    .metric-chip h3 {{
        margin: 0;
        font-size: 0.9rem;
        letter-spacing: 0.08em;
    }}
    .metric-chip h2 {{
        margin: 0.4rem 0 0;
        font-size: 1.6rem;
    }}
    .premium-button button {{
        background: linear-gradient(120deg, {PRIMARY_HEX} 0%, {SECONDARY_HEX} 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 999px !important;
        padding: 0.7rem 1.6rem !important;
        font-weight: 600 !important;
        box-shadow: 0 18px 40px rgba(122,63,255,0.28) !important;
    }}
    .premium-button button:hover {{
        filter: brightness(1.08);
    }}
    .orange-divider {{
        height: 3px;
        background: linear-gradient(90deg, transparent, {PRIMARY_HEX}, transparent);
        margin: 2rem 0 1.2rem;
        border-radius: 999px;
    }}
    .timeline-badge {{
        padding: 0.35rem 0.9rem;
        border-radius: 999px;
        border: 1px solid rgba(122,63,255,0.35);
        background: rgba(122,63,255,0.06);
        font-size: 0.8rem;
        font-weight: 600;
        color: var(--primary);
        display: inline-block;
    }}
    section h2, section h3 {{
        background: linear-gradient(90deg,{PRIMARY_HEX},{SECONDARY_HEX});
        -webkit-background-clip: text;
        color: transparent;
        font-weight: 700;
    }}
    .stSidebar {{
        background: linear-gradient(160deg, {PRIMARY_HEX} 0%, {SECONDARY_HEX} 45%, #FFFFFF 100%) !important;
        color: #f5f0ff !important;
    }}
    .sidebar-brand {{
        border-radius: 20px;
        padding: 1.2rem;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(233,222,255,0.35);
        box-shadow: 0 25px 40px rgba(28,0,77,0.35);
        text-transform: uppercase;
        letter-spacing: 0.3em;
        font-weight: 700;
        text-align: center;
        margin-bottom: 1.2rem;
        color: #F2EAFF;
    }}
    .sidebar-brand span {{
        display: block;
        font-size: 0.7rem;
        letter-spacing: 0.35em;
        opacity: 0.8;
        margin-top: 0.4rem;
    }}
    .sidebar-highlight {{
        border-radius: 18px;
        padding: 1rem;
        border: 1px solid rgba(233,222,255,0.4);
        background: rgba(255,255,255,0.18);
        color: #F0E9FF;
        margin-bottom: 1.2rem;
        font-size: 0.85rem;
        box-shadow: 0 20px 35px rgba(28,0,77,0.25);
    }}
    .stTabs [data-baseweb="tab-list"] {{
        gap: 0.5rem;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 999px;
        padding: 0.6rem 1.2rem;
        background: rgba(122,63,255,0.08);
        color: var(--charcoal);
        font-weight: 600;
    }}
    .stTabs [data-baseweb="tab"]:hover {{
        background: rgba(122,63,255,0.15);
    }}
    .stTabs [aria-selected="true"] {{
        background: linear-gradient(120deg,{PRIMARY_HEX},{SECONDARY_HEX}) !important;
        color: white !important;
    }}
    .stSelectbox div[data-baseweb="select"] > div:first-child,
    .stMultiSelect div[data-baseweb="select"] > div:first-child {{
        background: #FFFFFF !important;
        color: var(--charcoal) !important;
        border-radius: 16px !important;
        border: 1px solid rgba(122,63,255,0.25) !important;
        box-shadow: inset 0 1px 3px rgba(20,13,42,0.05);
    }}
    .stTextInput input,
    .stTextArea textarea,
    .stNumberInput input,
    .stPassword input,
    .stDateInput input {{
        background: #FFFFFF !important;
        color: var(--charcoal) !important;
        border-radius: 14px !important;
        border: 1px solid rgba(122,63,255,0.25) !important;
        box-shadow: inset 0 1px 3px rgba(20,13,42,0.05);
    }}
    .stFileUploader > div {{
        background: rgba(255,255,255,0.9) !important;
        border-radius: 18px !important;
        border: 1px dashed rgba(122,63,255,0.35) !important;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def make_orange_wave(width=640, height=140):
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    for i in range(height):
        color = (
            255,
            max(122 - i // 4, 0),
            0,
        )
        draw.line([(0, i), (width, i)], fill=color)
    draw.rectangle([(0, height - 50), (width, height)], fill=(255, 255, 255))
    return img


# -------------------- Blockchain Helpers -------------------- #
def create_genesis_block():
    payload = {"sender": "Network", "receiver": "InfluencePay", "amount": 0}
    timestamp = datetime.utcnow().isoformat()
    genesis_str = f"0{timestamp}{payload}seed"
    genesis_hash = hashlib.sha256(genesis_str.encode()).hexdigest()
    return {
        "index": 0,
        "timestamp": timestamp,
        "data": payload,
        "previous_hash": "0" * 64,
        "hash": genesis_hash,
    }


def add_block(data):
    previous_block = st.session_state.blockchain[-1]
    timestamp = datetime.utcnow().isoformat()
    raw_block = f"{previous_block['index'] + 1}{timestamp}{data}{previous_block['hash']}"
    block_hash = hashlib.sha256(raw_block.encode()).hexdigest()
    block = {
        "index": previous_block["index"] + 1,
        "timestamp": timestamp,
        "data": data,
        "previous_hash": previous_block["hash"],
        "hash": block_hash,
    }
    st.session_state.blockchain.append(block)
    return block


def is_chain_valid(chain):
    for idx in range(1, len(chain)):
        prev = chain[idx - 1]
        current = chain[idx]
        recalculated = hashlib.sha256(
            f"{current['index']}{current['timestamp']}{current['data']}{current['previous_hash']}".encode()
        ).hexdigest()
        if current["previous_hash"] != prev["hash"] or current["hash"] != recalculated:
            return False
    return True


# -------------------- Machine Learning Models -------------------- #
def train_models():
    np.random.seed(42)

    # Creator Success Prediction
    creator_df = pd.DataFrame(
        {
            "followers": np.random.randint(5_000, 500_000, 250),
            "engagement": np.random.uniform(0.4, 8.5, 250),
            "avg_deal": np.random.randint(200, 6_000, 250),
        }
    )
    creator_df["label"] = np.where(
        (creator_df["followers"] > 120_000)
        & (creator_df["engagement"] > 3.5)
        & (creator_df["avg_deal"] > 2_000),
        1,
        0,
    )
    clf = RandomForestClassifier(n_estimators=160, random_state=42)
    clf.fit(creator_df[["followers", "engagement", "avg_deal"]], creator_df["label"])

    # Payment Delay Prediction
    delay_df = pd.DataFrame(
        {
            "invoice_amount": np.random.randint(1_000, 20_000, 220),
            "campaign_length": np.random.randint(7, 90, 220),
            "brand_rating": np.random.uniform(2.0, 5.0, 220),
        }
    )
    delay_df["delay_days"] = (
        delay_df["campaign_length"] * np.random.uniform(0.06, 0.2, 220)
        + np.random.normal(5, 1.8, 220)
        - delay_df["brand_rating"] * 1.2
    )
    delay_model = LinearRegression()
    delay_model.fit(delay_df[["invoice_amount", "campaign_length", "brand_rating"]], delay_df["delay_days"])

    # Brand-Creator Matchmaking
    creators_features = np.random.rand(15, 6)
    brands_features = np.random.rand(6, 6)

    # Fraud Detection
    fraud_df = pd.DataFrame(
        np.random.rand(320, 4),
        columns=["amount_ratio", "velocity", "chargebacks", "variance"],
    )
    fraud_model = IsolationForest(contamination=0.04, random_state=42)
    fraud_model.fit(fraud_df)

    # Campaign ROI prediction
    campaign_df = pd.DataFrame(
        {
            "spend": np.random.randint(50_000, 500_000, 220),
            "creators": np.random.randint(1, 12, 220),
            "duration": np.random.randint(5, 60, 220),
            "reach": np.random.randint(50_000, 2_000_000, 220),
        }
    )
    campaign_df["roi"] = (
        campaign_df["reach"] * 0.0004
        + campaign_df["duration"] * 15
        + campaign_df["creators"] * 60
        - campaign_df["spend"] * 0.15
        + np.random.normal(0, 50, 220)
    )
    roi_model = RandomForestRegressor(n_estimators=140, random_state=42)
    roi_model.fit(campaign_df.drop("roi", axis=1), campaign_df["roi"])

    # Churn Propensity (Creator retention risk)
    churn_df = pd.DataFrame(
        {
            "months_active": np.random.randint(1, 36, 260),
            "avg_payout_speed": np.random.uniform(5, 48, 260),
            "disputes": np.random.randint(0, 5, 260),
        }
    )
    churn_df["label"] = np.where(
        (churn_df["months_active"] < 6) | (churn_df["avg_payout_speed"] > 24) | (churn_df["disputes"] >= 2),
        1,
        0,
    )
    churn_model = RandomForestClassifier(n_estimators=130, random_state=42)
    churn_model.fit(churn_df.drop("label", axis=1), churn_df["label"])

    # Cashflow forecast (linear regression)
    cash_df = pd.DataFrame(
        {
            "avg_ticket": np.random.randint(5_000, 80_000, 200),
            "campaigns": np.random.randint(1, 15, 200),
            "seasonality": np.random.uniform(0.6, 1.3, 200),
        }
    )
    cash_df["forecast"] = (
        cash_df["avg_ticket"] * cash_df["campaigns"] * 0.8 * cash_df["seasonality"] + np.random.normal(0, 5000, 200)
    )
    cash_model = LinearRegression()
    cash_model.fit(cash_df.drop("forecast", axis=1), cash_df["forecast"])

    return {
        "creator_success": {"model": clf, "data": creator_df},
        "payment_delay": {"model": delay_model, "data": delay_df},
        "matchmaking": {"creators": creators_features, "brands": brands_features},
        "fraud": {"model": fraud_model, "data": fraud_df},
        "campaign_roi": {"model": roi_model, "data": campaign_df},
        "churn": {"model": churn_model, "data": churn_df},
        "cashflow": {"model": cash_model, "data": cash_df},
    }


# -------------------- PDF Helpers -------------------- #
def generate_invoice_pdf(invoice):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "InfluencePay Invoice", ln=True, align="C")

    pdf.set_font("Arial", size=12)
    for key, value in invoice.items():
        pdf.cell(0, 10, f"{key.title()}: {value}", ln=True)

    pdf_bytes = pdf.output(dest="S").encode("latin-1")
    return pdf_bytes


# -------------------- Page Implementations -------------------- #
def page_home():
    sunset_css = """
    <style>
    .sunset-hero {
        position: relative;
        padding: 3rem;
        border-radius: 32px;
        background: radial-gradient(circle at 15% 20%, rgba(122,63,255,0.9), rgba(199,125,255,0.75)), {PRIMARY_HEX};
        overflow: hidden;
        color: white;
        box-shadow: 0 50px 120px rgba(57,18,140,0.4);
    }
    .sunset-hero:after {
        content: "";
        position: absolute;
        inset: -60px;
        background: conic-gradient(from 180deg, rgba(255,255,255,0.2), transparent 40%);
        filter: blur(60px);
        animation: spin 18s linear infinite;
    }
    @keyframes spin {
        to {transform: rotate(360deg);}
    }
    .sunset-hero-content {
        position: relative;
        display: grid;
        grid-template-columns: 1.5fr 1fr;
        gap: 2rem;
        z-index: 2;
    }
    .sunset-hero h1 {
        font-size: 3.2rem;
        line-height: 1.1;
        margin-bottom: 1rem;
    }
    .sunset-chip {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.4rem 1rem;
        border-radius: 999px;
        border: 1px solid rgba(255,255,255,0.5);
        background: rgba(255,255,255,0.15);
        margin-bottom: 1rem;
        font-weight: 600;
    }
    .sunset-hero-card {
        background: rgba(255,255,255,0.15);
        border-radius: 24px;
        padding: 1.4rem;
        box-shadow: inset 0 0 35px rgba(255,255,255,0.15);
        color: #ffffff;
    }
    .sunset-kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(160px,1fr));
        gap: 1rem;
        margin-top: 2rem;
    }
    .sunset-kpi {
        border-radius: 18px;
        padding: 1rem;
        background: linear-gradient(135deg, rgba(255,255,255,0.25), rgba(255,255,255,0.08));
        border: 1px solid rgba(255,255,255,0.35);
        text-align: center;
    }
    .sunset-kpi h4 {margin: 0;font-size: 0.9rem;letter-spacing: 0.08em;}
    .sunset-kpi h2 {margin: 0.5rem 0 0;font-size: 1.8rem;}
    .sunset-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0,1fr));
        gap: 1.2rem;
    }
    .sunset-feature {
        border-radius: 22px;
        padding: 1.5rem;
        background: #ffffff;
        color: {PRIMARY_HEX};
        box-shadow: 0 25px 50px rgba(122,63,255,0.2);
    }
    .sunset-band {
        margin-top: 3rem;
        border-radius: 28px;
        padding: 1.2rem 1.5rem;
        background: linear-gradient(120deg, rgba(122,63,255,0.2), rgba(199,125,255,0.12));
        border: 1px solid rgba(122,63,255,0.3);
    }
    .sunset-steps {
        display: flex;
        justify-content: space-between;
        gap: 0.8rem;
    }
    .sunset-step {
        flex: 1;
        text-align: center;
        padding: 0.8rem 0.6rem;
        border-radius: 16px;
        background: rgba(255,255,255,0.85);
        color: {PRIMARY_HEX};
        font-weight: 600;
        box-shadow: 0 12px 22px rgba(51,8,79,0.12);
    }
    </style>
    """.replace("{PRIMARY_HEX}", PRIMARY_HEX)
    st.markdown(sunset_css, unsafe_allow_html=True)

    hero_html = """
    <section class='sunset-hero'>
        <div class='sunset-hero-content'>
            <div>
                <div class='sunset-chip'>🔥 Ultra-fast rails • 14 min avg payout</div>
                <h1>InfluencePay<br/>Pakistani creator wealth OS</h1>
                <p>Escrow. Instant payouts. AI risk & ML-grade underwriting – wrapped inside a premium fintech layer built for brand-influencer alliances.</p>
                <div class='sunset-chip'>⚙️ Escrow + 🚀 Payouts + 🧠 AI Risk Core</div>
            </div>
            <div class='sunset-hero-card'>
                <h3>Signal Pulse</h3>
                <p>Live money flow across rails</p>
                <ul>
                    <li>PKR 92M in active escrow</li>
                    <li>1,240 verified creators</li>
                    <li>340 brands on instant payout rails</li>
                </ul>
            </div>
        </div>
    </section>
    """
    st.markdown(hero_html, unsafe_allow_html=True)

    metrics = [
        ("👩‍🎤 Active Creators", "1,240", "Top-tier storytellers across Pakistan"),
        ("🏢 Brands Onboarded", "340", "Growth-stage ecomm & enterprise logos"),
        ("🛡 Escrow Volume", "PKR 92M", "Live protected capital currently circulating"),
        ("⚡ Avg. Payout Time", "14 min", "JazzCash + Easypaisa instant rails"),
    ]
    st.markdown(
        "<div class='sunset-kpi-grid'>"
        + "".join(
            [
                f"<div class='sunset-kpi'><h4>{title}</h4><h2>{value}</h2><p style='margin:0.4rem 0 0;font-size:0.85rem;opacity:0.8'>{note}</p></div>"
                for title, value, note in metrics
            ]
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Value Stack")
    features = [
        ("🧬 Escrow DNA", "Regulated, multi-sig release tree with dispute guardrails.", "Enterprise-grade treasury primitives."),
        ("🛰 AI Risk Radar", "360° success scoring + fraud intelligence for every invoice.", "RandomForest + anomaly signals in real time."),
        ("💸 Liquid Payouts", "JazzCash / Easypaisa rails with 14-min average settlement.", "Dynamic fee engine with SLA guarantees."),
    ]
    st.markdown(
        "<div class='sunset-grid'>"
        + "".join(
            [
                f"<div class='sunset-feature'><h3>{title}</h3><p>{copy}</p><div style='margin-top:0.8rem;font-size:0.85rem;opacity:0.7'>{micro}</div></div>"
                for title, copy, micro in features
            ]
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("### Experiential Trajectory")
    roadmap = pd.DataFrame(
        [
            ("Q1 2025", 40, "Creator pods & treasury beta"),
            ("Q2 2025", 65, "Escrow + AI public launch"),
            ("Q3 2025", 85, "FX wallets & embedded cards"),
            ("Q4 2025", 100, "Compliance stack & Series A"),
        ],
        columns=["Quarter", "Completion", "Initiative"],
    )
    chart = (
        alt.Chart(roadmap)
        .mark_area(line={"color": PRIMARY_HEX, "width": 3}, color="rgba(122,63,255,0.25)")
        .encode(x="Quarter", y="Completion", tooltip=["Quarter", "Initiative", "Completion"])
    )
    st.altair_chart(chart, use_container_width=True)

    st.markdown("<div class='sunset-band'><h4>Milestone Ribbon</h4>", unsafe_allow_html=True)
    steps = ["Trustless Escrow", "AI Risk Layer", "Instant Rails", "Global Expansion"]
    st.markdown("<div class='sunset-steps'>" + "".join([f"<div class='sunset-step'>{step}</div>" for step in steps]) + "</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


def page_onboarding():
    st.header("👥 User Onboarding")
    tab_register, tab_login = st.tabs(["Register New User", "Simulated Login"])

    with tab_register:
        role = st.radio("I am a", ["Creator", "Brand", "Admin"], horizontal=True)
        with st.form("onboarding_form"):
            name = st.text_input("Full Name")
            cnic = st.text_input("CNIC / NTN")
            email = st.text_input("Email")
            phone = st.text_input("Phone")
            cnic_img = st.file_uploader("Upload CNIC / NTN", type=["jpg", "png", "pdf"])
            submit = st.form_submit_button("Securely Register")

        if submit:
            entry = {
                "name": name,
                "cnic": cnic,
                "email": email,
                "phone": phone,
                "role": role,
                "verified": False,
                "cnic_file": cnic_img.name if cnic_img else "Not provided",
                "timestamp": datetime.utcnow().isoformat(),
            }
            key = "creators" if role == "Creator" else "brands" if role == "Brand" else "admins"
            st.session_state.users[key].append(entry)
            log_action(role, "Registered new user")
            st.success(f"{role} registered! Awaiting Admin KYC approval.")

    with tab_login:
        st.markdown("### Instant Access Simulation")
        login_role = st.selectbox("Role", ["Creator", "Brand", "Admin"])
        available_users = [u["name"] for u in st.session_state.users[login_role.lower() + "s"]]
        selected_user = st.selectbox("Select profile", available_users)
        if st.button("Simulate Login", key="simulate_login"):
            status = next(u for u in st.session_state.users[login_role.lower() + "s"] if u["name"] == selected_user)["verified"]
            message = (
                f"✅ {selected_user} authenticated. Verified profile." if status else f"⏳ {selected_user} authenticated. Awaiting verification."
            )
            st.info(message)

    st.subheader("KYC Queue")
    pending = sum([len([u for u in st.session_state.users[key] if not u["verified"]]) for key in st.session_state.users])
    st.caption(f"{pending} profiles pending KYC. Admins can approve inside the Admin Dashboard.")

    st.subheader("Directory")
    tabs = st.tabs(["Creators", "Brands", "Admins"])
    for tab, key in zip(tabs, ["creators", "brands", "admins"]):
        with tab:
            if st.session_state.users[key]:
                view_df = pd.DataFrame(st.session_state.users[key])
                st.dataframe(view_df)
            else:
                st.info("No records yet.")


def page_auth_portal():
    st.header("🔐 Aurora Sign In / Sign Up")
    st.caption("Experience a futuristic authentication layer with shimmering gradients and live access logs.")

    metrics = st.columns(3)
    metrics[0].metric("Profiles", len(st.session_state.auth_accounts))
    metrics[1].metric("Role Mix", ", ".join(sorted({acct["role"] for acct in st.session_state.auth_accounts})))
    metrics[2].metric("Activity", f"{len(st.session_state.auth_activity)} log events")

    signin_tab, signup_tab = st.tabs(["Sign In", "Sign Up"])

    with signin_tab:
        with st.form("signin_form"):
            email = st.text_input("Email", key="signin_email")
            password = st.text_input("Password", type="password", key="signin_pwd")
            remember = st.checkbox("Remember this device")
            submit = st.form_submit_button("Access Workspace")
        if submit:
            account = next((acct for acct in st.session_state.auth_accounts if acct["email"].lower() == email.lower()), None)
            if account and account["password"] == password:
                st.success(f"Welcome back, {account['name']} — {account['role']} rail unlocked!")
                st.session_state.auth_activity.append(
                    {
                        "email": account["email"],
                        "role": account["role"],
                        "timestamp": datetime.utcnow().isoformat(),
                        "remember": remember,
                        "status": "Success",
                    }
                )
            else:
                st.error("Invalid credentials. Please try again.")
                st.session_state.auth_activity.append(
                    {
                        "email": email,
                        "role": "Unknown",
                        "timestamp": datetime.utcnow().isoformat(),
                        "remember": remember,
                        "status": "Failed",
                    }
                )

    with signup_tab:
        with st.form("signup_form"):
            name = st.text_input("Full Name")
            email = st.text_input("Work Email")
            role = st.selectbox("Role", ["Creator", "Brand", "Ops"])
            password = st.text_input("Password", type="password")
            confirm = st.text_input("Confirm Password", type="password")
            submit = st.form_submit_button("Create Account")
        if submit:
            if password != confirm:
                st.error("Passwords do not match.")
            elif any(acct["email"].lower() == email.lower() for acct in st.session_state.auth_accounts):
                st.warning("Email already exists.")
            else:
                st.session_state.auth_accounts.append({"name": name, "email": email, "role": role, "password": password})
                st.success("Account created! Sign in to continue.")

    st.markdown("### Access Activity Feed")
    if st.session_state.auth_activity:
        activity_df = pd.DataFrame(st.session_state.auth_activity)
        activity_df["timestamp"] = pd.to_datetime(activity_df["timestamp"])
        st.dataframe(activity_df.sort_values("timestamp", ascending=False), use_container_width=True)
        activity_chart = (
            alt.Chart(activity_df)
            .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, color=SECONDARY_HEX)
            .encode(
                x=alt.X("timestamp:T", title="Time"),
                y=alt.Y("count()", title="Attempts"),
                color=alt.Color("status:N", scale=alt.Scale(range=[PRIMARY_HEX, "#F472B6"])),
                tooltip=["status", "role", "timestamp"],
            )
        )
        st.altair_chart(activity_chart, use_container_width=True)
    else:
        st.info("No activity yet. Sign in to populate the feed.")

    st.markdown("### Active Accounts")
    account_df = pd.DataFrame(
        [
            {"Name": acct["name"], "Email": acct["email"], "Role": acct["role"], "Password Strength": "••••"}
            for acct in st.session_state.auth_accounts
        ]
    )
    st.dataframe(account_df, use_container_width=True)


def page_invoice():
    st.header("🧾 Invoice Generation")
    st.markdown("Precision invoicing with auto-generated IDs, stored within an in-memory ledger.")

    with st.form("invoice_form"):
        creator = st.selectbox("Creator", [u["name"] for u in st.session_state.users["creators"]])
        brand = st.selectbox("Brand", [u["name"] for u in st.session_state.users["brands"]])
        service = st.text_input("Service Description")
        amount = st.number_input("Amount (PKR)", min_value=1000.0, step=500.0)
        due_date = st.date_input("Due Date", datetime.today() + timedelta(days=7))
        submit = st.form_submit_button("Generate Invoice")

    if submit:
        invoice_id = f"INV-{random.randint(10000, 99999)}"
        invoice = {
            "invoice_id": invoice_id,
            "creator": creator,
            "brand": brand,
            "service": service,
            "amount": amount,
            "due_date": due_date.strftime("%Y-%m-%d"),
            "status": "Pending",
        }
        st.session_state.invoices.append(invoice)
        log_action(creator, f"Created invoice {invoice_id}")
        st.success(f"Invoice {invoice_id} created and stored.")

    if st.session_state.invoices:
        st.subheader("Invoice Ledger")
        df = pd.DataFrame(st.session_state.invoices)
        st.dataframe(df, use_container_width=True)

        selected = st.selectbox("Download invoice PDF", df["invoice_id"])
        invoice = next(inv for inv in st.session_state.invoices if inv["invoice_id"] == selected)
        pdf_bytes = generate_invoice_pdf(invoice)
        st.download_button(
            "Download Invoice PDF",
            data=pdf_bytes,
            file_name=f"{selected}.pdf",
            mime="application/pdf",
        )

        st.subheader("Brand Approval Playground")
        inv_to_update = st.selectbox("Select invoice", df["invoice_id"], key="approve_select")
        new_status = st.selectbox("Status", ["Approved", "Rejected"])
        if st.button("Update Status"):
            for inv in st.session_state.invoices:
                if inv["invoice_id"] == inv_to_update:
                    inv["status"] = new_status
                    log_action("Brand", f"{new_status} invoice {inv_to_update}")
                    st.success(f"Invoice {inv_to_update} updated.")


def page_escrow():
    st.header("💰 Escrow Simulation Engine")
    st.metric("Escrow Balance", f"PKR {st.session_state.escrow['balance']:,.0f}")

    status_cols = st.columns(4)
    stages = ["Deposit", "Deliverable", "Approval", "Release"]
    for col, stage in zip(status_cols, stages):
        col.markdown(f"<div class='glass-card'><h4>{stage}</h4><p class='timeline-badge'>{stage} ready</p></div>", unsafe_allow_html=True)

    col_deposit, col_deliverable = st.columns(2)
    with col_deposit:
        st.subheader("1️⃣ Brand Deposit")
        amount = st.number_input("Deposit Amount", min_value=1000.0, step=500.0, key="deposit_amt")
        if st.button("Deposit to Escrow"):
            st.session_state.escrow["balance"] += amount
            st.session_state.escrow["ledger"].append({"type": "Deposit", "amount": amount, "timestamp": datetime.utcnow().isoformat()})
            log_action("Brand", "Deposited funds")
            st.success("Funds deposited to escrow.")

    with col_deliverable:
        st.subheader("2️⃣ Creator Deliverables")
        deliverable = st.file_uploader("Upload Deliverable", type=["pdf", "zip", "mp4"])
        if st.button("Submit Deliverable"):
            if deliverable:
                st.session_state.escrow["deliverables"].append(
                    {"name": deliverable.name, "timestamp": datetime.utcnow().isoformat()}
                )
                log_action("Creator", "Submitted deliverable")
                st.success("Deliverable submitted for review.")
            else:
                st.warning("Please upload a file.")

    st.subheader("3️⃣ Brand Approval & Release")
    release_amount = st.number_input("Release Amount", min_value=1000.0, step=500.0, key="release_amt")
    if st.button("Approve & Release"):
        if release_amount <= st.session_state.escrow["balance"]:
            st.session_state.escrow["balance"] -= release_amount
            st.session_state.payouts.append(
                {
                    "creator": "Sana Khan",
                    "amount": release_amount,
                    "channel": "InfluencePay Wallet",
                    "status": "Released",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )
            st.session_state.escrow["ledger"].append({"type": "Release", "amount": release_amount, "timestamp": datetime.utcnow().isoformat()})
            log_action("Escrow", "Released funds")
            st.success("Funds released to creator wallet!")
        else:
            st.error("Insufficient balance.")

    st.markdown("<div class='orange-divider'></div>", unsafe_allow_html=True)
    st.subheader("Escrow Timeline & Ledger")
    timeline_df = pd.DataFrame(st.session_state.escrow["ledger"])
    if not timeline_df.empty:
        timeline_df["timestamp"] = pd.to_datetime(timeline_df["timestamp"])
        st.dataframe(timeline_df, use_container_width=True)
        esc_chart = (
            alt.Chart(timeline_df)
            .mark_circle(size=160, color=PRIMARY_HEX)
            .encode(x="timestamp:T", y="amount:Q", color="type:N", tooltip=["type", "amount", "timestamp"])
        )
        st.altair_chart(esc_chart, use_container_width=True)
    else:
        st.info("No escrow activity yet.")


def page_payouts():
    st.header("⚡ Instant Payout Engine")
    st.caption("Creators tap into JazzCash & Easypaisa rails with transparent fees.")

    with st.form("payout_form"):
        creator = st.selectbox("Creator", [u["name"] for u in st.session_state.users["creators"]])
        amount = st.number_input("Requested Amount", min_value=500.0, step=100.0)
        wallet = st.selectbox("Wallet", ["JazzCash", "Easypaisa"])
        submit = st.form_submit_button("Trigger Instant Payout")

    if submit:
        fee_rate = random.choice([0.01, 0.02, 0.03])
        fee = amount * fee_rate
        final_amount = amount - fee
        txn = {
            "creator": creator,
            "amount": amount,
            "fee": fee,
            "wallet": wallet,
            "status": "Success",
            "timestamp": datetime.utcnow().isoformat(),
        }
        st.session_state.payouts.append(txn)
        log_action("Payout Engine", "Processed instant payout")
        st.success(f"Transferred PKR {final_amount:,.0f} to {wallet}. Fee: {fee:,.0f}")

    if st.session_state.payouts:
        st.subheader("Transaction Breakdown")
        df = pd.DataFrame(st.session_state.payouts)
        if "fee" not in df.columns:
            df["fee"] = 0.0
        if "wallet" not in df.columns:
            df["wallet"] = "N/A"
        df["net_amount"] = df["amount"] - df["fee"]
        st.dataframe(df, use_container_width=True)
        payout_chart = (
            alt.Chart(df)
            .mark_line(point=True, color=PRIMARY_HEX)
            .encode(x="timestamp:T", y="net_amount:Q", tooltip=["creator", "wallet", "net_amount"])
        )
        st.altair_chart(payout_chart, use_container_width=True)

        st.subheader("Settlement Timeline")
        for txn in df.tail(3).to_dict("records"):
            st.markdown(
                f"🔶 **{txn['creator']}** → Requested {txn['amount']:,.0f} • Fee {txn['fee']:,.0f} • "
                f"{txn['wallet']} wallet credited with {txn['net_amount']:,.0f}"
            )


def page_blockchain():
    st.header("⛓ Blockchain Transparency Lab")
    st.caption("Visualize how every escrow release mints movements of Credo, our in-house settlement coin, on a lightweight ledger.")

    cols = st.columns(3)
    cols[0].metric("Blocks", len(st.session_state.blockchain))
    cols[1].metric("Latest Hash", st.session_state.blockchain[-1]["hash"][:12] + "…")
    cols[2].metric("Integrity", "✅ Valid" if is_chain_valid(st.session_state.blockchain) else "⚠️ Broken")

    with st.form("blockchain_form"):
        sender = st.text_input("Sender Wallet / Brand")
        receiver = st.text_input("Receiver Wallet / Creator")
        amount = st.number_input("Amount (Credo)", min_value=100.0, step=100.0)
        note = st.text_area("Narrative", value="Campaign milestone delivered")
        submitted = st.form_submit_button("Seal Block")
    if submitted:
        if sender and receiver and amount > 0:
            payload = {"sender": sender, "receiver": receiver, "amount": amount, "note": note}
            block = add_block(payload)
            st.success(f"Block #{block['index']} sealed with hash {block['hash'][:12]}…")
        else:
            st.error("Provide sender, receiver, and amount to create a block.")

    st.markdown("### Ledger View")
    ledger_df = pd.DataFrame(
        [
            {
                "Index": block["index"],
                "Timestamp": block["timestamp"],
                "Sender": block["data"]["sender"],
                "Receiver": block["data"]["receiver"],
                "Credo Amount": block["data"]["amount"],
                "Hash": block["hash"],
                "Previous Hash": block["previous_hash"],
            }
            for block in st.session_state.blockchain
        ]
    )
    st.dataframe(ledger_df, use_container_width=True)

    st.markdown("### Flow of Value")
    flow_chart = (
        alt.Chart(ledger_df)
        .mark_line(point=True, color=PRIMARY_HEX)
        .encode(
            x="Index:Q",
            y="Credo Amount:Q",
            tooltip=["Sender", "Receiver", "Amount", "Timestamp"],
        )
    )
    st.altair_chart(flow_chart, use_container_width=True)

    st.markdown("### Latest Block")
    st.json(st.session_state.blockchain[-1])


def creator_dashboard():
    st.header("🧑‍🎤 Creator Dashboard")
    stats = {
        "Total Earnings": "PKR 1.2M",
        "Pending Invoices": len([inv for inv in st.session_state.invoices if inv["status"] == "Pending"]),
        "Live Escrow": f"PKR {st.session_state.escrow['balance']:,.0f}",
        "Brand LTV": "PKR 3.6M",
    }
    cols = st.columns(len(stats))
    for col, (title, value) in zip(cols, stats.items()):
        col.markdown(f"<div class='glass-card'><h4>{title}</h4><h2>{value}</h2></div>", unsafe_allow_html=True)

    st.subheader("Earnings Velocity")
    dates = pd.date_range(datetime.today() - timedelta(days=30), periods=30)
    earnings = np.cumsum(np.random.randint(5_000, 50_000, 30))
    chart_df = pd.DataFrame({"Date": dates, "Earnings": earnings})
    earnings_chart = (
        alt.Chart(chart_df)
        .mark_area(line={"color": PRIMARY_HEX}, color="rgba(122,63,255,0.25)")
        .encode(x="Date:T", y="Earnings:Q")
    )
    st.altair_chart(earnings_chart, use_container_width=True)

    st.subheader("Campaign Performance")
    campaign_df = pd.DataFrame({"Campaign": [f"C{i}" for i in range(1, 6)], "Reach": np.random.randint(50_000, 500_000, 5)})
    st.altair_chart(
        alt.Chart(campaign_df)
        .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, color=PRIMARY_HEX)
        .encode(x="Campaign", y="Reach"),
        use_container_width=True,
    )

    st.subheader("Tip Streams")
    tip_df = pd.DataFrame({"Channel": ["Live", "Stories", "YouTube", "Community"], "Tips": np.random.randint(10, 80, 4)})
    st.altair_chart(
        alt.Chart(tip_df).mark_arc().encode(theta="Tips", color="Channel", tooltip=["Channel", "Tips"]),
        use_container_width=True,
    )


def brand_dashboard():
    st.header("🏢 Brand Dashboard")
    stats = {
        "Total Spend": "PKR 8.4M",
        "Active Campaigns": 12,
        "Escrow Locked": f"PKR {st.session_state.escrow['balance']:,.0f}",
        "Avg Approval": "36 hrs",
    }
    cols = st.columns(len(stats))
    for col, (title, value) in zip(cols, stats.items()):
        col.markdown(f"<div class='glass-card'><h4>{title}</h4><h2>{value}</h2></div>", unsafe_allow_html=True)

    st.subheader("Creator Comparison Matrix")
    df = pd.DataFrame(
        {
            "Creator": [u["name"] for u in st.session_state.users["creators"]],
            "Performance": np.random.uniform(60, 99, len(st.session_state.users["creators"])),
        }
    )
    st.altair_chart(
        alt.Chart(df).mark_bar(cornerRadius=10, color=SECONDARY_HEX).encode(x="Creator", y="Performance"),
        use_container_width=True,
    )

    st.subheader("Budget Distribution")
    budget_df = pd.DataFrame({"Channel": ["Instagram", "TikTok", "YouTube", "Live Commerce"], "Budget": np.random.randint(1_000_000, 3_000_000, 4)})
    st.altair_chart(
        alt.Chart(budget_df).mark_arc(innerRadius=50).encode(theta="Budget", color="Channel", tooltip=["Channel", "Budget"]),
        use_container_width=True,
    )
def analytics_ml():
    st.header("📈 Analytics & ML Models")
    tabs = st.tabs(
        [
            "Creator Success",
            "Payment Delay",
            "Matchmaker",
            "Fraud Detection",
            "Campaign ROI",
            "Churn Risk",
            "Cashflow Forecast",
        ]
    )

    with tabs[0]:
        st.subheader("Creator Success Predictor — Random Forest")
        followers = st.slider("Followers", 5_000, 500_000, 120_000, step=5_000)
        engagement = st.slider("Engagement Rate (%)", 0.5, 10.0, 3.2)
        avg_deal = st.slider("Average Deal (PKR)", 200, 10_000, 2500, step=100)
        model = st.session_state.ml_models["creator_success"]["model"]
        features = np.array([[followers, engagement, avg_deal]])
        pred = model.predict(features)[0]
        st.success("High earning potential" if pred == 1 else "Needs more growth")
        creator_df = st.session_state.ml_models["creator_success"]["data"]
        st.altair_chart(
            alt.Chart(creator_df)
            .mark_circle(size=120)
            .encode(x="followers:Q", y="avg_deal:Q", size="engagement:Q", color="label:N"),
            use_container_width=True,
        )

    with tabs[1]:
        st.subheader("Payment Delay Predictor — Linear Regression")
        amount = st.slider("Invoice Amount", 500, 20000, 4500, step=500)
        duration = st.slider("Campaign Length (days)", 7, 90, 30)
        rating = st.slider("Brand Rating", 1.0, 5.0, 3.5)
        model = st.session_state.ml_models["payment_delay"]["model"]
        delay = model.predict([[amount, duration, rating]])[0]
        st.info(f"Expected payment delay: {delay:.1f} days")
        delay_df = st.session_state.ml_models["payment_delay"]["data"]
        st.altair_chart(
            alt.Chart(delay_df).mark_bar(color=PRIMARY_HEX).encode(x="campaign_length:Q", y="delay_days:Q"),
            use_container_width=True,
        )

    with tabs[2]:
        st.subheader("Brand–Creator Matchmaker — Cosine Similarity")
        creators = st.session_state.ml_models["matchmaking"]["creators"]
        brands = st.session_state.ml_models["matchmaking"]["brands"]
        brand_idx = st.slider("Brand Profile", 1, brands.shape[0], 1)
        sims = cosine_similarity(brands[brand_idx - 1].reshape(1, -1), creators)[0]
        rec_df = pd.DataFrame({"Creator": [f"Creator {i+1}" for i in range(creators.shape[0])], "Score": sims})
        st.success(f"Top match: {rec_df.sort_values('Score', ascending=False).iloc[0]['Creator']}")
        st.altair_chart(
            alt.Chart(rec_df).mark_bar(cornerRadius=12, color=SECONDARY_HEX).encode(x="Creator", y="Score"),
            use_container_width=True,
        )

    with tabs[3]:
        st.subheader("Fraud Detection — Isolation Forest")
        amount_ratio = st.slider("Amount Ratio", 0.0, 1.0, 0.4)
        velocity = st.slider("Velocity", 0.0, 1.0, 0.5, key="fraud_velocity")
        chargebacks = st.slider("Chargebacks", 0.0, 1.0, 0.1, key="fraud_chargebacks")
        variance = st.slider("Variance", 0.0, 1.0, 0.3, key="fraud_variance")
        features = np.array([[amount_ratio, velocity, chargebacks, variance]])
        pred = st.session_state.ml_models["fraud"]["model"].predict(features)
        if pred[0] == -1:
            st.warning("⚠️ Anomaly flagged")
        else:
            st.success("✅ Looks normal")
        fraud_df = st.session_state.ml_models["fraud"]["data"]
        st.altair_chart(
            alt.Chart(fraud_df.reset_index())
            .mark_rect()
            .encode(
                x=alt.X("amount_ratio:Q", bin=True),
                y=alt.Y("velocity:Q", bin=True),
                color="count()",
            ),
            use_container_width=True,
        )

    with tabs[4]:
        st.subheader("Campaign ROI Predictor — Random Forest")
        spend = st.slider("Spend (PKR)", 50_000, 500_000, 150_000, step=10_000)
        creators_num = st.slider("Creators Involved", 1, 15, 4)
        duration = st.slider("Duration (days)", 5, 60, 21)
        reach = st.slider("Projected Reach", 50_000, 2_000_000, 500_000, step=50_000)
        model = st.session_state.ml_models["campaign_roi"]["model"]
        roi = model.predict([[spend, creators_num, duration, reach]])[0]
        st.success(f"Projected ROI score: {roi:.1f}")
        roi_df = st.session_state.ml_models["campaign_roi"]["data"]
        st.altair_chart(
            alt.Chart(roi_df)
            .mark_circle(color=PRIMARY_HEX)
            .encode(x="spend:Q", y="roi:Q", size="reach:Q", tooltip=["spend", "roi", "reach"]),
            use_container_width=True,
        )

    with tabs[5]:
        st.subheader("Creator Churn Risk — Random Forest")
        months = st.slider("Months Active", 1, 36, 8)
        payout_speed = st.slider("Avg Payout Speed (hrs)", 5.0, 48.0, 18.0)
        disputes = st.slider("Disputes Filed", 0, 5, 1)
        churn_model = st.session_state.ml_models["churn"]["model"]
        churn_pred = churn_model.predict([[months, payout_speed, disputes]])[0]
        if churn_pred == 1:
            st.warning("High churn risk")
        else:
            st.success("Stable creator relationship")
        churn_df = st.session_state.ml_models["churn"]["data"]
        st.altair_chart(
            alt.Chart(churn_df)
            .mark_rect()
            .encode(
                x=alt.X("months_active:Q", bin=True),
                y=alt.Y("avg_payout_speed:Q", bin=True),
                color=alt.Color("label:N", scale=alt.Scale(scheme="orangered")),
            ),
            use_container_width=True,
        )

    with tabs[6]:
        st.subheader("Cashflow Forecast — Linear Regression")
        ticket = st.slider("Avg Ticket Size (PKR)", 5_000, 100_000, 35_000, step=5_000)
        campaigns = st.slider("Campaign Count", 1, 20, 6)
        seasonality = st.slider("Seasonality Index", 0.6, 1.4, 1.0, step=0.05)
        cash_model = st.session_state.ml_models["cashflow"]["model"]
        forecast = cash_model.predict([[ticket, campaigns, seasonality]])[0]
        st.info(f"Projected cashflow next cycle: PKR {forecast:,.0f}")
        cash_df = st.session_state.ml_models["cashflow"]["data"]
        st.altair_chart(
            alt.Chart(cash_df)
            .mark_line(color="#7A3FFF")
            .encode(x="avg_ticket:Q", y="forecast:Q"),
            use_container_width=True,
        )


def rice_tool():
    st.header("🧮 RICE Prioritization")
    with st.form("rice_form"):
        feature = st.text_input("Feature")
        reach = st.number_input("Reach", min_value=1.0, step=1.0)
        impact = st.selectbox("Impact", [0.25, 0.5, 1, 2, 3])
        confidence = st.slider("Confidence", 0.1, 1.0, 0.8)
        effort = st.number_input("Effort (person-months)", min_value=0.1, step=0.1)
        submit = st.form_submit_button("Add to RICE")

    if submit:
        rice = (reach * impact * confidence) / effort
        st.session_state.rice_entries.append(
            {"Feature": feature, "Reach": reach, "Impact": impact, "Confidence": confidence, "Effort": effort, "RICE": rice}
        )
        st.success("Entry added.")

    if st.session_state.rice_entries:
        df = pd.DataFrame(st.session_state.rice_entries).sort_values("RICE", ascending=False)
        st.dataframe(df, use_container_width=True)
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download CSV", data=csv, file_name="rice_scores.csv", mime="text/csv")


def journey_personas():
    st.header("🧭 Personas & Journey Maps")
    personas = [
        {"name": "Ali – Freelancer", "persona": "Micro-enterprise videographer", "needs": "Transparent payouts, simple invoicing"},
        {"name": "Sana – Influencer", "persona": "Top-tier lifestyle creator", "needs": "Instant payouts, premium brand discovery"},
        {"name": "Ahmed – Brand Manager", "persona": "Enterprise growth lead", "needs": "Risk control, ROI tracking"},
    ]
    cols = st.columns(3)
    for col, persona in zip(cols, personas):
        col.markdown(
            f"<div class='glass-card'><h3>{persona['name']}</h3><p>{persona['persona']}</p><p>{persona['needs']}</p></div>",
            unsafe_allow_html=True,
        )

    st.subheader("Experience Journey")
    steps = [
        "Brand briefs campaign → Escrow deposit",
        "Creator accepts brief → KYC verified",
        "Deliverables submitted → QA loop",
        "Brand approves → Escrow release",
        "Instant payout → Metrics dashboard",
    ]
    for idx, step in enumerate(steps, 1):
        st.write(f"{idx}. {step}")


def hypothesis_metrics():
    st.header("📌 Hypothesis Tracking & MVP Metrics")
    st.subheader("AARRR Funnel")
    cols = st.columns(len(st.session_state.metrics))
    for col, key in zip(cols, st.session_state.metrics.keys()):
        col.metric(key, st.session_state.metrics[key])

    st.subheader("Update Metrics")
    with st.form("metrics_form"):
        metric = st.selectbox("Metric", list(st.session_state.metrics.keys()))
        value = st.number_input("New Value", min_value=0.0, step=10.0)
        submit = st.form_submit_button("Update")
    if submit:
        st.session_state.metrics[metric] = value
        st.success(f"{metric} updated.")

    st.subheader("Hypothesis Tracker")
    hypotheses = [
        {"Hypothesis": "Instant payouts increase retention by 20%", "Status": "Testing", "Metric": "Retention"},
        {"Hypothesis": "Escrow reduces disputes by 45%", "Status": "Validated", "Metric": "Activation"},
        {"Hypothesis": "AI matchmaking improves ROI", "Status": "Exploring", "Metric": "Revenue"},
    ]
    st.dataframe(pd.DataFrame(hypotheses))

    st.subheader("KPI Trajectory")
    history = pd.DataFrame(
        {
            "Week": pd.date_range(datetime.today() - timedelta(weeks=8), periods=8, freq="W"),
            "MVP Score": np.random.randint(60, 95, 8),
        }
    )
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(history["Week"], history["MVP Score"], color=PRIMARY_HEX, linewidth=3)
    ax.set_ylabel("Score")
    ax.set_xlabel("Week")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    st.pyplot(fig)


APP_REQUIREMENTS = [
    "streamlit",
    "pandas",
    "numpy",
    "scikit-learn",
    "matplotlib",
    "altair",
    "fpdf",
    "reportlab",
    "Pillow",
]


def show_requirements():
    requirements = "\n".join(APP_REQUIREMENTS)
    with st.expander("requirements.txt"):
        st.code(requirements)
    return requirements


# -------------------- Main App -------------------- #
def main():
    st.set_page_config(
        page_title="InfluencePay",
        page_icon="🟣",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_css()
    init_session_state()

    st.sidebar.markdown("<div class='sidebar-brand'>INFLUENCEPAY<span>CREATOR FINTECH</span></div>", unsafe_allow_html=True)
    st.sidebar.markdown(
        "<div class='sidebar-highlight'>Premium rails for escrow, payouts, and ML analytics across Pakistan's creator economy.</div>",
        unsafe_allow_html=True,
    )
    menu = st.sidebar.radio(
        "Navigate",
        [
            "Home — Overview",
            "Sign In / Sign Up",
            "User Onboarding",
            "Invoice Generation",
            "Escrow Simulation",
            "Blockchain Ledger",
            "Instant Payouts",
            "Creator Dashboard",
            "Brand Dashboard",
            "Analytics & ML Models",
            "RICE Tool",
            "Journey & Personas",
            "Hypothesis & MVP Metrics",
        ],
    )

    if menu == "Home — Overview":
        page_home()
    elif menu == "Sign In / Sign Up":
        page_auth_portal()
    elif menu == "User Onboarding":
        page_onboarding()
    elif menu == "Invoice Generation":
        page_invoice()
    elif menu == "Escrow Simulation":
        page_escrow()
    elif menu == "Blockchain Ledger":
        page_blockchain()
    elif menu == "Instant Payouts":
        page_payouts()
    elif menu == "Creator Dashboard":
        creator_dashboard()
    elif menu == "Brand Dashboard":
        brand_dashboard()
    elif menu == "Analytics & ML Models":
        analytics_ml()
    elif menu == "RICE Tool":
        rice_tool()
    elif menu == "Journey & Personas":
        journey_personas()
    elif menu == "Hypothesis & MVP Metrics":
        hypothesis_metrics()

    st.sidebar.markdown("---")
    st.sidebar.caption("© 2025 InfluencePay")

    reqs = show_requirements()
    # Also write requirements.txt whenever app runs locally
    with open("requirements.txt", "w", encoding="utf-8") as f:
        f.write(reqs)

    footer_css = """
    <style>
    .influence-footer-wrap {
        margin-top: 2.5rem;
        width: 100%;
    }
    .influence-footer {
        position: relative;
        overflow: hidden;
        border-radius: 26px;
        padding: 1.6rem 2rem;
        background: linear-gradient(135deg, rgba(122,63,255,0.9), rgba(199,125,255,0.85));
        color: white;
        box-shadow: 0 30px 80px rgba(49,9,122,0.35);
    }
    .influence-footer:before {
        content: "";
        position: absolute;
        inset: -50%;
        background: radial-gradient(circle, rgba(255,255,255,0.4), transparent 60%);
        animation: footerGlow 12s linear infinite;
    }
    .influence-footer-content {
        position: relative;
        z-index: 2;
        display: flex;
        flex-direction: column;
        gap: 0.4rem;
    }
    .influence-footer h4 {
        margin: 0;
        letter-spacing: 0.2em;
        text-transform: uppercase;
        font-size: 0.95rem;
    }
    .footer-divider {
        height: 1px;
        width: 100%;
        background: rgba(255,255,255,0.35);
    }
    .footer-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 0.5rem;
        font-size: 0.95rem;
    }
    @keyframes footerGlow {
        0% {transform: rotate(0deg);}
        100% {transform: rotate(360deg);}
    }
    </style>
    """
    st.markdown(footer_css, unsafe_allow_html=True)
    st.markdown(
        """
        <div class='influence-footer-wrap'>
            <div class='influence-footer'>
                <div class='influence-footer-content'>
                    <h4>© 2025 InfluencePay — A Social FinTech Platform for Influencer–Brand Collaboration</h4>
                    <div class='footer-divider'></div>
                    <div class='footer-grid'>
                        <div>
                            <strong>Developed by</strong><br/>
                            Areej Emaan (22I-9803)<br/>
                            Aqsa Zahid (22I-9849)
                        </div>
                        <div>
                            Hassan Yasir (22I-2251)<br/>
                            Hamza Abbasi ( 22I-6169)
                        </div>
                        <div>
                            <strong>Supervisor</strong><br/>
                            Dr. Usama Arshad
                        </div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
    print("\n".join(APP_REQUIREMENTS))

