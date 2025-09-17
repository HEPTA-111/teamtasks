# teamtasks/lib/tasklib/api.py
"""
Simple API client wrapper for the TeamTasks app.
This is a small reusable library to interact with the app's REST endpoints.
It uses the requests.Session so it can handle login cookies if used from a script.
"""
import requests
from .models import TaskData, ListData

class TaskAPI:
    def __init__(self, base_url="http://127.0.0.1:5000"):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def login(self, username, password):
        # login via form POST (keeps session cookie)
        url = f"{self.base_url}/login"
        r = self.session.post(url, data={"username": username, "password": password}, allow_redirects=False)
        return r.status_code in (200, 302)

    def get_lists(self):
        r = self.session.get(f"{self.base_url}/api/lists")
        r.raise_for_status()
        data = r.json()
        lists = []
        for l in data.get("owned", []) + data.get("shared", []):
            lists.append(ListData(id=l["id"], title=l["title"], description=l.get("description", ""), owner=l.get("owner")))
        return lists

    def create_task(self, list_id, title, description=""):
        r = self.session.post(f"{self.base_url}/api/lists/{list_id}/tasks", json={"title": title, "description": description})
        r.raise_for_status()
        data = r.json()
        return TaskData(id=data["id"], title=data["title"], description=data["description"], done=data["done"], list_id=list_id)
