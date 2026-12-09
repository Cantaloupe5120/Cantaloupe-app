# Cantaloupe App 3.1.0 — Matcha Edition

Ứng dụng desktop Windows 10/11 (64-bit), viết bằng Python + PySide6.

## Tính năng
- Dashboard matcha, đồng hồ, ngày dương lịch và **âm lịch Việt Nam (UTC+7)**.
- Lịch tháng tiếng Việt; bấm vào một ngày để thêm/chỉnh sửa ghi chú công việc. Lưu riêng từng ngày; xóa nội dung để bỏ ghi chú; ngày có ghi chú được tô xanh/in đậm.
- Thời tiết mở rộng từ Open-Meteo: hiện tại, cảm giác như, UV, dự báo 6 giờ, dự báo 7 ngày, xác suất mưa và chất lượng không khí AQI/PM2.5/PM10.
- Đồng hồ, theo dõi CPU/RAM/ổ đĩa, ghi chú nhanh, To-do và các widget nổi độc lập.
- Tự lưu dữ liệu, khay hệ thống và tùy chọn khởi động cùng Windows.

## Bảo toàn dữ liệu bản Mochi
Để không làm mất ghi chú, danh sách việc, thành phố và vị trí widget của bản trước, Cantaloupe App tiếp tục dùng thư mục dữ liệu cũ `%APPDATA%\MochiDesktop\data.json`. Không xóa thư mục này khi cài/gỡ ứng dụng. Biến môi trường `CANTALOUPE_DATA_DIR` có thể dùng để chỉ định thư mục dữ liệu riêng; `MOCHI_DATA_DIR` vẫn được hỗ trợ cho kiểm thử/tương thích.

## Chạy từ mã nguồn
```powershell
python -m pip install -r requirements.txt
python app.py
```

## Kiểm tra nhanh
```powershell
python -m py_compile app.py
python ci/test_lunar.py  # gồm kiểm tra lịch và thời tiết
```

## Build trên GitHub
1. Tải ZIP mã nguồn và giải nén.
2. Đưa toàn bộ nội dung thư mục vào repository GitHub (nhánh `main`).
3. Mở tab **Actions** và chạy workflow **Build Cantaloupe App Windows Installer** (hoặc push commit).
4. Khi workflow thành công, tải artifact **Cantaloupe-App-Setup**; file cài đặt bên trong là `Cantaloupe_Setup.exe`.

Workflow Windows CI sẽ cài dependencies, compile-check, kiểm tra chuyển đổi âm lịch, đóng gói PyInstaller và tạo installer Inno Setup. Smoke test GUI cần môi trường Windows tương tác; kết quả cuối cùng cần xác nhận trên Actions.

## Cấu trúc chính
- `app.py`: ứng dụng, lưu trữ dữ liệu, thuật toán âm lịch và UI.
- `assets/cantaloupe.png`, `assets/cantaloupe.ico`: nhận diện thương hiệu.
- `CantaloupeApp.iss`: cấu hình installer.
- `.github/workflows/build-windows.yml`: pipeline build.
- `ci/test_lunar.py`: kiểm tra cú pháp và các mốc Tết âm lịch đã biết.
- `ci/test_weather.py`: kiểm tra cấu trúc dữ liệu dự báo và phân loại AQI.
