# app_streamlit.py
import streamlit as st
from scraper import (
    fetch_case_details, fetch_highcourt_case_details,
    parse_case_from_html, download_pdf,
    fetch_causelist_pdf, parse_causelist_pdf_for_case,
    get_captcha_screenshot
)
from db import init_db, save_query, save_document
import os, datetime

# Initialize database
init_db()

st.set_page_config(page_title="Court Case Fetcher", layout="centered")
st.title("Court Case Fetcher & Judgment Downloader")

# Hardcoded options for states and districts
states = ["Andhra Pradesh", "Telangana", "Delhi", "Maharashtra", "Karnataka", "Tamil Nadu", "Kerala", "Uttar Pradesh", "Madhya Pradesh", "Rajasthan", "Gujarat", "West Bengal"]
districts = {
    "Andhra Pradesh": ["Guntur", "Krishna", "Visakhapatnam", "Chittoor"],
    "Telangana": ["Hyderabad", "Ranga Reddy", "Medak"],
    # Add more states/districts as needed
}
high_courts = ["High Court of Andhra Pradesh", "High Court of Judicature at Hyderabad", "Delhi High Court", "Bombay High Court"]

# Sidebar selection
st.sidebar.header("Court Selection")
court_level = st.sidebar.radio("Court Level", ["District Court", "High Court"])
if court_level == "District Court":
    state = st.sidebar.selectbox("State", states)
    district = st.sidebar.selectbox("District", districts.get(state, []))
    high_court = None
else:
    high_court = st.sidebar.selectbox("High Court", high_courts)
    state = district = None

# ------------------ Case Lookup Form ------------------
with st.form("case_lookup"):
    case_types = ["Criminal Cases", "Civil Suit", "Original Suit", "Execution Application", "Appeal", "Revision"]
    case_type = st.selectbox("Case Type", case_types)
    case_number = st.text_input("Case Number (e.g., 1234)")
    year = st.selectbox("Year", [str(y) for y in range(2000, datetime.datetime.now().year + 1)])

    if st.form_submit_button("Refresh CAPTCHA Image"):
        url = 'https://hcservices.ecourts.gov.in/ecourtindiaHC/index_highcourt.php' if court_level=="High Court" else 'https://services.ecourts.gov.in/ecourtindia_v6/?p=casestatus/index'
        captcha_path = get_captcha_screenshot(url)
        if captcha_path:
            st.session_state['captcha_path'] = captcha_path
        else:
            st.error("Failed to load CAPTCHA. Check logs.")

    if 'captcha_path' in st.session_state:
        st.image(st.session_state['captcha_path'], caption="CAPTCHA", width=120)
    captcha_text = st.text_input("Enter CAPTCHA")

    submit = st.form_submit_button("Lookup Case")

# ------------------ Fetch & Parse Case ------------------
if submit:
    if not case_number or not captcha_text:
        st.error("Please enter both case number and CAPTCHA")
    else:
        with st.spinner("Fetching case details..."):
            if court_level == "District Court":
                html = fetch_case_details(state, district, case_type, case_number, year, captcha_text)
            else:
                html = fetch_highcourt_case_details(high_court, case_type, case_number, year, captcha_text)
        parsed = parse_case_from_html(html)
        qid = save_query(state or high_court, district or high_court, case_type, case_number, year, html, parsed)
        st.success(f"Saved query id: {qid}")

        if "error" in parsed:
            st.error(parsed["error"])
        else:
            st.subheader("Case Details")
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Parties:** {parsed.get('parties', 'N/A')}")
                st.write(f"**Filing Date:** {parsed.get('filing_date', 'N/A')}")
            with col2:
                st.write(f"**Next Hearing:** {parsed.get('next_hearing_date', 'N/A')}")
                st.write(f"**Status:** {parsed.get('status', 'N/A')}")

            # Judgment/Order PDFs
            if parsed.get("judgment_links"):
                st.markdown("**Judgment / Orders**")
                for idx, link in enumerate(parsed["judgment_links"][:5]):
                    st.write(link)
                    if st.button(f"Download {idx+1}", key=f"dl{idx}"):
                        path = download_pdf(link, f"{case_type}_{case_number}")
                        if path:
                            save_document(qid, path, link)
                            st.success(f"Downloaded: {os.path.basename(path)}")
                            with open(path, "rb") as f:
                                st.download_button("Save File", f.read(), os.path.basename(path), key=f"save{idx}")
                        else:
                            st.error("Download failed")
            else:
                st.warning("No PDFs found for this case")

# ------------------ Cause List PDF ------------------
st.write("---")
st.header("Cause List Downloader & Checker")
with st.form("causelist"):
    court_complex = st.selectbox("Court Complex", districts.get(state, []) if court_level=="District Court" else [high_court])
    cl_date = st.date_input("Date", datetime.date.today())

    if st.form_submit_button("Refresh CAPTCHA for Cause List"):
        url = 'https://services.ecourts.gov.in/ecourtindia_v6/?p=cause_list/index'
        captcha_path = get_captcha_screenshot(url)
        if captcha_path:
            st.session_state['cl_captcha_path'] = captcha_path
        else:
            st.error("Failed to load CAPTCHA for cause list")

    if 'cl_captcha_path' in st.session_state:
        st.image(st.session_state['cl_captcha_path'], caption="CAPTCHA for Cause List", width=120)
    cl_captcha = st.text_input("Enter CAPTCHA for Cause List")

    cl_submit = st.form_submit_button("Download PDF")

if cl_submit:
    date_str = cl_date.strftime("%d-%m-%Y")
    with st.spinner("Fetching cause list PDF..."):
        pdf_url = fetch_causelist_pdf(state, district, court_complex, date_str, cl_captcha)
    if pdf_url:
        path = download_pdf(pdf_url, f"causelist_{date_str}")
        if path:
            st.success(f"Downloaded: {os.path.basename(path)}")
            with open(path, "rb") as f:
                st.download_button("Save PDF", f.read(), os.path.basename(path))
        else:
            st.error("Failed to download PDF")
    else:
        st.error("No PDF found")

# ------------------ Check Case in PDF ------------------
cl_case = st.text_input("Case number to check in PDF")
cl_pdf = st.file_uploader("Upload PDF", type=["pdf"])
if st.button("Check Case in PDF"):
    if cl_case and cl_pdf:
        tmp_path = f"data/downloads/{cl_pdf.name}"
        os.makedirs(os.path.dirname(tmp_path), exist_ok=True)
        with open(tmp_path, "wb") as f:
            f.write(cl_pdf.getbuffer())
        found, text = parse_causelist_pdf_for_case(tmp_path, cl_case)
        if found:
            st.success(f"FOUND! Snippet: {text[:500]}")
        else:
            st.info("Case not found in uploaded PDF")
