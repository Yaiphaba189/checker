# Checker Project

This project contains a Python script that automates the process of checking the status and SSL certificate validity of multiple websites.

## Features

- **Server Status Check**: Uses Selenium (Google Chrome Headless) to load each URL and verify if the server is up.
  - Includes a fallback mechanism using the `requests` library if Selenium fails.
- **SSL Certificate Check**: Independently connects to the server to retrieve the SSL certificate and calculates the days remaining until expiration.
- **CSV Input**: Loads a list of URLs from a `urls.csv` file.

## Prerequisites

- Python 3.x installed on your system.
- **Google Chrome**: Must be installed on the system.
- **Browser Driver**: The script uses `webdriver-manager` to automatically handle the Chrome driver.

## Installation

1.  **Create a virtual environment:**

    ```bash
    python3 -m venv venv
    ```

2.  **Activate the virtual environment:**

    - On macOS/Linux:
      ```bash
      source venv/bin/activate
      ```
    - On Windows:
      ```bash
      venv\Scripts\activate
      ```

3.  **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

## Configuration

### Input File (`urls.csv`)

The script looks for a file named `urls.csv` in the same directory. The file should contain a header row with `URL` (case-insensitive) and a list of URLs:

```csv
URL
https://example.com
https://google.com
```

If `urls.csv` is not found, the script will default to a hardcoded list of test URLs.

## Usage

Run the checker script:

```bash
python checker.py
```

### Output

The script prints the status of each URL to the console:

```text
Checking websites with Selenium (CHROME)...

🔗 URL: https://example.com
   Server: UP
   SSL Status: Valid
   Days until SSL expires: 120 days
--------------------------------------------------
```
