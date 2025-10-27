# localRecord
目檢區自行錄影
🧱 一、整體架構層次（正式版）
VideoRecorder/
├── RecordingIP_config.txt      ← 攝影機設定檔（你已完成）
├── record.py                   ← 錄影引擎模組（每台攝影機錄影邏輯）
├── main.py                     ← 主控程式（統一啟動所有攝影機錄影）
├── rtsp_checker.py             ← 連線測試與健康檢查
├── logs/                       ← 全域與個別 log
└── recordings/                 ← 實際錄影輸出資料夾
