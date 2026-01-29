# import json

# def load_json(path_file=None):
#     if path_file is None:
#         return None
#     data =[]
#     with open(path_file, 'r', encoding='utf-8') as file:
#         data = json.load(file)
#     return data

# def save_json(data, path_file=None):
#     if path_file is None:
#         return None
#     existing_data = load_json(path_file)
#     existing_data.append(data)
#     with open(path_file, 'w', encoding='utf-8') as file:
#         json.dump(existing_data, file, ensure_ascii=False, indent=4)


# import json
# import uuid

# def load_json(path_file=None):
#     if path_file is None: return []
#     try:
#         with open(path_file, 'r', encoding='utf-8') as file:
#             return json.load(file)
#     except (FileNotFoundError, json.JSONDecodeError):
#         return []

# def add_user(path_file, username):
#     data = load_json(path_file)
#     # เช็คว่ามี user นี้หรือยัง
#     for user in data:
#         if user.get("name") == username:
#             return data # มีแล้วไม่ต้องทำอะไร ส่ง data เดิมกลับ
    
#     # สร้าง user ใหม่พร้อม UUID
#     new_user = {
#         "id": uuid.uuid4().hex[:8], # ใช้ UUID4 แบบสั้น
#         "name": username,
#         "password": input(f"Create password for {username}: "),
#         "score": []
#     }
#     data.append(new_user)
    
#     with open(path_file, 'w', encoding='utf-8') as file:
#         json.dump(data, file, ensure_ascii=False, indent=4)
#     return data

# def add_score_to_user(username, score, path_file="json/user.json"):
#     data = load_json(path_file)
#     user_found = False

#     for user in data:
#         if "name" in user and user["name"] == username:
#             user["score"].append(score)
#             user_found = True
#             break

#     if not user_found:
#         # ถ้าไม่เจอ ให้สร้าง User ใหม่พร้อม UUID
#         new_user = {
#             "id": uuid.uuid4().hex[:8],
#             "name": username,
#             "score": [score]
#         }
#         data.append(new_user)
    
#     with open(path_file, 'w', encoding='utf-8') as file:
#         json.dump(data, file, ensure_ascii=False, indent=4)
#     return data

# if __name__ == "__main__":
#     path = "json/user.json"
#     # ทดสอบใช้งาน
#     add_score_to_user("มะลิ", "1234", 95, path)

import json
import uuid
import os

PATH = "json/user.json"

GAME_SCORES_PATH = "static/game_scores.json"



def load_quiz(path_file=None):
    if path_file is None:
        return None
    data =[]
    with open(path_file, 'r', encoding='utf-8') as file:
        data = json.load(file)
    return data

def load_json():
    if not os.path.exists(PATH):
        os.makedirs(os.path.dirname(PATH), exist_ok=True)
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump([], f)
        return []
    try:
        with open(PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []


def load_game_scores(path_file: str = GAME_SCORES_PATH):
    """Load game score entries from static/game_scores.json.

    Expected schema per entry (best-effort):
    {"name": str, "score": int, "level": int, "time": int}
    """
    try:
        os.makedirs(os.path.dirname(path_file), exist_ok=True)
        if not os.path.exists(path_file):
            with open(path_file, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=2)
            return []
        with open(path_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def append_game_score(
    name: str,
    score: int,
    level: int = 1,
    time: int = 0,
    path_file: str = GAME_SCORES_PATH,
):
    """Append one score entry to static/game_scores.json."""
    try:
        rows = load_game_scores(path_file)
        rows.append(
            {
                "name": str(name),
                "score": int(score),
                "level": int(level),
                "time": int(time),
            }
        )
        with open(path_file, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)
    except Exception:
        # fail-safe: don't crash gameplay/UI if score cannot be saved
        return

def save_json(data, path_file=None):
    if path_file is None:
        return None
    existing_data = load_json(path_file)
    existing_data.append(data)
    with open(path_file, 'w', encoding='utf-8') as file:
        json.dump(existing_data, file, ensure_ascii=False, indent=4)


def get_user(username):
    data = load_json()
    for user in data:
        if user.get("name") == username:
            return user
    return None

def save_new_user(username, password, score):
    data = load_json()
    new_user = {
        "id": uuid.uuid4().hex[:8],
        "name": username,
        "password": password,
        "score": [score]
    }
    data.append(new_user)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def update_score(username, score):
    data = load_json()
    for user in data:
        if user.get("name") == username:
            user["score"].append(score)
            break
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)