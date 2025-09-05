from flask import Flask, render_template, request, send_from_directory, redirect, url_for, flash
from selenium import webdriver
from requests import get
from PIL import Image, ImageDraw, ImageFont
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from smtplib import SMTP
import time, os, secrets
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager


app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
OUT_DIR = os.path.join(BASE_DIR, "captures")
os.makedirs(OUT_DIR, exist_ok=True)

SENDER_EMAIL = os.environ.get("MAIL_USER", "shindeaa02@gmail.com")
APP_PASSWORD = os.environ.get("MAIL_PASS", "tejethtirxogpllr")
RECIPIENT_EMAIL = os.environ.get("MAIL_TO", "shindeaa02@gmail.com")

def send_ss_mail(filename_path):
    msg = MIMEMultipart()
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECIPIENT_EMAIL
    msg["Subject"] = "Screenshot from user laptop"
    msg.attach(MIMEText("Attached screenshot taken from user laptop.", "plain"))
    with open(filename_path, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", "attachment; filename=" + os.path.basename(filename_path))
        msg.attach(part)
    with SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.sendmail(SENDER_EMAIL, RECIPIENT_EMAIL, msg.as_string())

def check_website(url):
    try:
        r = get(url, timeout=10)
        return r.status_code == 200
    except Exception:
        return False

def take_webpage_screenshot(url, wait_time=5, annotate=True):
    chrome_options = Options()
    chrome_options.add_argument("--headless")  # Run in headless mode
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=chrome_options
    )
    driver.get(url)
    time.sleep(wait_time)
    formatted_url = url.replace("https://", "").replace("http://", "").replace("/", "_").replace(":", "_")
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = f"{formatted_url}_{timestamp}.png"
    path = os.path.join(OUT_DIR, filename)
    driver.save_screenshot(path)
    driver.quit()
    if annotate:
        img = Image.open(path)
        draw = ImageDraw.Draw(img)
        text = f"Captured: {time.strftime('%Y-%m-%d %H:%M:%S')}"
        font = ImageFont.load_default()
        draw.text((10, 10), text, fill=(255, 0, 0), font=font)
        img.save(path)
    return filename, path

@app.route("/", methods=["GET"])
def home():
    return render_template("home.html")

@app.route("/capture", methods=["POST"])
def capture():
    url = request.form.get("url", "").strip()
    wait_time = int(request.form.get("wait_time", 5))
    annotate = request.form.get("annotate") == "on"
    send_email = request.form.get("send_email") == "on"
    delete_after = request.form.get("delete_after") == "on"
    if not url:
        flash("URL is required.")
        return redirect(url_for("home"))
    if not (url.startswith("http://") or url.startswith("https://")):
        url = "http://" + url
    if not check_website(url):
        flash("Site is not reachable or returned a non-200 status.")
        return redirect(url_for("home"))
    try:
        filename, path = take_webpage_screenshot(url, wait_time=wait_time, annotate=annotate)
        emailed = False
        if send_email:
            send_ss_mail(path)
            emailed = True
        download_link = url_for("download", fname=filename)
        if delete_after:
            os.remove(path)
            download_link = None
        return render_template("home.html", result=True, url=url, filename=filename, emailed=emailed, deleted=delete_after, download_link=download_link)
    except Exception as e:
        flash(f"Error: {e}")
        return redirect(url_for("home"))

@app.route("/download/<path:fname>")
def download(fname):
    return send_from_directory(OUT_DIR, fname, as_attachment=True)

@app.route("/favicon.ico")
def favicon():
    return ("", 204)

if __name__ == "__main__":
    app.run(debug=True)
