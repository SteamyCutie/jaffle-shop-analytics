"""Create or update the shop dashboard on a configured Metabase instance."""

import os
import time
import re

from metabase.charts import charts

import requests
from dotenv import load_dotenv

load_dotenv()
BASE = os.getenv("MB_URL", "http://localhost:3000").rstrip("/")
TITLE = "Jaffle Shop · Sales and customers"


def provision():
    client = requests.Session()

    def api(method, path, body=None):
        response = client.request(method, BASE + "/api/" + path, json=body, timeout=120)
        if not response.ok:
            raise RuntimeError(
                f"{method} {path}: {response.status_code} {response.text[:1200]}"
            )
        return response.json() if response.content else None

    for _ in range(150):
        try:
            if api("GET", "health")["status"] == "ok":
                break
        except (requests.RequestException, RuntimeError):
            pass
        time.sleep(2)
    else:
        raise RuntimeError("Metabase startup timed out")
    email, password = os.environ["MB_EMAIL"], os.environ["MB_PASSWORD"]
    token = api("GET", "session/properties").get("setup-token")
    if token:
        api(
            "POST",
            "setup",
            {
                "token": token,
                "user": {
                    "email": email,
                    "password": password,
                    "first_name": "Operations",
                    "last_name": "Admin",
                    "site_name": TITLE,
                },
                "prefs": {"site_name": TITLE, "allow_tracking": False},
            },
        )
    session = api("POST", "session", {"username": email, "password": password})["id"]
    client.headers["X-Metabase-Session"] = session
    database_id = os.getenv("MB_DATABASE_ID")
    if database_id:
        db = api("GET", f"database/{int(database_id)}")
        if db["engine"] != "bigquery-cloud-sdk":
            raise ValueError("MB_DATABASE_ID must identify a BigQuery connection")
        project, dataset = (
            os.environ["GCP_PROJECT"],
            os.getenv("BQ_DATASET", "analytics"),
        )
        if not re.fullmatch(r"[a-z0-9-]+", project) or not re.fullmatch(
            r"[A-Za-z0-9_]+", dataset
        ):
            raise ValueError("Invalid BigQuery project or dataset")
        schema = f"`{project}`.`{dataset}`"
    else:
        schema = "analytics"
        db = next(
            (
                d
                for d in api("GET", "database")["data"]
                if d["name"] == "Shop warehouse"
            ),
            None,
        )
        if db is None:
            db = api(
                "POST",
                "database",
                {
                    "name": "Shop warehouse",
                    "engine": "duckdb",
                    "details": {
                        "database_file": "/warehouse/shop.duckdb",
                        "read_only": True,
                    },
                },
            )
    results = api("GET", "search?q=Jaffle%20Shop&models=dashboard")["data"]
    dash = next((d for d in results if d["name"] == TITLE), None)
    if not dash:
        dash = api("POST", "dashboard", {"name": TITLE, "parameters": []})
    path = f"dashboard/{dash['id']}"
    old = api("GET", path)["dashcards"]
    layout = []
    for i, (name, display, sql, settings, box) in enumerate(charts(schema), 1):
        existing = next((d for d in old if d.get("card", {}).get("name") == name), None)
        body = {
            "name": name,
            "display": display,
            "dataset_query": {
                "type": "native",
                "database": db["id"],
                "native": {"query": sql, "template-tags": {}},
            },
            "visualization_settings": settings,
        }
        card = (
            api("PUT", f"card/{existing['card_id']}", body)
            if existing
            else api("POST", "card", body)
        )
        col, row, width, height = box
        layout.append(
            {
                "id": existing["id"] if existing else -i,
                "card_id": card["id"],
                "col": col,
                "row": row,
                "size_x": width,
                "size_y": height,
                "parameter_mappings": [],
                "visualization_settings": {},
            }
        )
    api("PUT", path, {"width": "full", "parameters": [], "dashcards": layout})
    return dash["id"], session, api


if __name__ == "__main__":
    dash_id, _, _ = provision()
    print(f"{BASE}/dashboard/{dash_id}")
