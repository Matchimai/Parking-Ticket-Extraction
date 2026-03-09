from flask import Flask, render_template, request, send_file, redirect, url_for
import os
import cv2
import pytesseract
import pandas as pd
import re
import numpy as np
import webbrowser
import threading
from threading import Timer

app = Flask(__name__)

# Folders
UPLOAD_FOLDER = "uploads"
EXTRACTED_FOLDER = "parking_excel"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(EXTRACTED_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Tesseract OCR path
pytesseract.pytesseract.tesseract_cmd = r"C:\Tesseract-OCR\tesseract.exe"

# Store extracted data
data_list = []

@app.route("/")
def index():
    return render_template("index.html", data=data_list)

@app.route("/upload", methods=["POST"])
def upload():
    files = request.files.getlist("image")  # Accept multiple files
    added = 0
    duplicate_count = 0

    for file in files:
        if file:
            # Read image bytes without saving yet
            file_bytes = file.read()
            npimg = np.frombuffer(file_bytes, np.uint8)
            img = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

            # OCR extraction
            text = pytesseract.image_to_string(img)
            text_clean = text.replace("\n", " ").replace("\r", " ")
            text_clean = re.sub(r'[^\w\s:/.-]', '', text_clean)

            # Extract fields
            plate_match = re.search(r'PlateNo[-\s]*([A-Za-z0-9]+)', text_clean, re.IGNORECASE)
            ticket_match = re.search(r'TicketNo[-\s]*([0-9]+)', text_clean, re.IGNORECASE)
            fee_match = re.search(r'Fee[-\s]*AED\s*([\d\.]+)', text_clean, re.IGNORECASE)
            date_match = re.search(r'Paid upto\s*([\d]{2}/[\d]{2}/[\d]{2,4})', text_clean, re.IGNORECASE)

            ticket_no = ticket_match.group(1).strip() if ticket_match else ""

            # Duplicate check
            duplicate = any(d["Ticket No"] == ticket_no for d in data_list if ticket_no)
            if duplicate:
                duplicate_count += 1
                continue  # Skip this file

            # Save file
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.seek(0)
            file.save(filepath)

            # Save extracted data
            data = {
                "Plate No": plate_match.group(1).strip() if plate_match else "",
                "Ticket No": ticket_no,
                "Fee": fee_match.group(1).strip() if fee_match else "",
                "Date": date_match.group(1).strip() if date_match else ""
            }
            data_list.append(data)
            added += 1

    return render_template(
        "index.html",
        data=data_list,
        added=added,
        duplicate=duplicate_count
    )

@app.route("/download")
def download():
    df = pd.DataFrame(data_list)
    file_path = os.path.join(EXTRACTED_FOLDER, "parking_data.xlsx")
    df.to_excel(file_path, index=False)
    return send_file(file_path, as_attachment=True)

@app.route("/refresh")
def refresh():
    global data_list
    data_list.clear()
    return redirect(url_for("index"))

def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000/")

if __name__ == "__main__":
    threading.Timer(1, open_browser).start()  # opens browser after 1 second
    app.run(debug=False)