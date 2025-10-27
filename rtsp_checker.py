import cv2
import json
import datetime
import os
import traceback

CONFIG_FILE = "RecordingIP_config.txt"

def check_rtsp_stream(rtsp_url: str, timeout: int = 5):
    """檢查 RTSP 串流是否可連線，回傳 (成功與否, 解析度, FPS, 錯誤訊息)"""
    try:
        cap = cv2.VideoCapture(rtsp_url)
        if not cap.isOpened():
            return False, None, None, "無法開啟串流"

        width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
        fps = cap.get(cv2.CAP_PROP_FPS)
        cap.release()

        if width == 0 or height == 0:
            return False, None, None, "解析度無效（width/height = 0）"

        return True, (int(width), int(height)), fps, None

    except Exception as e:
        return False, None, None, str(e)

def main():
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ 找不到設定檔：{CONFIG_FILE}")
        return

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        cameras = json.load(f)

    total = len(cameras)
    print(f"\n🔍 RTSP 連線檢查開始，共 {total} 支攝影機")
    print("=" * 80)

    ok_count = 0
    fail_count = 0

    for cam in cameras:
        cam_id = cam.get("camera_id", "未知ID")
        location = cam.get("location", "未知地點")
        url = cam.get("rtsp_url", "")

        print(f"\n📡 檢查攝影機：{cam_id} ({location})")
        print(f"URL：{url}")

        ok, res, fps, err = check_rtsp_stream(url)

        if ok:
            ok_count += 1
            width, height = res
            print(f"✅ 可連線 → 解析度：{width}x{height}，FPS：{fps:.1f}")
        else:
            fail_count += 1
            print(f"❌ 無法連線 → 原因：{err}")

    print("\n" + "=" * 80)
    print(f"📊 檢查完成：成功 {ok_count} 支，失敗 {fail_count} 支。")
    print(f"🕒 完成時間：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("\n❌ 執行時發生未捕獲的例外：")
        print(traceback.format_exc())
