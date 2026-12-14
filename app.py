"""Streamlit user interface. Run with: streamlit run app.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from src.database import initialize_database
from src.auth import register_user, login_user, ensure_demo_admin
from src.services import (add_resource, list_resources, search_resource, deactivate_resource,
                           create_booking, cancel_booking, list_bookings)
from src.analytics import booking_dataframe, resource_summary

st.set_page_config(page_title="Smart Campus Resource Manager", page_icon="🏫", layout="wide")
initialize_database(); ensure_demo_admin()

if "user" not in st.session_state:
    st.session_state.user = None

st.title("🏫 Smart Campus Resource Management System")
st.caption("Manage campus rooms, labs and facilities with conflict-aware bookings and usage analytics.")

if st.session_state.user is None:
    login_tab, register_tab = st.tabs(["Login", "Create student account"])
    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)
        if submitted:
            user = login_user(email, password)
            if user:
                st.session_state.user = user; st.rerun()
            else:
                st.error("Incorrect email or password.")
        st.info("Demo admin: admin@campus.local  |  Password: ChangeMe123!  (change this before sharing/deployment)")
    with register_tab:
        with st.form("register_form"):
            name = st.text_input("Full name")
            new_email = st.text_input("College email")
            new_password = st.text_input("Password (minimum 8 characters)", type="password")
            create = st.form_submit_button("Register", use_container_width=True)
        if create:
            try:
                register_user(name, new_email, new_password)
                st.success("Account created. Please log in.")
            except ValueError as exc:
                st.error(str(exc))
    st.stop()

user = st.session_state.user
with st.sidebar:
    st.write(f"Signed in as **{user['name']}**")
    st.caption(user["role"].title())
    if st.button("Logout", use_container_width=True):
        st.session_state.user = None; st.rerun()
    page = st.radio("Navigation", ["Resources", "Book a resource", "My bookings", "Analytics"] + (["Admin panel"] if user["role"] == "admin" else []))

if page == "Resources":
    st.subheader("Campus resources")
    resources = list_resources()
    if resources:
        st.dataframe(pd.DataFrame(resources)[["code", "name", "resource_type", "capacity", "location"]], use_container_width=True, hide_index=True)
    else: st.info("No active resources available.")
    with st.expander("Search a resource"):
        query = st.text_input("Enter exact resource code or name")
        method = st.selectbox("Search method", ["linear", "binary"])
        if st.button("Search"):
            result = search_resource(query, method)
            st.success(result) if result else st.warning("No matching resource found.")

elif page == "Book a resource":
    st.subheader("Create a booking")
    resources = list_resources()
    if not resources: st.warning("No active resources are available.")
    else:
        labels = {f"{r['code']} — {r['name']} (capacity {r['capacity']})": r["resource_id"] for r in resources}
        with st.form("booking_form"):
            selected = st.selectbox("Resource", list(labels))
            booking_date = st.date_input("Booking date")
            c1, c2 = st.columns(2)
            start = c1.time_input("Start time", value=pd.Timestamp("09:00").time(), step=900)
            end = c2.time_input("End time", value=pd.Timestamp("10:00").time(), step=900)
            purpose = st.text_input("Purpose")
            submit = st.form_submit_button("Confirm booking", use_container_width=True)
        if submit:
            try:
                booking_id = create_booking(labels[selected], user["user_id"], booking_date.isoformat(), start.strftime("%H:%M"), end.strftime("%H:%M"), purpose)
                st.success(f"Booking confirmed. Your booking ID is **{booking_id}**.")
            except ValueError as exc: st.error(str(exc))

elif page == "My bookings":
    st.subheader("My booking history")
    rows = list_bookings(user_id=user["user_id"])
    if rows:
        st.dataframe(pd.DataFrame(rows)[["booking_id", "resource_code", "resource_name", "booking_date", "start_time", "end_time", "purpose", "status"]], use_container_width=True, hide_index=True)
        active = [r for r in rows if r["status"] == "confirmed"]
        if active:
            selected = st.selectbox("Select a confirmed booking to cancel", active, format_func=lambda r: f"#{r['booking_id']} — {r['resource_name']} — {r['booking_date']}")
            if st.button("Cancel selected booking"):
                try:
                    cancel_booking(selected["booking_id"], user_id=user["user_id"])
                    st.success("Booking cancelled; history has been retained."); st.rerun()
                except (ValueError, PermissionError) as exc: st.error(str(exc))
    else: st.info("You have not made any bookings yet.")

elif page == "Analytics":
    st.subheader("Resource usage analytics")
    df = booking_dataframe(); summary = resource_summary()
    total = len(df[df["status"] == "confirmed"]) if not df.empty else 0
    c1,c2,c3 = st.columns(3)
    c1.metric("Active bookings", total); c2.metric("Active resources", len(summary)); c3.metric("Cancelled bookings", int((df["status"] == "cancelled").sum()) if not df.empty else 0)
    st.write("#### Bookings and booked hours by resource")
    st.dataframe(summary, use_container_width=True, hide_index=True)
    if not summary.empty:
        fig, ax = plt.subplots(figsize=(9,4)); ax.bar(summary["name"], summary["confirmed_bookings"]); ax.set_ylabel("Confirmed bookings"); ax.set_title("Bookings by resource"); ax.tick_params(axis="x", rotation=25); fig.tight_layout(); st.pyplot(fig); plt.close(fig)
    if not df.empty:
        confirmed = df[df["status"] == "confirmed"]
        if not confirmed.empty:
            by_day = confirmed.groupby("booking_date").size().reset_index(name="bookings")
            st.line_chart(by_day.set_index("booking_date"))
        st.download_button("Download booking data (CSV)", df.to_csv(index=False).encode("utf-8"), "campus_bookings.csv", "text/csv")
    st.caption("Booked hours are summed from confirmed booking time slots. This is not a percentage utilization rate because total available operating hours are not configured.")

elif page == "Admin panel":
    st.subheader("Administrator controls")
    with st.expander("Add a campus resource", expanded=True):
        with st.form("resource_form"):
            code = st.text_input("Resource code")
            name = st.text_input("Resource name")
            kind = st.selectbox("Resource type", ["Classroom", "Computer Lab", "Laboratory", "Seminar Hall", "Auditorium", "Sports Facility", "Other"])
            capacity = st.number_input("Capacity", min_value=1, value=30, step=1)
            location = st.text_input("Location / block")
            add = st.form_submit_button("Add resource")
        if add:
            try: add_resource(code, name, kind, capacity, location); st.success("Resource added."); st.rerun()
            except ValueError as exc: st.error(str(exc))
    st.write("#### Deactivate a resource")
    resources = list_resources()
    if resources:
        choice = st.selectbox("Choose resource", resources, format_func=lambda r: f"{r['code']} — {r['name']}")
        if st.button("Deactivate selected resource"):
            try: deactivate_resource(choice["resource_id"]); st.success("Resource deactivated."); st.rerun()
            except ValueError as exc: st.error(str(exc))
    st.write("#### All campus bookings")
    all_rows = list_bookings()
    if all_rows:
        st.dataframe(pd.DataFrame(all_rows), use_container_width=True, hide_index=True)
        active = [r for r in all_rows if r["status"] == "confirmed"]
        if active:
            selected = st.selectbox("Admin cancellation", active, format_func=lambda r: f"#{r['booking_id']} — {r['resource_name']} — {r['booking_date']}")
            if st.button("Cancel booking as administrator"):
                cancel_booking(selected["booking_id"], admin=True); st.success("Booking cancelled."); st.rerun()
