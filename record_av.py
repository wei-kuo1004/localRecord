import av
import os
import time
import traceback
from datetime import datetime, timedelta

# ======== 可調整參數 ========
SEGMENT_MINUTES = 5        # 每段影片長度（分鐘）
KEEP_DAYS = 7              # 保留天數
OVERLAP_SECONDS = 5        # 每段重疊時間（秒）
EXTRA_END_SECONDS = 3      # 尾端延錄時間（秒）
BASE_DIR = "recordings"
LOG_DIR = "logs"
# ============================


# === 通用工具 ===
def ensure_folder(path):
    """確保資料夾存在"""
    os.makedirs(path, exist_ok=True)


def write_log(msg: str):
    """寫入日誌（含時間戳）"""
    ensure_folder(LOG_DIR)
    timestamp = datetime.now().strftime("%H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(os.path.join(LOG_DIR, "record_status.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def cleanup_old_files(camera_dir):
    """自動清除過期資料夾"""
    now = datetime.now()
    for date_folder in os.listdir(camera_dir):
        try:
            folder_path = os.path.join(camera_dir, date_folder)
            if not os.path.isdir(folder_path):
                continue
            folder_date = datetime.strptime(date_folder, "%Y-%m-%d")
            if now - folder_date > timedelta(days=KEEP_DAYS):
                import shutil
                shutil.rmtree(folder_path)
                write_log(f"🧹 已清理：{folder_path}")
        except Exception:
            pass


# === 主錄影功能 ===
def record_camera(camera_id: str, location: str, rtsp_url: str):
    """
    使用 PyAV 錄製 RTSP 串流。
    每 SEGMENT_MINUTES 分鐘自動切檔，
    並自動清理 KEEP_DAYS 以前的資料夾。
    段落間重疊錄製 OVERLAP_SECONDS 秒，
    且每段結尾延錄 EXTRA_END_SECONDS 秒。
    """
    while True:
        try:
            now = datetime.now()
            date_str = now.strftime("%Y-%m-%d")
            folder = os.path.join(BASE_DIR, camera_id, date_str)
            ensure_folder(folder)

            filename = f"{camera_id}_{now.strftime('%Y%m%d_%H%M%S')}.mp4"
            output_path = os.path.join(folder, filename)
            write_log(f"🎥 開始錄影：{camera_id} ({location}) → {output_path}")

            # 嘗試開啟 RTSP 來源
            try:
                input_container = av.open(rtsp_url, timeout=5)
            except Exception as e:
                write_log(f"⚠️ 無法開啟 RTSP：{camera_id} ({location}) - {e}")
                time.sleep(10)
                continue

            # 嘗試建立輸出容器
            try:
                output_container = av.open(output_path, mode='w')
            except Exception as e:
                write_log(f"⚠️ 無法建立輸出檔案：{camera_id} ({location}) - {e}")
                input_container.close()
                time.sleep(10)
                continue

            # 找到影片串流
            input_video = next((s for s in input_container.streams if s.type == "video"), None)
            if input_video is None:
                write_log(f"⚠️ 找不到影片串流：{camera_id} ({location})")
                input_container.close()
                output_container.close()
                time.sleep(10)
                continue

            # 建立輸出影片串流（H.264）
            try:
                fps = input_video.average_rate or 25
                video_stream = output_container.add_stream("libx264", rate=fps)
                video_stream.width = input_video.codec_context.width
                video_stream.height = input_video.codec_context.height
                video_stream.pix_fmt = "yuv420p"
            except Exception as e:
                write_log(f"⚠️ 建立輸出串流失敗：{camera_id} ({location}) - {e}")
                input_container.close()
                output_container.close()
                time.sleep(10)
                continue

            # 錄影控制變數
            start_time = time.time()
            segment_duration = SEGMENT_MINUTES * 60
            packet_count = 0

            # === 主錄影迴圈 ===
            for packet in input_container.demux(input_video):
                if packet.dts is None:
                    continue

                try:
                    output_container.mux(packet)
                    packet_count += 1
                except Exception as e:
                    write_log(f"⚠️ MUX 失敗：{camera_id} ({location}) - {e}")
                    break

                # 提前切段以重疊 N 秒
                if time.time() - start_time > (segment_duration - OVERLAP_SECONDS):
                    write_log(f"🔁 準備切檔：{camera_id} ({location})，預留 {OVERLAP_SECONDS} 秒重疊區段。")
                    break

            # === 延錄尾段畫面 ===
            write_log(f"⏱️ 延錄 {EXTRA_END_SECONDS} 秒以確保尾段完整：{camera_id} ({location})")
            end_time = time.time() + EXTRA_END_SECONDS
            for packet in input_container.demux(input_video):
                if packet.dts is None:
                    continue
                output_container.mux(packet)
                if time.time() > end_time:
                    break

            # 關閉容器
            output_container.close()
            input_container.close()

            write_log(f"✅ 錄影完成：{camera_id} ({location})，共寫入 {packet_count} 個封包。")
            cleanup_old_files(os.path.join(BASE_DIR, camera_id))

        except Exception as e:
            write_log(f"⚠️ 錄影錯誤：{camera_id} ({location}) - {e}")
            traceback.print_exc()
            time.sleep(10)
