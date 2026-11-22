# DinoWorld · Giai đoạn 1

Ba mô hình GeckoLib và ba texture 128 × 128 được tạo riêng cho DinoWorld bằng `tools/generate_stage1_art.py`. T. rex và Velociraptor dùng chung bộ hoạt ảnh hai chân. Triceratops dùng bộ hoạt ảnh bốn chân. Mỗi bộ có bốn động tác đứng nghỉ, đi, chạy và tấn công. Chạy `python tools/generate_stage1_art.py` để tái tạo tài nguyên. Mô hình, tỉ lệ, bộ hoạt ảnh và bảng màu của từng loài nằm trong `catalog/implemented.json`.

Mô hình trứng triệu hồi do datagen tạo và kế thừa `minecraft:item/template_spawn_egg` có sẵn trong Minecraft. Hai JAR tham khảo chỉ phục vụ khảo sát ở Bước 0.
