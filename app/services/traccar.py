import requests
from django.conf import settings
class TraccarService:

    BASE_URL = settings.TRACCAR_HOST

    @classmethod
    def login(cls, email: str, password: str) -> dict:
        try:
            response = requests.post(
                f"{cls.BASE_URL}/api/session",
                data={"email": email, "password": password},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                },
                timeout=10,
            )

            if response.status_code == 200:
                data = response.json()
                cookie = response.headers.get("Set-Cookie", "").split(";")[0]
                return {
                    "success": True,
                    "cookie": cookie,
                    "traccar_id": data.get("id"),
                    "token": data.get("token"),
                    "data": data,
                }

            return {
                "success": False,
                "status_code": response.status_code,
                "message": "Traccar authentication failed",
            }

        except requests.Timeout:
            return {
                "success": False,
                "message": "Traccar server not responding",
            }
        except requests.ConnectionError:
            return {
                "success": False,
                "message": "Cannot connect to Traccar server",
            }
        except Exception as e:
            return {
                "success": False,
                "message": str(e),
            }

    @classmethod
    def logout(cls, cookie: str) -> dict:
        """
        DELETE /api/session
        Logs out from Traccar server.
        """
        try:
            response = requests.delete(
                f"{cls.BASE_URL}/api/session",
                headers={
                    "Cookie": cookie,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                timeout=10,
            )
            return {"success": response.status_code in (200, 204)}

        except Exception:
            return {"success": False}
