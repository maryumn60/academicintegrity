import requests

# PASTE YOUR NEW WINSTON API KEY HERE
API_KEY = "qdnRHEHsy1vDMtu4hwLwn70pIysRxrnz8Ewpyj7c8cc4d6bf"

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

url = "https://api.gowinston.ai/v2/ai-content-detection"

data = {
         "text": "Artificial intelligence is transforming the way we work, learn, and communicate. While these tools offer incredible efficiency, it is important to ensure that academic work remains original and honest. This is why building an Academic Integrity Checker is a valuable project, as it helps educators and students maintain high standards of originality and proper attribution."
}

print("Sending request to Winston AI...")
response = requests.post(url, json=data, headers=headers)

print("Status Code:", response.status_code)
print("Response:", response.json())