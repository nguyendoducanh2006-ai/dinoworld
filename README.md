<p align="center">
  <img src="src/main/resources/logo.png" alt="DinoWorld" width="180">
</p>

# DinoWorld 1.2

**Minecraft Java 1.21.1 · NeoForge 21.1.267 · GeckoLib 4.9.3 · Java 21**

Từ một mẩu xương trong lòng đất, bạn có thể khôi phục DNA, ấp con non và xây khu bảo tồn của riêng mình. Khi đã sẵn sàng rời Overworld, hãy tìm Cỗ máy thời gian ở End City. Hai chuyến thám hiểm về quá khứ sẽ giúp bạn mở cánh cổng vẫn im lìm giữa Ancient City.

| Sinh vật | Khám phá | Ngôn ngữ |
| --- | --- | --- |
| 109 loài tự nhiên và 18 loài lai | 3 chiều không gian, 28 mẫu công trình, 3 boss riêng | Tiếng Việt và tiếng Anh |

[Chơi lần đầu](#chơi-bản-mở-rộng) · [Lai tạo](#lai-tạo) · [Du hành](#du-hành-thời-gian) · [Biên dịch](#biên-dịch-từ-mã-nguồn)

| Kỷ Khủng Long | Kỷ Băng Hà | Vực Sâu Sculk |
| --- | --- | --- |
| ![Điểm đến Kỷ Khủng Long](docs/verification/1.2/portals/0_dinosaur_era.png) | ![Điểm đến Kỷ Băng Hà](docs/verification/1.2/portals/2_ice_age_era.png) | ![Lối vào Vực Sâu Sculk](docs/verification/1.2/portals/4_deep_dark_realm.png) |

## Cài đặt

1. Cài Minecraft **Java Edition 1.21.1** với **NeoForge 21.1.267** và chạy bằng Java 21.
2. Dùng **GeckoLib 4.9.3** bản NeoForge cho Minecraft 1.21.1. Đặt JAR của GeckoLib và `1.2.jar` của DinoWorld vào thư mục `mods` của cùng hồ sơ chơi. Nếu bạn vừa tải mã nguồn từ GitHub, hãy [biên dịch JAR](#biên-dịch-từ-mã-nguồn) trước.
3. Gỡ bản DinoWorld cũ khỏi thư mục `mods` để tránh nạp trùng. Mở game và tìm **DinoWorld 1.2** trong danh sách Mods. Khi chơi trên máy chủ, cài cùng phiên bản mod và thư viện ở cả hai phía.
4. Nên tạo thế giới mới để tìm quặng và công trình gần nơi xuất hiện. Nếu tiếp tục thế giới cũ, hãy sao lưu trước và đi tới vùng chưa được tạo.

## Chơi bản mở rộng

**Ghép 1 sách và 1 xương** ở vị trí bất kỳ trên bàn chế tạo để nhận [sách hướng dẫn](src/generated/resources/data/dinoworld/recipe/guidebook.json). Cuốn này giúp tra cứu quy trình trong game. [Sách kiểm tra](src/generated/resources/data/dinoworld/recipe/field_scanner_book.json) là vật phẩm riêng dùng trên từng sinh vật.

### Từ hóa thạch đến con non

1. Mang cuốc sắt hoặc tốt hơn đi khai quật. Tìm quặng hóa thạch Kỷ Khủng Long dưới lòng đất và quặng Kỷ Băng Hà ở vùng lạnh. Giữ lại đá khắc, hóa thạch thực vật và di vật của từng thời kỳ.
2. Dùng **máy giải mã khảo cổ** với đá khắc để mở hồ sơ loài và có cơ hội nhận mảnh bản đồ. Hóa thạch thực vật có thể cho cây hoặc cây giống như dương xỉ, mộc tặc và cây tuế.
3. Đưa hóa thạch, xương tiền sử hoặc thịt đông lạnh vào **máy phân tích DNA**. Nguồn mẫu quyết định nhóm loài có thể thu được. Hãy chuẩn bị nhiều mẫu vì quá trình chiết xuất có thể thất bại.
4. Dùng DNA loài tự nhiên cùng trứng gà trong máy phân tích DNA để tạo phôi. Khi thao tác nhanh, cầm DNA ở tay chính và trứng ở tay phụ.
5. Đưa trứng hoặc phôi vào **máy ấp**. Chừa khoảng trống phía trên cho con non. Theo dõi nhiệt kế và thanh tiến độ. Dưới 30 °C, trứng phát triển chậm hơn. Có thể đặt khối magma bên dưới để tăng nhiệt.

### Xây khu bảo tồn

Con non cần khoảng **30 ngày Minecraft** để trưởng thành theo tốc độ tự nhiên. Hãy tính cả kích thước khi trưởng thành lúc xây chuồng. Loài sống dưới nước cần bể đủ rộng, còn loài bay cần không gian phía trên.

- **Thức ăn.** Dùng hai nguyên liệu cùng nhóm trong máy sản xuất thức ăn. Máng ăn tự động có 6 ngăn và phục vụ trong bán kính 12 block. Chọn khẩu phần theo chế độ ăn của từng loài.
- **Nước và sức khỏe.** Bố trí nguồn nước dễ tiếp cận. Đói hoặc khát có thể làm sinh vật hung dữ hơn và mất máu khi chỉ số về 0.
- **Theo dõi.** Dùng sách kiểm tra để xem tuổi, giới tính, máu, độ no, độ khát, chủ sở hữu, hành vi và hồ sơ khảo cổ.
- **Thuần hóa.** Loài nhỏ và ăn cỏ dùng vật phẩm cơ bản. Thú ăn thịt lớn cần được gây mê và dùng vật phẩm chứa di vật đúng thời kỳ. Loài lai cần cấp cao nhất, đồng thời duy trì cả độ no và nước từ 60 trở lên trong 10 giây, với chủ ở trong phạm vi 12 block.

## Lai tạo

Nâng cấp máy ghép DNA thành **buồng lai cao hai block**. Cả hai nửa mở cùng một kho. Nạp `mutagen_dna` và DNA của hai loài bố mẹ. Bể chứa tối đa 256 đơn vị, mỗi lượt dùng 30–100 đơn vị. Đưa phôi thu được vào máy ấp.

18 loài lai không xuất hiện tự nhiên. Một số công thức cần DNA của thế hệ lai trước. Ví dụ, **Indoraptor** cần **Indominus rex** và **Velociraptor**.

<details>
<summary>Xem 18 cặp bố mẹ theo ID trong game</summary>

| Con lai | Bố mẹ thứ nhất | Bố mẹ thứ hai |
| --- | --- | --- |
| `ankylodocus` | `ankylosaurus` | `diplodocus` |
| `carnoraptor` | `carnotaurus` | `pyroraptor` |
| `dunkleosaurus` | `dunkleosteus` | `mosasaurus` |
| `indominus_rex` | `t_rex` | `velociraptor` |
| `indoraptor` | `indominus_rex` | `velociraptor` |
| `indricoceros` | `paraceratherium` | `megaloceros` |
| `koolasaurus` | `koolasuchus` | `sarcosuchus` |
| `mammotherium` | `woolly_mammoth` | `elasmotherium` |
| `megarchelon` | `megalodon` | `archelon` |
| `metriaphodon` | `metriacanthosaurus` | `dimorphodon` |
| `monostegotops` | `stegoceratops` | `monolophosaurus` |
| `ostaposaurus` | `ostafrikasaurus` | `microposaurus` |
| `pachygalosaurus` | `pachyrhinosaurus` | `megalosaurus` |
| `priotrodon` | `prionosuchus` | `dimetrodon` |
| `spinoraptor` | `spinosaurus` | `utahraptor` |
| `stegoceratops` | `triceratops` | `stegosaurus` |
| `suchoripterus` | `suchomimus` | `dsungaripterus` |
| `yudon` | `yutyrannus` | `troodon` |

</details>

## Du hành thời gian

Ghép **8 mảnh bản đồ cổ** quanh một bản đồ trống. Dùng bản đồ tại Overworld để tìm di tích hoặc tại The End để tìm End City. Tìm **Cỗ máy thời gian** trong rương kho báu End City, đặt máy ở nơi đủ chỗ cho khung cổng 4×5 và dùng lõi tương ứng.

| Đích đến | Vật phẩm kích hoạt | Boss | Phần thưởng chính |
| --- | --- | --- | --- |
| Kỷ Khủng Long | Lõi Kỷ Khủng Long | T-Rex Bạo Chúa · 400 HP | Tyrant Scarab |
| Kỷ Băng Hà | Lõi Kỷ Băng Hà | Ma Mút Alpha · 400 HP | Mammoth Scarab |
| Vực Sâu Sculk | Chìa khóa cổng Ancient City | Sculk Sovereign · 1.000 HP | Vảy Abyssal Scale |

**Đường về.** Giữ một khoảng trống cao ít nhất 2 block trên nền chắc cạnh cổng gốc. Khi đến vùng chưa tải, hãy đứng trong cổng để chờ. Nếu toàn bộ khu vực bị lấp, game sẽ từ chối dịch chuyển. Khi đó cần mở lại lối ở phía bên kia, chẳng hạn nhờ một người chơi khác tại Overworld.

<details>
<summary>Tiết lộ nội dung cuối game · Cổng Ancient City và Lõi Vọng Âm</summary>

Thu thập **2 Tyrant Scarab, 2 Mammoth Scarab, 4 mảnh vọng âm và 1 sao Nether**. Xếp theo [công thức chìa khóa](src/generated/resources/data/dinoworld/recipe/deep_dark_portal_key.json).

| Trái | Giữa | Phải |
| --- | --- | --- |
| Tyrant Scarab | Mảnh vọng âm | Tyrant Scarab |
| Mảnh vọng âm | Sao Nether | Mảnh vọng âm |
| Mammoth Scarab | Mảnh vọng âm | Mammoth Scarab |

Dùng chìa trên khung đá phiến sâu gia cố ở trung tâm Ancient City. Giữ khung 22×8 nguyên vẹn và dọn sạch phần bên trong. Sang Vực Sâu Sculk, đi theo cầu đá từ sân đón tới đấu trường.

![Sculk Sovereign trong đấu trường](docs/verification/1.2/return-safety/sovereign.png)

Quan sát lồng ngực của **Sculk Sovereign**. Khi các xương sườn mở ra, Lõi Vọng Âm lộ diện trong một khoảng thời gian ngắn. Sau khi đánh bại boss, có thể dùng thêm một chìa lên Sculk Catalyst giữa đấu trường để triệu hồi lại. Nếu boss còn sống, chìa được giữ nguyên.

Hai bộ trang bị cuối hành trình là **Primordial Scarab** từ di vật của hai boss thời đại và **Abyssal Scale** từ vảy của Sculk Sovereign. Mỗi bộ có giáp 3D và đại kiếm riêng.

| Primordial Scarab | Abyssal Scale |
| --- | --- |
| ![Bộ Primordial Scarab](docs/verification/1.2/dinoworld_1.2_03_scarab_gear.png) | ![Bộ Abyssal Scale](docs/verification/1.2/dinoworld_1.2_04_abyssal_gear.png) |

</details>

## Biên dịch từ mã nguồn

Cần **JDK 21** và kết nối mạng cho lần đầu tải thư viện. Dự án đã có Gradle Wrapper và tài nguyên sinh sẵn. Không cần chạy lại các công cụ tạo model để build.

```sh
git clone https://github.com/nguyendoducanh2006-ai/dinoworld.git
cd dinoworld
```

| Tác vụ | Windows PowerShell | Linux hoặc macOS |
| --- | --- | --- |
| Đóng gói | `.\gradlew.bat build` | `./gradlew build` |
| Mở client phát triển | `.\gradlew.bat runClient` | `./gradlew runClient` |
| Chạy GameTest | `.\gradlew.bat runGameTestServer` | `./gradlew runGameTestServer` |

JAR được tạo tại **`build/libs/1.2.jar`**. Lệnh `runClient` dùng mã nguồn trong môi trường phát triển. Để kiểm tra bản phân phối, hãy dùng JAR vừa build trong một hồ sơ NeoForge riêng.

### Cấu trúc dự án

| Thư mục hoặc tệp | Nội dung |
| --- | --- |
| [Manifest sinh vật](docs/all_127_species_manifest.json) | ID, kích thước, hành vi, bố mẹ và tài nguyên của 127 loài |
| [Mã Java](src/main/java/com/dinoworldteam/dinoworld) | Đăng ký, AI, máy móc, hiển thị và kiểm thử |
| [Model](models) | Model, animation, texture và tệp chỉnh sửa Blockbench |
| [Dữ liệu gameplay](src/main/resources/dinoworld) | Cấu hình cân bằng và bố trí Vực Sâu Sculk |
| [Tài nguyên sinh sẵn](src/generated/resources) | Công thức, ngôn ngữ, công trình, chiều không gian và sách |
| [Công cụ](tools) | Các script tạo và kiểm tra dữ liệu |

Xem [hướng dẫn tài nguyên](ASSETS.md) trước khi thay đổi manifest. Có thể kiểm tra model và công trình với `python tools/validate_models.py`, `python tools/validate_ancient_structures.py` và `python tools/validate_deep_dark.py`.

## Kiểm tra bản 1.2

Bản 1.2 đã vượt qua 20 GameTest. Trong thử nghiệm chơi đơn, cả ba cổng đều tìm được chỗ đáp khi chunk gốc chưa tải và chặn dịch chuyển khi không còn chỗ an toàn. Lần đầu tạo vùng đất mới có thể mất vài giây. Một lượt vào Kỷ Khủng Long ghi nhận máy chủ chậm khoảng 2,1 giây. Chưa kiểm chứng các tình huống này trên máy chủ nhiều người.

## Báo lỗi

Khi [mở issue](https://github.com/nguyendoducanh2006-ai/dinoworld/issues), hãy ghi phiên bản mod, NeoForge và GeckoLib, chế độ chơi, các bước tái hiện và đoạn log liên quan. Với lỗi địa hình hoặc dịch chuyển, hãy thêm seed, chiều không gian và tọa độ nếu có thể chia sẻ. Xóa dữ liệu cá nhân trước khi đăng log.

## Giấy phép

DinoWorld sử dụng **All Rights Reserved** theo [khai báo của mod](src/main/resources/META-INF/neoforge.mods.toml).
