#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
main.py
--------------------------------------------
📦 功能用途：
1. 啟動多攝影機錄影（呼叫 record_av.record_camera）
2. 讀取 RecordingIP_config.txt（JSON 清單）
3. 為每支攝影機建立獨立錄影執行緒
4. 啟動健康監控（檢查錄影輸出是否正常）
"""

import os
import json
import threading
import time
from datetime import datetime
from record_av import record_camera, ensure_folder, write_log

CONFIG_FILE = "RecordingIP_config.txt"
BASE_DIR = "recordings"


# === 健康監控 ===
def health_monitor(cameras):
    """定期檢查錄影狀態與檔案大小"""
    time.sleep(30)  # 延遲啟動，確保有錄影檔產生
    write_log("🔎 Health Monitor 已啟動")

    while True:
        for cam in cameras:
            cam_id = cam["camera_id"]
            location = cam.get("location", "未知地點")
            date_folder = os.path.join(BASE_DIR, cam_id, datetime.now().strftime("%Y-%m-%d"))
            if not os.path.exists(date_folder):
                write_log(f"⚠️ Health: {cam_id} ({location}) 尚無錄影資料夾")
                continue

            # 找最新影片檔案
            files = [f for f in os.listdir(date_folder) if f.endswith(".mp4")]
            if not files:
                write_log(f"⚠️ Health: {cam_id} ({location}) 尚無錄影檔")
            else:
                latest = max(files, key=lambda f: os.path.getmtime(os.path.join(date_folder, f)))
                path = os.path.join(date_folder, latest)
                size = os.path.getsize(path)
                if size < 1024 * 100:  # 小於 100 KB
                    write_log(f"⚠️ Health: {cam_id} ({location}) 檔案異常（太小）")
        time.sleep(60)  # 每分鐘檢查一次


def main():
    """主程式入口：啟動多鏡頭錄影與監控"""
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ 找不到設定檔：{CONFIG_FILE}")
        return

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        cameras = json.load(f)

    write_log(f"🚀 啟動錄影系統，共 {len(cameras)} 支攝影機")

    # 預先建立今日資料夾結構
    today = datetime.now().strftime("%Y-%m-%d")
    for cam in cameras:
        folder = os.path.join(BASE_DIR, cam["camera_id"], today)
        ensure_folder(folder)

    # 啟動錄影執行緒（傳入 camera_id、location、rtsp_url）
    for cam in cameras:
        cam_id = cam["camera_id"]
        location = cam.get("location", "未知地點")
        rtsp_url = cam["rtsp_url"]

        threading.Thread(
            target=record_camera,
            args=(cam_id, location, rtsp_url),
            daemon=True
        ).start()

        write_log(f"✅ 已啟動錄影執行緒：{cam_id} ({location})")

    # 啟動健康監控執行緒
    threading.Thread(target=health_monitor, args=(cameras,), daemon=True).start()

    # 主執行緒常駐運作
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        write_log("🛑 錄影系統已手動停止")


if __name__ == "__main__":
    main()
