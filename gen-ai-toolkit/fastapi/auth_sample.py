import os 
import requests
from arcgis.gis import GIS
from dotenv import load_dotenv

load_dotenv()
# Ex: https://mydomain.com/portal
gis = GIS(os.getenv("ENTERPRISE_URL"), username=os.getenv("ENTERPRISE_USER"), password=os.getenv("ENTERPRISE_PASS"))

token = gis._con.token
print("ArcGIS token:", token)

api_url = "http://localhost:8000/chat"
headers = {"Authorization": f"Bearer {token}"}
params = {"prompt": "Why is the sky blue?"}

response = requests.get(api_url, headers=headers, params=params)

print(response.status_code)
print(response.text)
print(response.json())