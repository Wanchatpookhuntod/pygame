from manage_json import load_json, save_json
import random
import uuid

def verifier_register(username, path_file=None):
    data = load_json(path_file)
    if data is None:
        data = []
    # ตรวจสอบว่ามีระบบนี้ในข้อมูลหรือไม่
    system_exists = any(system.get("name") == username for system in data)

    if not system_exists:
        print(f'"{username}" not registered, please register it first.')
    else:
        print(f'"{username}" is already registered.')

def register_system(username, password, path_file=None):
    uid = uuid.uuid4().hex
    user_name = {
        "id": uid,
        "name": username,
        "password": password,
        "score": []
    }
    save_json(user_name, path_file)

if __name__ == "__main__":
    # user_name = "มะณี"
    # verifier_register(user_name, "json/user.json")
    input_name = input("Enter your name to register: ")
    register_system(input_name, "json/user.json")