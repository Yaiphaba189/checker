import ssl
import socket
import requests
import csv
import os
from datetime import datetime
from urllib.parse import urlparse
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.safari.options import Options as SafariOptions
from webdriver_manager.chrome import ChromeDriverManager


def load_urls_from_csv(csv_file="urls.csv"):
    """Load URLs from a CSV file. Returns list of URLs."""
    urls = []
    try:
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            # Skip header if present
            header = next(reader, None)
            if header and header[0].lower() not in ['url', 'urls', 'website']:
                # No header, this is the first URL
                urls.append(header[0].strip())
            
            for row in reader:
                if row and row[0].strip():  # Skip empty rows
                    urls.append(row[0].strip())
    except FileNotFoundError:
        print(f"Warning: {csv_file} not found. Using default URLs.\n")
        # Fallback to default URLs
        urls = [
            "https://www.socialwelfare.mn.gov.in/en/",
            "https://artnculturemanipur.mn.gov.in/en/",
            "https://dcimanipur.gov.in/",
            "https://rtidcimanipur.mn.gov.in/"
        ]
    return urls


# List of URLs to check (loaded from CSV)
URLS = load_urls_from_csv()


def check_ssl_expiry(hostname):
    """Return days until SSL expiry, or None if cannot fetch."""
    try:
        # Connect via SSL
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=5) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                ssl_info = ssock.getpeercert()

        # Extract certificate expiry date
        expire_date_str = ssl_info["notAfter"]
        expire_date = datetime.strptime(expire_date_str, "%b %d %H:%M:%S %Y %Z")
        remaining = expire_date - datetime.utcnow()

        return remaining.days

    except Exception:
        # Fallback: Try without verification (e.g. self-signed or invalid chain)
        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            with socket.create_connection((hostname, 443), timeout=5) as sock:
                with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                    der_cert = ssock.getpeercert(binary_form=True)
                    cert = x509.load_der_x509_certificate(der_cert, default_backend())
                    expire_date = cert.not_valid_after
                    # Ensure expire_date is naive for subtraction with utcnow() or make both aware
                    # cert.not_valid_after is usually naive UTC in older cryptography versions, 
                    # or aware UTC in newer. datetime.utcnow() is naive.
                    # Let's handle both.
                    if expire_date.tzinfo is not None:
                         expire_date = expire_date.replace(tzinfo=None)
                    
                    remaining = expire_date - datetime.utcnow()
                    return remaining.days
        except Exception:
            return None


def check_server_status(url, browser="safari"):
    """Check if server is up using Selenium and SSL status.
    
    Args:
        url: The URL to check
        browser: Browser to use - 'safari' or 'chrome' (default: 'safari')
    """
    parsed = urlparse(url)
    hostname = parsed.hostname

    result = {"url": url}

    driver = None
    try:
        if browser.lower() == "safari":
            # Setup Safari
            safari_options = SafariOptions()
            driver = webdriver.Safari(options=safari_options)
        else:
            # Setup Chrome Headless
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--log-level=3")
            
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
        
        driver.set_page_load_timeout(15) # 15 seconds timeout
        driver.get(url)
        
        # If we get here without error, the page loaded (at least partially)
        result["server_status"] = "UP"
        
    except Exception as e:
        # Fallback to requests if Selenium fails
        try:
            # Suppress InsecureRequestWarning
            requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)
            r = requests.get(url, timeout=10, verify=False)
            result["server_status"] = f"UP (Fallback: {r.status_code}, SSL Verify Disabled) - Selenium Error: {type(e).__name__}"
        except Exception as req_e:
            result["server_status"] = f"DOWN (Selenium: {type(e).__name__}, Fallback: {type(req_e).__name__})"
    finally:
        if driver:
            driver.quit()

    # Check SSL expiry (Independent check)
    days_remaining = check_ssl_expiry(hostname)

    if days_remaining is None:
        # If SSL check failed
        if result["server_status"] == "UP":
             # Site is UP but SSL check failed? Maybe not on 443 or other issue
             result["ssl_status"] = "Check Failed (Site UP)"
             result["ssl_days_to_expire"] = None
        else:
             # Site is DOWN and SSL check failed -> Likely totally down
             result["ssl_status"] = "Unknown (Site DOWN)"
             result["ssl_days_to_expire"] = None
    else:
        result["ssl_days_to_expire"] = days_remaining
        result["ssl_status"] = (
            "Expired" if days_remaining < 0 else "Valid"
        )

    return result


if __name__ == "__main__":
    # Choose browser: "safari" or "chrome"
    # Safari comes built-in on macOS, but you may need to enable it first:
    # Run in terminal with admin privileges: sudo safaridriver --enable
    BROWSER = "safari"  # Change to "chrome" if you prefer Chrome
    
    print(f"Checking websites with Selenium ({BROWSER.upper()})...\n")
    for url in URLS:
        res = check_server_status(url, browser=BROWSER)
        print(f"🔗 URL: {res['url']}")
        print(f"   Server: {res['server_status']}")
        print(f"   SSL Status: {res['ssl_status']}")
        if res["ssl_days_to_expire"] is not None:
            print(f"   Days until SSL expires: {res['ssl_days_to_expire']} days")
        print("-" * 50)
