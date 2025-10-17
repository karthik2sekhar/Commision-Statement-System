
import requests

API_KEY = "bzl0dW0yY2l3Z3Nya2NlOGwxdGdiOmtBbWFhZWliUllRckxZWlNVaUZ2N3FiYlluVHZCT09P"  # Replace with your actual key
url = "https://predict.app.landing.ai/inference/v1/predict"
headers = {"apikey": API_KEY}
pdf_path = "backend/uploads/72a5a07c-0072-4dc7-8e17-7f4903339c58_cf7172dd.pdf"
with open(pdf_path, "rb") as f:
	files = {"file": ("document.pdf", f, "application/pdf")}
	response = requests.post(url, headers=headers, files=files)
	print("Status code:", response.status_code)
	print("Response:", response.text)
