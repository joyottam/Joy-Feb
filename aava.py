import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException
import time

# Utility functions for precondition checks and common actions
def login_user(driver, username, password):
    driver.get("https://pjm-app.example.com/login")
    driver.find_element(By.ID, "username").send_keys(username)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.ID, "loginBtn").click()
    # Wait for dashboard to load
    time.sleep(2)
    assert "Dashboard" in driver.title

def check_balance(driver, min_balance):
    driver.get("https://pjm-app.example.com/account")
    balance_elem = driver.find_element(By.ID, "balance")
    balance = float(balance_elem.text.replace("$", ""))
    assert balance >= min_balance

def check_email_inbox(driver, email_subject):
    driver.get("https://pjm-app.example.com/email")
    inbox = driver.find_elements(By.CLASS_NAME, "email-subject")
    subjects = [e.text for e in inbox]
    assert email_subject in subjects

def access_audit_logs(driver, search_term):
    driver.get("https://pjm-app.example.com/audit-logs")
    search_box = driver.find_element(By.ID, "search")
    search_box.send_keys(search_term)
    driver.find_element(By.ID, "searchBtn").click()
    time.sleep(1)
    logs = driver.find_elements(By.CLASS_NAME, "log-entry")
    return any(search_term in log.text for log in logs)

@pytest.fixture(scope="function")
def driver():
    driver = webdriver.Chrome()
    yield driver
    driver.quit()

# TC-001: Verify Payment Authorization Timeout
def test_payment_authorization_timeout(driver):
    """
    Preconditions: User is logged in and has sufficient balance
    Steps:
      1. Initiate payment transaction
      2. Wait for 10 minutes without completing authorization
      3. Observe system response
    Expected Result: System displays timeout message and cancels transaction
    """
    login_user(driver, "testuser", "securepassword")
    check_balance(driver, min_balance=100.0)
    driver.get("https://pjm-app.example.com/payments")
    driver.find_element(By.ID, "initiatePaymentBtn").click()
    # Simulate waiting for authorization timeout (use reduced wait for test)
    time.sleep(2)  # Replace with time.sleep(600) for real scenario
    try:
        timeout_msg = driver.find_element(By.ID, "timeoutMessage")
        assert "timeout" in timeout_msg.text.lower()
        status = driver.find_element(By.ID, "transactionStatus").text
        assert status.lower() == "cancelled"
    except NoSuchElementException:
        pytest.fail("Timeout message or cancelled status not found")

# TC-002: Validate Timeout Notification Email
def test_timeout_notification_email(driver):
    """
    Preconditions: User email is configured
    Steps:
      1. Initiate payment
      2. Allow authorization to timeout
      3. Check user's email inbox
    Expected Result: User receives timeout notification email
    """
    login_user(driver, "testuser", "securepassword")
    driver.get("https://pjm-app.example.com/payments")
    driver.find_element(By.ID, "initiatePaymentBtn").click()
    time.sleep(2)  # Simulate timeout
    # Assume backend triggers email; check inbox
    check_email_inbox(driver, email_subject="Payment Authorization Timeout")

# TC-003: Check Transaction Status After Timeout
def test_transaction_status_after_timeout(driver):
    """
    Preconditions: Payment authorization initiated
    Steps:
      1. Start payment authorization
      2. Let timeout occur
      3. Navigate to transaction history
    Expected Result: Transaction status is 'Cancelled' due to timeout
    """
    login_user(driver, "testuser", "securepassword")
    driver.get("https://pjm-app.example.com/payments")
    driver.find_element(By.ID, "initiatePaymentBtn").click()
    time.sleep(2)  # Simulate timeout
    driver.get("https://pjm-app.example.com/transactions")
    try:
        txn_row = driver.find_element(By.XPATH, "//tr[td[contains(text(),'Authorization Timeout')]]")
        status = txn_row.find_element(By.CLASS_NAME, "status").text
        assert status.lower() == "cancelled"
    except NoSuchElementException:
        pytest.fail("Transaction with timeout not found or status incorrect")

# TC-004: Ensure No Funds Deducted on Timeout
def test_no_funds_deducted_on_timeout(driver):
    """
    Preconditions: User has sufficient balance
    Steps:
      1. Attempt payment
      2. Wait for authorization timeout
      3. Check account balance
    Expected Result: No funds are deducted from account
    """
    login_user(driver, "testuser", "securepassword")
    check_balance(driver, min_balance=100.0)
    driver.get("https://pjm-app.example.com/account")
    initial_balance = float(driver.find_element(By.ID, "balance").text.replace("$", ""))
    driver.get("https://pjm-app.example.com/payments")
    driver.find_element(By.ID, "initiatePaymentBtn").click()
    time.sleep(2)  # Simulate timeout
    driver.get("https://pjm-app.example.com/account")
    final_balance = float(driver.find_element(By.ID, "balance").text.replace("$", ""))
    assert final_balance == initial_balance, "Funds were deducted despite timeout"

# TC-005: Verify Audit Logging of Timeout Events
def test_audit_logging_of_timeout_events(driver):
    """
    Preconditions: Audit logging enabled
    Steps:
      1. Trigger payment authorization timeout
      2. Access audit logs
      3. Search for timeout event
    Expected Result: Timeout event is recorded in audit logs
    """
    login_user(driver, "testuser", "securepassword")
    driver.get("https://pjm-app.example.com/payments")
    driver.find_element(By.ID, "initiatePaymentBtn").click()
    time.sleep(2)  # Simulate timeout
    assert access_audit_logs(driver, search_term="Authorization Timeout"), "Timeout event not found in audit logs"

# End of test scripts
