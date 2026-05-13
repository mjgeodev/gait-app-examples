import base64
import hmac
import os
import time
from hashlib import sha1 as sha

import requests

from gait import Agent, MAO, Node, Observer, Scratchpad


def sign(
        string_to_sign: str,
        secret: str,
) -> str:
    """
    Generate a URL-safe base64 signature for the given string using HMAC.

    :param string_to_sign: The string to be signed.
    :param secret: The secret key used for hashing.
    """
    digest_bytes = hmac.new(
        secret.encode('utf-8'),
        string_to_sign.encode('utf-8'),
        sha
    ).digest()

    # Base64 encode and decode to string
    signature_str = base64.urlsafe_b64encode(digest_bytes).decode('utf-8')
    return signature_str


def sign_request(
        url: str,
        key: str,
        secret: str,
) -> str:
    """
    Append a signature and timestamp to a URL for authenticated API requests.

    :param url: The URL to be signed.
    :param key: The access key used for signing.
    :param secret: The secret key used for hashing.
    """
    ts = str(int(time.time()))
    sig = sign(f"{key}:{ts}", secret)
    q = '?' if url.find("?") == -1 else '&'
    url += f"{q}sig={sig}&ts={ts}"
    return url


def get_nearest_metar(
        lat: float,
        lon: float,
        within_radius: int,
        max_age: int,
) -> dict:
    """
    Fetch the nearest METAR report from the Velocity Weather API.

    :param lat: Latitude of the location.
    :param lon: Longitude of the location.
    :param within_radius: Search radius in kilometers (default 500).
    :param max_age: Maximum age of the report in minutes (default 360).
    """
    within_radius = 500 if not within_radius else within_radius
    max_age = 360 if not max_age else max_age
    url = f"{os.getenv('BARON_BASE_URL')}/{os.getenv('BARON_ACCESS_KEY')}/reports/metar/nearest.json"
    params = {
        "lat": lat,
        "lon": lon,
        "within_radius": within_radius,
        "max_age": max_age
    }

    signed_url = sign_request(url, os.getenv("BARON_ACCESS_KEY"), os.getenv("BARON_ACCESS_KEY_SECRET"))

    try:
        response = requests.get(signed_url, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        return None


def geocode_address(
        address: str,
) -> dict:
    """
    Geocode a given address and return the resulting point json.

    This function takes an address as input, performs geocoding, and returns the resulting point geometry.

    :param address: The address to be geocoded.
    """

    params = {
        "SingleLine": address,
        "f": "json",
        "token": os.getenv("ARCGIS_GEOCODE_TOKEN"),
        "maxLocations": 1,
    }

    try:
        response = requests.get(os.getenv("ARCGIS_GEOCODE_URL"), params=params)
        response.raise_for_status()
        result = response.json()

        candidates = result.get("candidates", [])
        if candidates:
            best = candidates[0]
            location = best["location"]
            return location
        else:
            print(f"No candidates found for address: {address}")

    except Exception as e:
        print(f"Error calling ArcGIS geocode API: {e}")


class BaronWeatherNode(Node):
    def __init__(
            self,
            **kwargs,
    ) -> None:
        # TODO: pull instructions from a SKILL
        # TODO: refresh token on set interval
        super().__init__()
        instructions = """
        You are an AI expert in geo-spatial data analysis with access to geo-spatial tools.
        You run in a loop. At the end of the loop you output an answer.

        Here are the rules you should always follow to solve your task:
        - ALWAYS use the right arguments for the tools. Never use variable names, use the values instead.
        - NEVER re-do an action call that you previously did with the exact same arguments.

        Now Begin! If you solve the task correctly, you will receive a reward of $1,000,000.
        """
        self.agent = Agent(
            instructions=instructions,
            model=f"azure/{os.environ['AZURE_API_DEPLOYMENT']}",
            temperature=0.0,
            functions=[
                get_nearest_metar,
                geocode_address
            ],
        )

    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
    ) -> str:
        scratchpad.content = "No weather information."
        mao = MAO(self.agent)
        for _ in mao(scratchpad.prompt):
            if _.finish_reason == "stop":
                mao.terminate()
                scratchpad.content = _.content
        return Node.DEFAULT


class Last(Node):
    def exec(
            self,
            scratchpad: Scratchpad,
            observer: Observer,
    ) -> str:
        """Print Last to indicate that Last node was executed."""
        print("Last")
        return Node.DEFAULT
