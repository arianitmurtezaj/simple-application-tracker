import sqlite3
from datetime import date

import streamlit as st

import ai
import database
import job_page

status_colors = {
    "Saved": "gray",
    "Applied": "blue",
    "Invited to interview": "violet",
    "Job offer": "green",
    "Rejected": "red",
}
statuses = list(status_colors)


def reset_job():
    st.session_state["job"] = None


def suggest_job(text: str, url: str):
    with st.spinner("Reading…"):
        job = ai.extract_job(text)

    if job is None:
        st.warning(
            "Could not extract job details. Check that Ollama is running or choose Manual."
        )
    else:
        job["job_url"] = url

    st.session_state["job"] = job


def application_form(data: dict):
    app_id = data.get("id")
    current_status = data.get("status", "Saved")

    with st.form(f"form_{app_id}", border=False):
        company = st.text_input("Company", data.get("company", "")).strip()
        title = st.text_input("Job title", data.get("title", "")).strip()
        left, right = st.columns(2)
        status = left.selectbox(
            "Status", statuses, index=statuses.index(current_status)
        )
        deadline = right.date_input(
            "Application deadline", value=data.get("deadline"), format="DD/MM/YYYY"
        )

        job_url = data.get("job_url", "")
        if app_id is not None or not job_url or not job_page.valid_link(job_url):
            job_url = st.text_input("Job posting URL", job_url).strip()

        notes = st.text_area("My notes", data.get("notes", ""))
        submitted = st.form_submit_button("Save application", type="primary")

    if not submitted:
        return

    if not company or not title:
        st.error("Enter the company and job title.")
        return

    if job_url and not job_page.valid_link(job_url):
        st.error(
            "Enter a valid URL starting with https:// or http://, or leave this field blank."
        )
        return

    if deadline:
        deadline = deadline.isoformat()

    try:
        if app_id is None:
            database.add_application(company, title, status, deadline, job_url, notes)
        else:
            database.update_application(
                app_id, company, title, status, deadline, job_url, notes
            )
    except sqlite3.Error:
        st.error("Could not save your application. Please try again in a moment.")
        return

    st.session_state["message"] = f"Saved your application to {company}."
    st.rerun()


@st.dialog("New application", width=580, on_dismiss="rerun")
def new_application():
    mode = st.radio("Entry method", ["Manual", "Automatic"], horizontal=True)
    if mode == "Manual":
        reset_job()
        application_form({})
        return

    url = st.text_input(
        "Job posting URL",
        placeholder="https://...",
        on_change=reset_job,
    ).strip()

    if st.button("Autofill", type="primary"):
        reset_job()
        if not url.lower().startswith("https://"):
            st.warning("Enter a job posting URL starting with https://")
        else:
            with st.spinner("Fetching the job posting..."):
                text = job_page.get_job_text(url)

            if text:
                suggest_job(text, url)
            else:
                st.warning(
                    "Could not fetch the job posting. Paste the text below or choose Manual."
                )

    with st.expander("Paste the job description instead"):
        text = st.text_area("Job description", on_change=reset_job)
        if st.button("Extract details with AI", disabled=not text.strip()):
            suggest_job(text, url)

    if st.session_state.get("job"):
        st.caption("Review the details before saving.")
        application_form(st.session_state["job"])


@st.dialog("View and edit application", width=580, on_dismiss="rerun")
def edit_application(data: dict):
    application_form(data)
    with st.expander("Delete application"):
        confirm = st.checkbox("Confirm deletion")
        if st.button("Delete application", disabled=not confirm):
            try:
                database.delete_application(data["id"])
            except sqlite3.Error:
                st.error(
                    "Could not delete the application. Please try again in a moment."
                )
                return
            st.session_state["message"] = "Application deleted."
            st.rerun()


def show_metrics(applications: list):
    # The totals include all applications, even when the list is filtered.
    current = [app["status"] for app in applications]
    left, right = st.columns(2)
    total, interviews = left.columns(2, wrap=False)
    offers, rejections = right.columns(2, wrap=False)
    total.metric("Total", len(current), icon=":material/work_outline:", border=True)
    interviews.metric(
        "Interviews",
        current.count("Invited to interview"),
        icon=":material/forum:",
        border=True,
    )
    offers.metric(
        "Offers",
        current.count("Job offer"),
        icon=":material/handshake:",
        border=True,
    )
    rejections.metric(
        "Rejections", current.count("Rejected"), icon=":material/cancel:", border=True
    )


def show_deadline(deadline: str, status: str):
    due = date.fromisoformat(deadline)
    days = (due - date.today()).days
    if status == "Saved" and days <= 3:
        if days < 0:
            label = "Deadline passed"
        elif days == 0:
            label = "Due today"
        elif days == 1:
            label = "Due tomorrow"
        else:
            label = f"Due in {days} days"
        st.badge(
            label, icon=":material/schedule:", color="red" if days <= 0 else "orange"
        )
    else:
        st.caption(
            f":material/calendar_today: Deadline {due:%d/%m/%Y}", width="content"
        )


def show_card(app: sqlite3.Row):
    with st.container(border=True, gap="xsmall"):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.subheader(app["company"], anchor=False, width="content")
            st.space("stretch")
            st.badge(app["status"], color=status_colors[app["status"]])
        st.write(app["title"])

        with st.container(horizontal=True, vertical_alignment="center"):
            if app["deadline"]:
                show_deadline(app["deadline"], app["status"])
            st.space("stretch")
            link = app["job_url"]
            if link and job_page.valid_link(link):
                st.link_button(
                    "View posting",
                    link,
                    icon=":material/open_in_new:",
                    type="tertiary",
                    key=f"link_{app['id']}",
                )
            if st.button(
                "View and edit", icon=":material/edit:", key=f"edit_{app['id']}"
            ):
                edit_application(dict(app))


st.set_page_config(page_title="Application Tracker", page_icon=":material/work:")
try:
    database.create_table()
    applications = database.get_applications()
except sqlite3.Error:
    st.error(
        "Could not open the database. Check access to applications.db and try again."
    )
    st.stop()

with st.container(horizontal=True, vertical_alignment="center"):
    st.header("Application Tracker", anchor=False, width="content")
    st.space("stretch")
    if st.button("New application", icon=":material/add:", type="primary"):
        reset_job()
        new_application()

if "message" in st.session_state:
    st.toast(st.session_state.pop("message"))

show_metrics(applications)
st.subheader("My applications", anchor=False)
search_box, status_box = st.columns([2, 1])
search = search_box.text_input(
    "Search",
    placeholder="Search by company or job title",
    type="search",
    live=True,
    label_visibility="collapsed",
)
search = search.strip().lower()
selected = status_box.selectbox(
    "Filter by status", ["All statuses"] + statuses, label_visibility="collapsed"
)

matches = []
for app in applications:
    if selected != "All statuses" and app["status"] != selected:
        continue
    if search in app["company"].lower() or search in app["title"].lower():
        matches.append(app)

if not applications:
    st.info(
        "Select New application to enter job details manually or paste a job posting URL."
    )
elif not matches:
    st.info("No matching applications. Try a different search or status.")
else:
    if search or selected != "All statuses":
        st.caption(f"Showing {len(matches)} of {len(applications)}")
    for app in matches:
        show_card(app)
