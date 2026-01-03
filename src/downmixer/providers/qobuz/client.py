import hashlib
from collections.abc import Buffer

import requests

from downmixer.providers.qobuz.bundle import Bundle
from downmixer.types import LoggerLike

API_URL = "https://www.qobuz.com/api.json/0.2/"


class QobuzClient:
    auth_token: str

    def __init__(self, bundle: Bundle, logger: LoggerLike):
        self.sec = None
        self.secrets = bundle.get_secrets().values()
        self.app_id = bundle.get_app_id()

        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:83.0) Gecko/20100101 Firefox/83.0",
                "X-App-Id": self.app_id,
                "Content-Type": "application/json;charset=UTF-8",
            }
        )

        self.logger = logger

    def login(self, email: str, password: Buffer) -> bool:
        params = {
            "email": email,
            "password": hashlib.md5(password).hexdigest(),
            "app_id": self.app_id,
        }

        response = self.request("user/login", **params)

        if not response["user"]["credential"]["parameters"]:
            raise IneligibleError("Free accounts are not eligible to download tracks.")

        self.auth_token = response["user_auth_token"]
        self.session.headers.update({"X-User-Auth-Token": self.auth_token})

        # self.label = response["user"]["credential"]["parameters"]["short_label"]

        # TODO: add try/catch to catch wrong email/password
        return True

    def request(self, endpoint: str, **kwargs) -> dict:
        r = self.session.get(API_URL + endpoint, params=kwargs)

        # TODO: move this to specific requests
        if endpoint == "user/login":
            if r.status_code == 401:
                raise ValueError("Invalid credentials.")
            elif r.status_code == 400:
                raise ValueError("Invalid app id.")
            else:
                self.logger.info("Logged: OK")
        elif (
            endpoint in ["track/getFileUrl", "favorite/getUserFavorites"]
            and r.status_code == 400
        ):
            raise InvalidAppSecretError(f"Invalid app secret: {r.json()}.")

        r.raise_for_status()
        return r.json()

    def _test_secret(self, sec):
        try:
            # TODO: fix this and implement it on initialize of Connection
            self.request("track", 5, sec=sec)
            return True
        except InvalidAppSecretError:
            return False

    def _get_secrets(self):
        for secret in self.secrets:
            if not secret:
                continue

            if self._test_secret(secret):
                self.sec = secret
                break

        if self.sec is None:
            raise InvalidAppSecretError("Can't find any valid app secret.\n")


class InvalidAppSecretError(BaseException):
    pass


class IneligibleError(BaseException):
    pass
