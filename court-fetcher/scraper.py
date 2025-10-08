import requests
from bs4 import BeautifulSoup
import os
import re
import time
from urllib.parse import urljoin
from pdfminer.high_level import extract_text
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# -----------------------------
# CONFIG
# -----------------------------
DOWNLOAD_DIR = "data/downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100 Safari/537.36"
}

# -----------------------------
# GENERIC FETCH
# -----------------------------
def generic_fetch(url, method="GET", params=None, data=None, headers=None, session=None, timeout=20):
    headers = headers or HEADERS
    s = session or requests.Session()
    if method.upper() == "GET":
        r = s.get(url, params=params, headers=headers, timeout=timeout)
    else:
        r = s.post(url, data=data, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.text

# -----------------------------
# PARSE CASE HTML
# -----------------------------
def parse_case_from_html(html):
    soup = BeautifulSoup(html, "html.parser")
    data = {
        "parties": None,
        "filing_date": None,
        "next_hearing_date": None,
        "status": None,
        "judgment_links": []
    }

    text = soup.get_text(separator="\n", strip=True).lower()

    # Error cases
    if "invalid captcha" in text or "no record" in text:
        data["error"] = "No case found or invalid captcha"
        return data

    # Parties
    pet = soup.find("td", string=re.compile("Petitioner", re.I))
    resp = soup.find("td", string=re.compile("Respondent", re.I))
    if pet and resp:
        data["parties"] = f"{pet.find_next('td').text.strip()} vs {resp.find_next('td').text.strip()}"

    # Filing Date
    filing = soup.find("td", string=re.compile("Filing Date", re.I))
    if filing:
        data["filing_date"] = filing.find_next("td").text.strip()

    # Next Hearing
    next_hearing = soup.find("td", string=re.compile("Next Hearing Date", re.I))
    if next_hearing:
        data["next_hearing_date"] = next_hearing.find_next("td").text.strip()

    # Status
    status = soup.find("td", string=re.compile("Case Status", re.I))
    if status:
        data["status"] = status.find_next("td").text.strip()

    # Judgment Links
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if ".pdf" in href.lower() or "judgment" in href.lower() or "order" in href.lower():
            full = urljoin("https://services.ecourts.gov.in", href)
            data["judgment_links"].append(full)

    return data

# -----------------------------
# PDF DOWNLOAD & PARSE
# -----------------------------
def download_pdf(url, prefix="judgment"):
    local_name = prefix + "_" + os.path.basename(url.split("?")[0])
    if not local_name.lower().endswith(".pdf"):
        local_name += ".pdf"
    path = os.path.join(DOWNLOAD_DIR, local_name)
    try:
        with requests.get(url, stream=True, headers=HEADERS, timeout=30) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        return path
    except Exception as e:
        print("Download error:", e)
        return None

def parse_causelist_pdf_for_case(pdf_path, case_number):
    try:
        text = extract_text(pdf_path)
    except Exception as e:
        print("PDF text extraction failed:", e)
        return False, None

    norm = re.sub(r"\s+", "", text).lower()
    cand = re.sub(r"\s+", "", case_number).lower()
    found = cand in norm
    return found, text if found else None

# -----------------------------
# CAPTCHA HANDLING
# -----------------------------
def get_captcha_screenshot(url):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=options)
    try:
        driver.get(url)
        time.sleep(3)
        captcha_ids = ["captcha_image", "captchaimage", "secimg"]
        captcha_elem = None
        for cid in captcha_ids:
            try:
                captcha_elem = driver.find_element(By.ID, cid)
                if captcha_elem:
                    break
            except:
                continue
        if not captcha_elem:
            print("No CAPTCHA image found.")
            return None
        path = "data/captcha.png"
        captcha_elem.screenshot(path)
        return path if os.path.exists(path) else None
    except Exception as e:
        print("CAPTCHA screenshot error:", e)
        return None
    finally:
        driver.quit()

# -----------------------------
# FETCH CASE DETAILS
# -----------------------------
def fetch_case_details(state, district, case_type, case_number, year, captcha_text):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=options)
    try:
        driver.get("https://services.ecourts.gov.in/ecourtindia_v6/?p=casestatus/index")
        wait = WebDriverWait(driver, 10)

        Select(wait.until(EC.element_to_be_clickable((By.ID, "state_cd")))).select_by_visible_text(state)
        time.sleep(1)
        Select(wait.until(EC.element_to_be_clickable((By.ID, "district_cd")))).select_by_visible_text(district)
        time.sleep(1)
        Select(driver.find_element(By.ID, "case_type")).select_by_visible_text(case_type)
        time.sleep(1)

        driver.find_element(By.ID, "case_no").send_keys(case_number)
        Select(driver.find_element(By.ID, "case_year")).select_by_visible_text(year)

        driver.find_element(By.ID, "captcha").send_keys(captcha_text)
        driver.find_element(By.ID, "btn_search").click()
        time.sleep(5)

        return driver.page_source
    except Exception as e:
        return f"<html><body>Error: {str(e)}</body></html>"
    finally:
        driver.quit()

# -----------------------------
# FETCH HIGH COURT CASE DETAILS
# -----------------------------
def fetch_highcourt_case_details(high_court, case_type, case_number, year, captcha_text):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=options)
    try:
        driver.get("https://hcservices.ecourts.gov.in/ecourtindiaHC/index_highcourt.php")
        wait = WebDriverWait(driver, 10)

        Select(wait.until(EC.element_to_be_clickable((By.ID, "state_cd")))).select_by_visible_text(high_court)
        Select(driver.find_element(By.ID, "case_type")).select_by_visible_text(case_type)

        driver.find_element(By.ID, "case_no").send_keys(case_number)
        Select(driver.find_element(By.ID, "case_year")).select_by_visible_text(year)

        driver.find_element(By.ID, "captcha").send_keys(captcha_text)
        driver.find_element(By.ID, "btn_search").click()
        time.sleep(5)

        return driver.page_source
    except Exception as e:
        return f"<html><body>Error: {str(e)}</body></html>"
    finally:
        driver.quit()

# -----------------------------
# FETCH CAUSE LIST PDF
# -----------------------------
def fetch_causelist_pdf(state, district, court_complex, date_str, captcha_text):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(service=ChromeService(ChromeDriverManager().install()), options=options)
    try:
        driver.get("https://services.ecourts.gov.in/ecourtindia_v6/?p=cause_list/index")
        wait = WebDriverWait(driver, 10)

        Select(wait.until(EC.element_to_be_clickable((By.ID, "state_cd")))).select_by_visible_text(state)
        time.sleep(1)
        Select(wait.until(EC.element_to_be_clickable((By.ID, "district_cd")))).select_by_visible_text(district)
        time.sleep(1)
        Select(driver.find_element(By.ID, "court_complex_cd")).select_by_visible_text(court_complex)

        driver.find_element(By.ID, "cause_date").send_keys(date_str)
        driver.find_element(By.ID, "captcha").send_keys(captcha_text)
        driver.find_element(By.ID, "btn_submit").click()
        time.sleep(5)

        soup = BeautifulSoup(driver.page_source, "html.parser")
        for a in soup.find_all("a", href=True):
            if "pdf" in a["href"].lower():
                return urljoin("https://services.ecourts.gov.in/ecourtindia_v6/", a["href"])
        return None
    except Exception as e:
        print("Causelist fetch error:", e)
        return None
    finally:
        driver.quit()

def fetch_highcourt_causelist_pdf(high_court, date_str, captcha_text):
    # TODO: implement similar to fetch_causelist_pdf for HC
    return None
