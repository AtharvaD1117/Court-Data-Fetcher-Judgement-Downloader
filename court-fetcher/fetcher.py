from selenium.webdriver.support.ui import Select

state_select = Select(driver.find_element(By.ID, "state_cd"))
state_select.select_by_visible_text(state)

district_select = Select(driver.find_element(By.ID, "district_cd"))
district_select.select_by_visible_text(district)

case_type_select = Select(driver.find_element(By.ID, "case_type"))
case_type_select.select_by_visible_text(case_type)

driver.find_element(By.ID, "case_no").send_keys(case_number)

year_select = Select(driver.find_element(By.ID, "case_year"))
year_select.select_by_visible_text(year)

driver.find_element(By.ID, "captcha").send_keys(captcha_text)
driver.find_element(By.ID, "btn_search").click()
