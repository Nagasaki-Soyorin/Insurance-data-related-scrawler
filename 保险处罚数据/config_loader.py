import json , os , pandas



def load_config(CONFIG_PATH = "punish_cache\config.json"):
    if not os.path.exists(CONFIG_PATH):
        return {"current_offset": 0, "file_inode": None}
    try:
        with open(CONFIG_PATH, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        # 配置文件损坏，重置或报错
        return {"current_offset": 0, "file_inode": None}






if __name__ == "__main__":
    a = load_config()
    print(1)