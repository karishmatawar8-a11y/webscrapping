import time
import pandas as pd
import os

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# ===============================
# PRODUCT QUALITY FUNCTION
# ===============================
def product_quality_from_rating(rating):
    try:
        rating = float(rating)
    except:
        return "Unknown"

    if rating >= 4.0:
        return "Good"
    elif rating >= 3.0:
        return "Average"
    else:
        return "Bad"


# ===============================
# REVIEW EXTRACTION FUNCTION
# ===============================
def get_product_reviews(driver, product_url):
    reviews_text = []

    try:
        # Open product page in new tab (professional method)
        driver.execute_script("window.open('');")
        driver.switch_to.window(driver.window_handles[1])
        driver.get(product_url)
        time.sleep(5)

        # Scroll down to load reviews
        driver.execute_script("window.scrollBy(0, 2500);")
        time.sleep(3)

        reviews = driver.find_elements(
            By.XPATH,
            "//div[contains(@class,'user-review-reviewTextWrapper')]"
        )

        for r in reviews[:3]:  # Take first 3 reviews
            reviews_text.append(r.text)

        driver.close()
        driver.switch_to.window(driver.window_handles[0])

    except Exception as e:
        print("Review error:", e)
        driver.switch_to.window(driver.window_handles[0])

    return " || ".join(reviews_text) if reviews_text else "No Reviews"


# ===============================
# SELENIUM SETUP
# ===============================
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--disable-notifications")
options.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(
    service=Service(ChromeDriverManager().install()),
    options=options
)

# ===============================
# CONFIG
# ===============================
SEARCH_QUERY = "women skincare"
TARGET_COUNT = 20
CATEGORY = "Beauty & Care"
CSV_FILE = "Myntra_Product_Quality_dataset.csv"

if os.path.exists(CSV_FILE):
    os.remove(CSV_FILE)

base_url = f"https://www.myntra.com/{SEARCH_QUERY.replace(' ', '-')}"
driver.get(base_url)
time.sleep(5)

saved_count = 0
page = 1

# ===============================
# MAIN LOOP
# ===============================
while saved_count < TARGET_COUNT:

    print(f"\n🔄 Page {page}")

    # Scroll to load products
    for _ in range(5):
        driver.execute_script("window.scrollBy(0, 1500);")
        time.sleep(2)

    products = driver.find_elements(By.XPATH, "//li[contains(@class,'product-base')]")
    print("Found products:", len(products))

    for p in products:
        if saved_count >= TARGET_COUNT:
            break

        try:
            name = p.find_element(By.XPATH, ".//h4[contains(@class,'product-product')]").text
        except:
            continue

        try:
            brand = p.find_element(By.XPATH, ".//h3[contains(@class,'product-brand')]").text
            name = f"{brand} {name}"
        except:
            pass

        try:
            price = p.find_element(
                By.XPATH,
                ".//span[contains(@class,'product-discountedPrice')] | .//span[contains(@class,'product-price')]"
            ).text.replace("Rs. ", "").replace(",", "")
        except:
            price = None

        try:
            rating = p.find_element(
                By.XPATH,
                ".//div[contains(@class,'product-ratingsContainer')]//span"
            ).text
        except:
            rating = None

        try:
            link = p.find_element(By.XPATH, ".//a").get_attribute("href")
        except:
            link = None

        # ===============================
        # GET REVIEWS
        # ===============================
        review_text = get_product_reviews(driver, link) if link else "No Reviews"

        # Determine quality
        quality = product_quality_from_rating(rating)

        # ===============================
        # SAVE ROW
        # ===============================
        row = {
            "product_name": name,
            "product_price": price,
            "overall_rating": rating,
            "quality_status": quality,
            "review_text": review_text,
            "product_url": link,
            "category": CATEGORY
        }

        pd.DataFrame([row]).to_csv(
            CSV_FILE,
            mode="a",
            header=not os.path.exists(CSV_FILE),
            index=False,
            encoding="utf-8-sig"
        )

        saved_count += 1
        print(f"✅ Saved: {saved_count} | Rating: {rating} | Status: {quality}")

    page += 1
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(4)

    if len(products) == 0:
        break

driver.quit()

print("\n🎉 DONE")
print(f"Clean file saved: {CSV_FILE}")