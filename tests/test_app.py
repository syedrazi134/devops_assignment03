import os
import time

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

APP_URL = os.getenv("APP_URL", "http://notes-app:5000")


@pytest.fixture(scope="session")
def driver():
    opts = Options()
    opts.binary_location = "/usr/bin/chromium"
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
                "--disable-gpu", "--window-size=1280,800"):
        opts.add_argument(arg)
    d = webdriver.Chrome(service=Service("/usr/bin/chromedriver"), options=opts)
    d.implicitly_wait(5)
    yield d
    d.quit()


def test_home_page_loads(driver):
    driver.get(APP_URL)
    assert "Notes App" in driver.title
    assert driver.find_element(By.ID, "heading").text == "Notes App"


def test_add_note_appears_in_list(driver):
    note = f"selenium-note-{int(time.time())}"
    driver.get(APP_URL)
    driver.find_element(By.ID, "note-input").send_keys(note)
    driver.find_element(By.ID, "add-btn").click()
    WebDriverWait(driver, 10).until(
        EC.text_to_be_present_in_element((By.ID, "notes"), note)
    )
    assert note in driver.find_element(By.ID, "notes").text


def test_note_persists_in_database(driver):
    note = f"persist-note-{int(time.time())}"
    driver.get(APP_URL)
    driver.find_element(By.ID, "note-input").send_keys(note)
    driver.find_element(By.ID, "add-btn").click()
    driver.get(APP_URL)  # fresh page load -> data must come from the DB
    assert note in driver.find_element(By.ID, "notes").text
