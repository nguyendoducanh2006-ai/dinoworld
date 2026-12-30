# DinoWorld

Mod `dinoworld` dùng Minecraft 1.21.1, Fabric Loader 0.19.3, Fabric API 0.115.0+1.21.1 và GeckoLib 4.9.3. [Manifest 127 loài](docs/all_127_species_manifest.json) chứa ID trong game, hành vi, hitbox, chỉ số, biome, tên hai ngôn ngữ, bố mẹ của loài lai và đường dẫn từng tài nguyên.

- Chỉnh model, animation, tốc độ và texture trong `models/<id>/`. Bản 1.5 đọc animation từ bản xuất gốc, còn UV và texture của 127 loài được đóng gói từ `models16/`. Sau khi sửa hình học hoặc texture gốc, cài Pillow và NumPy rồi chạy `python tools/generate_species16.py` từ thư mục dự án. Kiểm tra và đưa cả bản gốc lẫn kết quả vào Git. Build thông thường không cần chạy lại công cụ này. Bốn loài có ảnh hóa thạch tên `_fossil.png` được ánh xạ sang biến thể `_skeleton.png` trong game.
- Sau khi đổi tên hiển thị, biome hoặc cặp lai trong manifest, chạy `python tools/generate_species_data.py` để cập nhật dữ liệu trong `src/generated/resources`. Chạy `gradlew.bat build runGametest` để đóng gói và kiểm tra trên Windows.
- Quy trình DNA, lai tạo và ấp nở được mô tả trong [hướng dẫn chơi](README.md#your-first-hatchling).
- Có thể trưng bày bộ xương bằng lệnh `/summon dinoworld:t_rex ~ ~ ~ {Skeleton:1b}`. ID cũ `tyrannosaurus_rex` được ánh xạ sang `t_rex` khi nạp thế giới.
- Quagga và Dire Wolf dùng hệ thuần hóa phân cấp. Sách kiểm tra hiển thị chủ sở hữu và hành vi sau khi thuần hóa.

`catalog/implemented.json` cùng `tools/generate_stage1_art.py` lưu cấu hình của ba mẫu thử ở giai đoạn đầu.
