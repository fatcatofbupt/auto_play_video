from playwright.sync_api import sync_playwright
import asyncio
import time
# URL endpoint provided by Chrome's debugger
ENDPOINT_URL = "http://localhost:9222"

with sync_playwright() as playwright:
    # Connect to existing browser
    browser = playwright.chromium.connect_over_cdp(ENDPOINT_URL)
    
    # Get existing browser context (uses first one available)
    contexts = browser.contexts
    if not contexts:
        context = browser.new_context()
    else:
        context = contexts[0]  # Use existing context
    
    # Get first page from context (if exists)
    pages = context.pages
    if pages:
        page = pages[0]  # Use existing open page
    else:
        page = context.new_page()  # Create new page if none exist
    
    # Now interact with the page
    print("Current URL:", page.url)
    
    # Example usage:
    page.goto("https://www.baidu.com")
    print("New Title:", page.title())
    
    #add sleep here
    time.sleep(50000)
    # Close resources
    page.close()
    browser.close()