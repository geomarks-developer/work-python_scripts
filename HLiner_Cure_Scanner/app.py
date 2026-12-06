import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# =====================================================
# CONFIG
# =====================================================

DB = "cure_monitor.db"

# =====================================================
# DATABASE FUNCTIONS
# =====================================================

def init_db():

    with sqlite3.connect(DB) as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS batches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id TEXT UNIQUE,
                cure_time TEXT,
                status TEXT DEFAULT 'ACTIVE'
            )
        """)


def purge_old_records():

    with sqlite3.connect(DB) as conn:

        conn.execute("""
            DELETE FROM batches
            WHERE cure_time <
            datetime('now','-30 days')
        """)


def record_cure(batch):

    with sqlite3.connect(DB) as conn:

        conn.execute(
            """
            INSERT INTO batches
            (
                batch_id,
                cure_time
            )
            VALUES (?,?)
            """,
            (
                batch,
                datetime.now().isoformat()
            )
        )
def remove_batches(batch_ids):

    with sqlite3.connect(DB) as conn:

        conn.executemany(
            """
            UPDATE batches
            SET status = 'REMOVED'
            WHERE batch_id = ?
            """,
            [(batch,) for batch in batch_ids]
        )


def load_batches():

    with sqlite3.connect(DB) as conn:

        return pd.read_sql(
            """
            SELECT *
            FROM batches
            WHERE status = 'ACTIVE'
            """,
            conn
        )


def load_recent_scans():

    with sqlite3.connect(DB) as conn:

        return pd.read_sql(
            """
            SELECT
                batch_id,
                cure_time
            FROM batches
            ORDER BY cure_time DESC
            LIMIT 10
            """,
            conn
        )


# =====================================================
# INITIALIZATION
# =====================================================

init_db()
purge_old_records()

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="Headliner Cure Monitor",
    layout="wide"
)

import hmac
import streamlit as st


def check_password():
    """Display a password prompt and stop the app until verified."""

    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    def verify_password():
        entered_password = st.session_state.get("password", "")

        if hmac.compare_digest(
            entered_password,
            st.secrets["APP_PASSWORD"],
        ):
            st.session_state.authenticated = True
            st.session_state.pop("password", None)
        else:
            st.session_state.authenticated = False

    if not st.session_state.authenticated:
        st.title("Heartland Automotive")
        st.info("Enter the application password to continue.")

        st.text_input(
            "Password",
            type="password",
            key="password",
            on_change=verify_password,
        )

        if "password" in st.session_state and st.session_state.password:
            st.error("Incorrect password.")

        st.stop()

    with st.sidebar:
        st.caption("Authenticated user")

        if st.button("Log out"):
            st.session_state.authenticated = False
            st.rerun()


check_password()

# The rest of your existing application starts here.


# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.header("Monitor Settings")

refresh_seconds = st.sidebar.number_input(
    "Refresh Interval (Seconds)",
    min_value=10,
    max_value=600,
    value=60,
    step=10
)

min_cure_hours = st.sidebar.number_input(
    "Minimum Cure Time (Hours)",
    min_value=0.5,
    max_value=24.0,
    value=2.0,
    step=0.5
)

max_cure_hours = st.sidebar.number_input(
    "Maximum Cure Time (Hours)",
    min_value=1.0,
    max_value=48.0,
    value=7.0,
    step=0.5
)

if min_cure_hours >= max_cure_hours:

    st.sidebar.error(
        "Maximum Cure Time must be greater than Minimum Cure Time."
    )

    st.stop()

st.sidebar.divider()

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Record Cure",
        "Remove Material"
    ],
    index=[
        "Dashboard",
        "Record Cure",
        "Remove Material"
    ].index(st.session_state.page)
)

st.session_state.page = page


# =====================================================
# STATUS FUNCTIONS
# =====================================================

def get_status(age_hours):

    if age_hours < min_cure_hours:
        return "🟡 TOO FRESH"

    elif age_hours <= max_cure_hours:
        return "🟢 READY"

    else:
        return "🔴 EXPIRED"


def get_countdown(age_hours):

    if age_hours < min_cure_hours:

        remaining = min_cure_hours - age_hours

        total_minutes = int(remaining * 60)

        hours = total_minutes // 60
        minutes = total_minutes % 60

        return f"{hours}h {minutes}m until READY"

    elif age_hours <= max_cure_hours:

        remaining = max_cure_hours - age_hours

        total_minutes = int(remaining * 60)

        hours = total_minutes // 60
        minutes = total_minutes % 60

        return f"{hours}h {minutes}m remaining"

    else:

        overdue = age_hours - max_cure_hours

        total_minutes = int(overdue * 60)

        hours = total_minutes // 60
        minutes = total_minutes % 60

        return f"{hours}h {minutes}m overdue"


# =====================================================
# HEADER
# =====================================================

st.title("🚨 Headliner Cure Monitor")

st.caption(
    f"Last Updated: {datetime.now().strftime('%m/%d/%Y %I:%M:%S %p')}"
)

#st.info(
#    f"""
#    Cure Window: {min_cure_hours:.1f}h to {max_cure_hours:.1f}h
#
#    Auto Refresh: Every {refresh_seconds} seconds
#    """
#)

# =====================================================
# RECORD CURE PAGE
# =====================================================

if page == "Record Cure":

    st.header("Record Cure")

    with st.form(
        "scan_form",
        clear_on_submit=True
    ):

        batch = st.text_input(
            "Scan Batch Barcode",
            placeholder="Scan barcode and press Enter"
        )

        submitted = st.form_submit_button(
            "Record Cure"
        )

        if submitted:

            batch = batch.strip().upper()

            if len(batch) < 3:

                st.error(
                    "Invalid batch scan."
                )

            else:

                try:

                    record_cure(batch)

                    st.success(
                        f"✅ Recorded {batch}"
                    )

                except sqlite3.IntegrityError:

                    st.error(
                        "Batch already exists."
                    )

    st.divider()

    st.subheader("Last 10 Scans")

    recent = load_recent_scans()

    st.dataframe(
        recent,
        use_container_width=True,
        hide_index=True
    )

# =====================================================
# Remove Material From Dashboard
# =====================================================
elif page == "Remove Material":

    st.header("Remove Material")

    df = load_batches()

    if df.empty:

        st.info(
            "No active batches found."
        )

    else:

        now = datetime.now()

        df["cure_time"] = pd.to_datetime(
            df["cure_time"]
        )

        df["Age Hours"] = (
            (
                now - df["cure_time"]
            ).dt.total_seconds()
            / 3600
        ).round(2)

        df["Status"] = (
            df["Age Hours"]
            .apply(get_status)
        )

        st.subheader(
            "Active Material"
        )

        st.dataframe(
            df[
                [
                    "batch_id",
                    "Age Hours",
                    "Status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        batch_list = sorted(
            df["batch_id"].tolist()
        )

        selected_batches = st.multiselect(
            "Select Batch(es) To Remove",
            batch_list,
            placeholder="Choose one or more batches..."
        )

        if selected_batches:

            st.subheader("Selected Batches")

            st.dataframe(
                df[
                    df["batch_id"].isin(selected_batches)
                ][
                    [
                        "batch_id",
                        "Age Hours",
                        "Status"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        if st.button(
            "Remove Selected Batches",
            type="primary"
        ):

            if len(selected_batches) > 0:

                remove_batches(selected_batches)

                st.success(
                    f"Removed {len(selected_batches)} batch(es) from dashboard."
                )

                st.rerun()

            else:

                st.warning(
                    "Please select at least one batch."
                )

# =====================================================
# DASHBOARD PAGE
# =====================================================

if page == "Dashboard":

    st_autorefresh(
        interval=refresh_seconds * 1000,
        key="dashboard_refresh"
    )

   #st.markdown(
    #f"""
    #<meta http-equiv="refresh" content="{refresh_seconds}">
    #""",
    #unsafe_allow_html=True
    #)

    st.header("Dashboard")


    df = load_batches()

    if df.empty:

        st.info(
            "No active batches found."
        )

    else:

        now = datetime.now()

        df["cure_time"] = pd.to_datetime(
            df["cure_time"]
        )

        df["Age Hours"] = (
            (
                now - df["cure_time"]
            ).dt.total_seconds()
            / 3600
        ).round(2)

        df["Status"] = (
            df["Age Hours"]
            .apply(get_status)
        )

        df["Countdown"] = (
            df["Age Hours"]
            .apply(get_countdown)
        )

        too_fresh = len(
            df[df["Status"] == "🟡 TOO FRESH"]
        )

        ready = len(
            df[df["Status"] == "🟢 READY"]
        )

        expired = len(
            df[df["Status"] == "🔴 EXPIRED"]
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "🟡 Too Fresh",
            too_fresh
        )

        c2.metric(
            "🟢 Ready",
            ready
        )

        c3.metric(
            "🔴 Expired",
            expired
        )

        if expired > 0:

            st.error(
                f"🚨 {expired} EXPIRED BATCH(ES) REQUIRE IMMEDIATE ACTION"
            )

        else:

            st.success(
                "✅ No expired batches."
            )

        status_order = {
            "🔴 EXPIRED": 1,
            "🟡 TOO FRESH": 2,
            "🟢 READY": 3
        }

        df["Sort"] = (
            df["Status"]
            .map(status_order)
        )

        df = df.sort_values(
            ["Sort", "Age Hours"],
            ascending=[True, False]
        )

        st.subheader("Current Material Status")

        st.dataframe(
            df[
                [
                    "batch_id",
                    "cure_time",
                    "Age Hours",
                    "Countdown",
                    "Status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )
