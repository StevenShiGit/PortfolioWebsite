from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import datetime
from appointments import add_appt

def start_selenium(driver):
    driver.get("https://70.25.53.197:8443/oscar/index.jsp")
    driver.maximize_window()
    wait = WebDriverWait(driver, 5)
    return wait


def login(wait, driver):
    try:
        advanced_button = wait.until(EC.visibility_of_element_located((By.ID, "details-button")))
        advanced_button.click()

        proceed_link = wait.until(EC.visibility_of_element_located((By.ID, "proceed-link")))
        proceed_link.click()
    except:
        print("no privacy error")
    username = driver.find_element(by=By.XPATH, value="//*[@id='loginText']/form/input")
    password = driver.find_element(by=By.XPATH, value="//*[@id='loginText']/form/input[2]")
    passcode = driver.find_element(by=By.XPATH, value="//*[@id='loginText']/form/input[4]")
    submit = driver.find_element(by=By.XPATH, value="//*[@id='loginText']/form/input[3]")
    username.send_keys("Oul") # change login
    password.send_keys("Oul12345!") # change login
    passcode.send_keys("2023") # change passcode
    submit.click()
    return


def add_appts_from_oscar(db, wait, driver):
    next_date = datetime.datetime.now() + datetime.timedelta(days=1)
    date = next_date.strftime("%Y-%m-%d")
    print('get_appointments date:', date)
    providers = ["017884", "56", "79", "019039", "020031"]
    for no in providers:
        url = "https://70.25.53.197:8443/oscar/ws/rs/schedule/" + no + "/day/" + date
        driver.get(url)
        add_appt(db, driver.find_element(by=By.XPATH, value="html/body/pre").get_attribute("innerHTML"))
    return


def add_oscar_appts_to_db(db):
    driver = webdriver.Chrome()
    wait = start_selenium(driver)
    login(wait, driver)
    add_appts_from_oscar(db, wait, driver)