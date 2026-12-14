"""Generate bilingual DinoWorld Guidebook data (100% of all 620 mod items), 32x32 codex icon, crafting recipe, and lang keys."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/all_127_species_manifest.json"
GAMEPLAY = ROOT / "src/main/resources/dinoworld/gameplay.json"
OUT = ROOT / "src/generated/resources"
ASSETS = OUT / "assets/dinoworld"
DATA = OUT / "data/dinoworld"

ICE_IDS = {"great_auk", "haasts_eagle", "passenger_pigeon", "basilosaurus", "stellers_sea_cow"}

BIOMES = {
    "cycad_lowlands": ("Cycad Lowlands", "Đồng bằng tuế"),
    "fern_forest": ("Fern Forest", "Rừng dương xỉ"),
    "ice_valley": ("Ice Valley", "Thung lũng băng"),
    "mammoth_steppe": ("Mammoth Steppe", "Thảo nguyên ma mút"),
    "glacial_taiga": ("Glacial Taiga", "Rừng lá kim băng giá"),
    "paleo_marsh": ("Prehistoric Marsh", "Đầm lầy tiền sử"),
    "fossil_river": ("Fossil River", "Sông hóa thạch"),
    "ammonite_sea": ("Ammonite Sea", "Biển cúc đá"),
    "volcanic_highlands": ("Volcanic Highlands", "Cao nguyên núi lửa"),
    "glacial_sea": ("Glacial Sea", "Biển băng"),
    "meltwater_river": ("Meltwater River", "Sông băng tan"),
}


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def entry(
    eid,
    cat,
    en_title,
    vi_title,
    items,
    en_body,
    vi_body,
    formula_inputs=None,
    formula_output="",
    formula_en="",
    formula_vi="",
):
    return {
        "id": eid,
        "category": cat,
        "enTitle": en_title,
        "viTitle": vi_title,
        "items": items,
        "enBody": en_body,
        "viBody": vi_body,
        "formulaInputs": formula_inputs or [],
        "formulaOutput": formula_output,
        "formulaLabelEn": formula_en,
        "formulaLabelVi": formula_vi,
    }


def render_guidebook_icon():
    """Draw 32x32 gilded leather DinoWorld codex icon with amber emblem and ribbon."""
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Outer silhouette & drop edge
    d.rectangle((5, 3, 27, 27), fill=(26, 62, 52, 255), outline=(14, 20, 18, 255))
    # Spine shadow & leather ridges
    d.rectangle((5, 4, 8, 26), fill=(18, 40, 34, 255))
    d.line((9, 4, 9, 26), fill=(42, 92, 76, 255))
    # Layered cream pages at bottom & right fore-edge
    d.rectangle((8, 25, 26, 26), fill=(236, 222, 190, 255))
    d.line((8, 26, 26, 26), fill=(196, 178, 140, 255))
    d.line((26, 5, 26, 25), fill=(224, 208, 174, 255))
    # Cover highlight & border
    d.line((10, 4, 25, 4), fill=(52, 114, 92, 255))
    d.rectangle((10, 5, 24, 24), fill=(32, 76, 63, 255))
    # Golden spine bands
    for sy in (7, 15, 22):
        d.line((6, sy, 8, sy), fill=(232, 186, 74, 255))
    # Brass corner clasps (top-right & bottom-right)
    for x0, y0 in ((22, 4), (22, 21)):
        d.rectangle((x0, y0, x0 + 3, y0 + 3), fill=(228, 178, 66, 255))
        im.putpixel((x0 + 2, y0 + 1), (255, 238, 165, 255))
    # Center gilded oval plaque + amber DNA/fossil crest
    d.rectangle((12, 8, 22, 20), fill=(214, 162, 54, 255), outline=(120, 82, 24, 255))
    d.rectangle((13, 9, 21, 19), fill=(242, 198, 86, 255))
    # Tiny stylized glowing teal helix / fossil tooth motif inside medallion
    for py in range(11, 18):
        dx = -1 if py % 2 == 0 else 1
        im.putpixel((17 + dx, py), (32, 198, 172, 255))
        im.putpixel((17 - dx, py), (18, 108, 96, 255))
    im.putpixel((17, 14), (255, 244, 180, 255))
    # Crimson silk bookmark ribbon peeking out at bottom
    d.rectangle((12, 26, 14, 29), fill=(186, 42, 48, 255))
    im.putpixel((12, 30), (186, 42, 48, 255))
    im.putpixel((14, 30), (186, 42, 48, 255))
    im.putpixel((13, 29), (120, 22, 28, 255))
    return im


def write_icon_preview(icon, out_path):
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    bg = Image.new("RGBA", (340, 240), (24, 28, 36, 255))
    d = ImageDraw.Draw(bg)
    ft = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16) if Path("C:/Windows/Fonts/segoeuib.ttf").exists() else ImageFont.load_default()
    fs = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 12) if Path("C:/Windows/Fonts/segoeui.ttf").exists() else ImageFont.load_default()
    d.text((16, 14), "CẨM NANG DINOWORLD (32×32)", font=ft, fill=(240, 244, 250, 255))
    d.rounded_rectangle((16, 48, 184, 216), radius=10, fill=(38, 46, 58, 255), outline=(74, 88, 108, 255))
    bg.alpha_composite(icon.resize((144, 144), Image.NEAREST), (28, 56))
    d.text((100, 206), "Phóng đại 4.5×", font=fs, fill=(176, 192, 210, 255), anchor="mm")

    # True 3x MC slot preview
    sx, sy = 216, 86
    d.rounded_rectangle((200, 48, 324, 216), radius=10, fill=(198, 198, 198, 255), outline=(85, 85, 85, 255))
    d.rectangle((sx, sy, sx + 53, sy + 53), fill=(139, 139, 139, 255))
    d.line((sx, sy, sx + 50, sy), fill=(55, 55, 55, 255), width=3)
    d.line((sx, sy, sx, sy + 50), fill=(55, 55, 55, 255), width=3)
    d.line((sx + 3, sy + 52, sx + 53, sy + 52), fill=(255, 255, 255, 255), width=3)
    d.line((sx + 52, sy + 3, sx + 52, sy + 53), fill=(255, 255, 255, 255), width=3)
    bg.alpha_composite(icon.resize((48, 48), Image.NEAREST), (sx + 3, sy + 3))
    d.text((262, 162), "Ô túi đồ 3×", font=fs, fill=(48, 48, 48, 255), anchor="mm")
    bg.save(p)
    print(f"Saved guidebook icon preview to {p}")


def build_overview():
    return [
        entry(
            "overview_start",
            "overview",
            "1. First Steps & Archaeology",
            "1. Khởi đầu & Khảo cổ học",
            ["mesozoic_fossil_ore", "archaeology_analyzer", "ancient_inscribed_stone", "ancient_explorer_map"],
            "1) Mine Mesozoic Fossil Ore underground across the Overworld (Y -48..96) and Ice Age Fossil Ore in snowy/frozen biomes using any iron+ pickaxe.\n\n"
            "2) Right-click Inscribed Stones on the Archaeology Analyzer to unlock species lore inside your Field Scanner Book, with a 35% chance to obtain an Ancient Map Fragment.\n\n"
            "3) Right-click Prehistoric Plant Fossils on the Archaeology Analyzer to restore extinct ferns, saplings, and aquatic flora.\n\n"
            "4) Combine 8 Ancient Map Fragments + 1 Empty Map into an Ancient Explorer Map: use in the Overworld to find prehistoric ruins/craters, or in The End to locate an End City holding the Time Machine.",
            "1) Dùng cuốc (từ Sắt trở lên) đào Quặng Hóa Thạch Khủng Long khắp Overworld (Y -48..96) và Quặng Băng Hà tại vùng băng tuyết.\n\n"
            "2) Chuột phải Đá khắc cổ vào Máy giải mã khảo cổ để mở khóa hồ sơ loài cho Sổ khảo sát và có 35% tỉ lệ rơi Mảnh bản đồ cổ.\n\n"
            "3) Chuột phải Hóa thạch thực vật vào Máy giải mã khảo cổ để khôi phục cây gỗ, dương xỉ hoặc thủy sinh cổ đại.\n\n"
            "4) Ghép 8 Mảnh bản đồ cổ + 1 Bản đồ trống thành Bản đồ thám hiểm cổ: bấm dùng ở Overworld để tìm di tích/núi lửa/hố thiên thạch, hoặc ở The End để tìm End City chứa Cỗ máy thời gian.",
        ),
        entry(
            "overview_dna_hatch",
            "overview",
            "2. DNA Extraction & Incubation",
            "2. Chiết xuất DNA & Ấp trứng",
            ["dna_analyzer", "egg_incubator", "t_rex_dna", "t_rex_embryo"],
            "1) Insert Mesozoic fossils into the DNA Analyzer to extract warm-era DNA, or Ice Age fossils/Frozen Meat to extract cold-era DNA.\n\n"
            "2) Hold a natural species DNA in your main hand and a Vanilla Chicken Egg in your offhand, then right-click the DNA Analyzer to produce a viable Embryo.\n\n"
            "3) Prehistoric eggs and embryos CANNOT hatch on the ground. Place them in an Egg Incubator and leave clear space directly above for the baby.\n\n"
            "4) Incubation needs 2400 progress (~120 s at >= 30°C; slows by half below 30°C). Place a Magma Block underneath to add +5°C. Shift-right-click empty-handed to retrieve.",
            "1) Cho hóa thạch Khủng Long vào Máy phân tích DNA để tách DNA kỷ Khủng Long; hoặc cho hóa thạch/Thịt đông lạnh Kỷ Băng Hà để tách DNA kỷ Băng Hà.\n\n"
            "2) Cầm DNA loài tự nhiên ở tay chính + Trứng gà (Egg) ở tay phụ, chuột phải vào Máy phân tích DNA để tạo Phôi.\n\n"
            "3) Trứng & phôi tiền sử BẮT BUỘC đặt vào Máy ấp trứng (đặt xuống đất sẽ không nở). Chừa khoảng trống ngay phía trên máy để con non ra đời.\n\n"
            "4) Chu kỳ ấp chuẩn 2.400 đơn vị (~120 giây khi >= 30°C; chậm gấp đôi dưới 30°C). Đặt Khối Magma ngay dưới máy ấp để tăng +5°C. Giữ Shift + chuột phải tay không để lấy trứng ra.",
        ),
        entry(
            "overview_care_tame",
            "overview",
            "3. Survival Needs, Growth, Friendliness & Taming",
            "3. Nuôi lớn, Độ thân thiện & Cưỡi",
            ["field_scanner_book", "feeder", "growth_serum", "stunt_elixir", "dino_saddle"],
            "GROWTH & SIZE CONTROL (0-100%): Hatched babies start tiny (0.35x scale) and grow continuously over 720,000 ticks (30 Minecraft days) to 1.0x adult size. Right-click with Growth Serum (+5% growth / 1.5 days, 20 doses 0%->100%, -5 Friendliness) to speed up maturity, or Stunt Elixir (-5% / 1.5 days & freezes size) to keep adorable mini pets!\n\n"
            "HUNGER, FRIENDLINESS & OVERHEAD BARS: Approach any creature to see live overhead Hunger & Friendliness bars (plus Growth % when young/mini and golden [Saddle]). Feeding restores Hunger & Friendliness (+4..+15). Below 25 Friendliness takes 1.5x damage; below 15 causes stress damage; below 20 turns hostile & bucks off riders!\n\n"
            "OWNER RIDING (85 LARGE SPECIES): Once tamed, grown (>= 80% size), and >= 25 Friendliness, right-click a large dinosaur with a Prehistoric Riding Saddle (or vanilla Saddle) so its OWNER can ride with an empty hand! Jump/fly with Space, steer 3D swimming (auto Water Breathing, extended 4m/2m lungs, never drowns while ridden) & 3D flight by camera pitch, and Shift+Shears to remove the saddle.\n\n"
            "3-TIER TAMING: Tier 1 = Basic Taming Treat; Tier 2 (large predators) = Basic Tranq Rifle + Amber/Glacial Treat; Tier 3 (18 Hybrids) = Apex Tranq Rifle + Apex Treat + keep Hunger/Thirst >= 60 for 10 s.",
            "NUÔI LỚN & CHỈNH KÍCH THƯỚC (0–100%): Con non vừa nở nhỏ xíu (tỉ lệ 0.35×) và lớn dần theo thời gian (720.000 tick = 30 ngày Minecraft lên 1.0× trưởng thành). Chuột phải Huyết thanh tăng trưởng (+5% phát triển / 1,5 ngày, 20 lọ từ 0%->100%, giảm 5 Thân thiện) để lớn nhanh, hoặc Tinh chất thu nhỏ (-5% / 1,5 ngày & khóa kích thước) để giữ thú cưng tí hon!\n\n"
            "ĐỘ ĐÓI, ĐỘ THÂN THIỆN & THANH TRẠNG THÁI: Lại gần sinh vật để thấy thanh Đói, Thân thiện, % lớn và huy hiệu [Yên] ngay trên đầu. Cho ăn hồi no kèm +4..+15 Thân thiện. Dưới 25 Thân thiện nhận 1.5× sát thương; dưới 15 tụt máu; dưới 20 nổi điên tấn công chủ & hất ngã người cưỡi!\n\n"
            "CƠ CHẾ CHỦ NHÂN CƯỠI KHỦNG LONG LỚN (85/127 LOÀI): Sau khi thuần hóa, lớn >= 80% và Thân thiện >= 25, gắn Yên cưỡi khủng long (hoặc Yên ngựa thường) để CHỈ CHỦ SỞ HỮU chuột phải tay không cưỡi! Nhấn Space nhảy/cất cánh bay 3D, lặn 3D dưới nước có phổi trâu (4 phút biển / 2 phút lưỡng cư, cả thú lẫn chủ không bị ngạt & được Thở dưới nước), Shift+Tay không đổi lệnh Ngồi/Theo, Shift+Kéo tháo yên.\n\n"
            "THUẦN HÓA 3 CẤP: Cấp 1 = Thức ăn kết bạn; Cấp 2 = Súng gây mê cơ bản + Mồi hổ phách/băng hà; Cấp 3 (18 Con lai) = Súng tối thượng + Mồi ổn định lai + giữ Đói/Khát >= 60 trong 10 giây.",
        ),
        entry(
            "overview_hybrids",
            "overview",
            "4. Hybrid Splicing Chamber",
            "4. Lai tạo 18 loài Hybrid & Siêu lai",
            ["dna_splicer", "hybrid_splicing_chamber", "indominus_rex_embryo", "indoraptor_embryo"],
            "1) Start by crafting a DNA Splicer benchtop block, then upgrade it into a 2-block-tall Hybrid Splicing Chamber using Iron Blocks, Diamond, and Amethyst Block.\n\n"
            "2) Hold Parent A's DNA in one hand and Parent B's DNA in the other hand (hand order is interchangeable), keep at least 1 Amethyst Shard in your inventory, and right-click either half of the Chamber.\n\n"
            "3) All 18 Hybrids & Superhybrids (such as Indominus rex, Indoraptor, Monostegotops, Scorpius Rex equivalents, and aquatic/aerial hybrids) cannot spawn naturally — check each hybrid's page in the Species tab for its exact parent pair!",
            "1) Chế tạo Máy ghép DNA (1 block), sau đó nâng cấp thành Buồng ghép phôi lai cao 2 block bằng Khối sắt, Kim cương và Khối thạch anh tím.\n\n"
            "2) Cầm DNA bố và DNA mẹ ở hai tay (không phân biệt trái/phải), mang theo 1 Mảnh thạch anh tím trong túi đồ rồi chuột phải vào phần trên hoặc dưới của buồng.\n\n"
            "3) Toàn bộ 18 loài Lai & Siêu lai (Indominus rex, Indoraptor, Monostegotops...) không sinh tự nhiên ngoài thế giới. Tra từng loài trong tab 'Sinh vật' để xem chính xác cặp DNA bố mẹ.",
        ),
        entry(
            "overview_eras_bosses",
            "overview",
            "5. Time Travel & 2 Era Bosses",
            "5. Du hành thời gian & 2 Boss 400 HP",
            ["time_machine", "mesozoic_portal_key", "ice_age_portal_key", "boss_locator_map"],
            "1) Find a Time Machine in End City treasure chests (locatable with Ancient Explorer Map inside The End) and place it down.\n\n"
            "2) Insert or right-click a Mesozoic Portal Core or Ice Age Portal Core into the Time Machine to build a 4x5 prehistoric portal frame to its right.\n\n"
            "3) Step through to arrive safely on a landing terrace (no boss at spawn!). Explore Era Vaults & Cryo Outposts to find Boss Locator Maps, then travel to distributed Boss Arenas spaced >= 1000 blocks apart.",
            "1) Tìm Cỗ máy thời gian trong rương End City (dùng Bản đồ thám hiểm cổ ngay tại The End để định vị) rồi đặt xuống.\n\n"
            "2) Nạp hoặc chuột phải Lõi cổng Kỷ Khủng Long / Kỷ Băng Hà vào Time Machine để mở cánh cổng không gian kích thước 4×5 ngay bên phải máy.\n\n"
            "3) Bước qua cổng để tới điểm đáp an toàn (chưa gặp Boss ngay). Tìm các Đền DNA Khủng Long / Trạm Băng Hà lấy Bản đồ định vị Boss Kỷ nguyên để dẫn tới các Đấu trường Boss cách nhau ít nhất 1000 block.",
        ),
        entry(
            "overview_four_items",
            "overview",
            "6. Identifying the 4 Species Items",
            "6. Phân biệt 4 loại vật phẩm từng loài",
            ["triceratops_dna", "triceratops_embryo", "triceratops_egg", "triceratops_spawn_egg"],
            "Every one of the 127 prehistoric species has 4 visually distinct 32x32 items:\n\n"
            "- DNA Bio-Card (Square steel card w/ helix bar): Extracted from fossils/DNA Analyzer; used as blueprint in DNA Analyzer or Hybrid Chamber.\n"
            "- Embryo Bio-Pod (Vertical steel-capped glowing glass tube w/ juvenile inside): Created from DNA+Egg or Hybrid splicing; hatch inside Egg Incubator.\n"
            "- Natural Egg (Speckled prehistoric shell w/ species head crest, no lab metal): Survivable hatchable egg; place in Egg Incubator.\n"
            "- Spawn Egg (Speckled egg on steel pedestal w/ diet LED & full-body adult): Creative-mode instant spawner.",
            "Mỗi trong 127 loài đều có 4 vật phẩm 32×32 tách biệt hình dáng rõ ràng:\n\n"
            "- Thẻ DNA (Thẻ thép vuông có cột xoắn kép): Tách từ hóa thạch ở Máy phân tích DNA; dùng ghép phôi hoặc lai tạo.\n"
            "- Ống Phôi (Ống thủy tinh đứng 2 nắp thép chứa con non): Tạo từ DNA+Trứng gà hoặc Buồng lai; đem đặt vào Máy ấp trứng.\n"
            "- Trứng tự nhiên (Trứng đốm vỏ tự nhiên in đầu loài, không đế máy): Đặt vào Máy ấp trứng để ấp nở.\n"
            "- Trứng triệu hồi (Trứng gắn chân đế thép có đèn báo & mô hình trưởng thành): Dùng trong chế độ Sáng tạo để thả sinh vật ngay lập tức.",
        ),
    ]


def build_machines():
    return [
        entry(
            "machine_dna_analyzer",
            "machines",
            "DNA Analyzer",
            "Máy phân tích DNA",
            ["dna_analyzer"],
            "Right-click empty-handed (or with any non-sample item) to open its 3-slot Cyan Lab GUI (Sample/DNA slot, Egg slot, Output slot with DNA progress bar), OR use directly in hand (15% processing risk of sample failure):\n"
            "1) Mesozoic Fossil -> random Dinosaur-era DNA (60 ticks in GUI).\n"
            "2) Ice Age Fossil / Frozen Meat -> random Ice-Age DNA.\n"
            "3) Natural DNA + Chicken Egg -> Species Embryo.",
            "Chuột phải tay không (hoặc vật phẩm thường) để mở giao diện phòng Lab 3 ô (ô Mẫu/DNA, ô Trứng gà, ô Kết quả kèm thanh tiến độ 60 tick), HOẶC thao tác nhanh bằng tay (có 15% tỷ lệ hỏng mẫu vật):\n"
            "1) Hóa thạch Khủng Long -> DNA Kỷ Khủng Long.\n"
            "2) Hóa thạch Băng Hà hoặc Thịt đông lạnh -> DNA Kỷ Băng Hà.\n"
            "3) DNA loài tự nhiên + Trứng gà -> Phôi sinh vật.",
            ["mesozoic_fossil", "minecraft:egg"],
            "t_rex_dna",
            "Input Sample + Egg -> DNA / Embryo",
            "Nạp hóa thạch lấy DNA • Cầm DNA + Trứng tạo Phôi",
        ),
        entry(
            "machine_archaeology_analyzer",
            "machines",
            "Archaeology Analyzer",
            "Máy giải mã khảo cổ",
            ["archaeology_analyzer"],
            "Right-click empty-handed (or any tool) to open its 3-slot Copper Lab GUI (Input slot, Find slot, Bone Meal Byproduct slot; 50 ticks), OR right-click stones/plant fossils directly:\n"
            "1) Ancient Inscribed Stone -> permanently unlocks 1 species dossier for your Field Scanner Book, with 35% chance for an Ancient Map Fragment (+ Bone Meal in GUI).\n"
            "2) Prehistoric Plant Fossil -> restores a random ancient sapling, fern, or aquatic plant.",
            "Chuột phải tay không (hoặc cầm dụng cụ) để mở giao diện Khảo cổ 3 ô (ô Nạp mẫu, ô Kết quả, ô Phụ phẩm Bột xương; 50 tick), HOẶC dùng nhanh trực tiếp:\n"
            "1) Đá khắc cổ -> mở khóa vĩnh viễn 1 hồ sơ loài vào Sổ khảo sát + 35% rơi Mảnh bản đồ cổ (+ Bột xương trong GUI).\n"
            "2) Hóa thạch thực vật -> khôi phục ngẫu nhiên 1 cây giống, dương xỉ hoặc thủy sinh cổ.",
            ["ancient_inscribed_stone"],
            "ancient_map_fragment",
            "35% Chance per Stone + Unlocks Lore",
            "Mở khóa hồ sơ loài & 35% rơi Mảnh bản đồ",
        ),
        entry(
            "machine_egg_incubator",
            "machines",
            "Egg Incubator",
            "Máy ấp trứng",
            ["egg_incubator"],
            "Right-click to open the Thermal Incubator GUI featuring a live 0-45°C thermometer gauge, Egg/Embryo slot, Heater Fuel slot (+6°C from Coal, Charcoal, Blaze Powder, or Magma Block), and percentage bar (or right-click an Embryo/Egg directly to insert).\n\n"
            "Needs 2400 progress ticks (~120 s at >= 30°C; slows by half below 30°C). A Magma Block below adds +5°C. Leave 1+ air space above for hatching!",
            "Chuột phải để mở giao diện Máy ấp trứng gồm nhiệt kế 0–45°C, ô Trứng/Phôi, ô Nhiên liệu sưởi (+6°C khi đặt Than, Than gỗ, Bột quỷ lửa hoặc Khối Magma) và thanh % ấp (hoặc cầm Trứng/Phôi chuột phải để đặt nhanh).\n\n"
            "Đủ 2.400 tiến độ (~120 giây ở >= 30°C; chậm gấp đôi dưới 30°C). Đặt Khối Magma ngay dưới máy thêm +5°C. Nhớ chừa ô trống phía trên để con non nở!",
            ["t_rex_embryo", "minecraft:magma_block"],
            "t_rex_egg",
            "Incubates Embryos & Natural Eggs (Heat >= 30°C)",
            "Ấp Phôi & Trứng thành con non (Magma/Nhiên liệu tăng nhiệt)",
        ),
        entry(
            "machine_dna_splicer",
            "machines",
            "DNA Splicer (Base Bench)",
            "Máy ghép DNA (Bệ cơ bản)",
            ["dna_splicer"],
            "Starter laboratory workbench crafted from Iron Ingots, Glass, Redstone, and a Crafting Table.\n\n"
            "It serves as the core crafting component needed to upgrade into the 2-block-tall Hybrid Splicing Chamber. Right-clicking it directly reminds you to complete the upgrade.",
            "Bàn ghép gen cấp khởi đầu chế tạo từ Phôi sắt, Kính, Redstone và Bàn chế tạo.\n\n"
            "Vật phẩm này là linh kiện bắt buộc để chế tạo nâng cấp lên Buồng ghép phôi lai 2 tầng. Bấm trực tiếp vào bệ này sẽ nhắc bạn nâng cấp buồng lai.",
        ),
        entry(
            "machine_hybrid_chamber",
            "machines",
            "Hybrid Splicing Chamber (2 Blocks)",
            "Buồng ghép phôi lai (Cao 2 block)",
            ["hybrid_splicing_chamber"],
            "Requires 2 vertical blocks of clearance when placing. Used to create all 18 Hybrid and Superhybrid species!\n\n"
            "GUI MODE: Right-click either half (empty-handed or with 1 item) to open its shared 4-slot Bio-Violet GUI: insert DNA A + DNA B and feed Purple Mutagen DNA (holds up to 256; each splice randomly consumes 30–100 Purple Mutagen DNA with a 20% mutation failure risk).\n"
            "QUICK MODE: Hold Parent 1 DNA + Parent 2 DNA in main/offhand with 30–100 Purple Mutagen DNA in your inventory and right-click either half.",
            "Chiếm 2 block theo chiều cao khi đặt xuống. Dùng để lai tạo toàn bộ 18 loài Hybrid & Siêu lai!\n\n"
            "GIAO DIỆN: Chuột phải nửa trên hoặc dưới (khi không cầm đủ 2 DNA) để mở chung giao diện Lai 4 ô: đặt DNA A + DNA B và nạp DNA Đột Biến Tím (chứa tối đa 256; mỗi lần lai tiêu hao ngẫu nhiên 30–100 DNA Đột Biến Tím, tỷ lệ thất bại 20%).\n"
            "THAO TÁC NHANH: Cầm 2 DNA ở hai tay + 30–100 DNA Đột Biến Tím trong túi rồi chuột phải.",
            ["t_rex_dna", "velociraptor_dna", "mutagen_dna"],
            "indominus_rex_embryo",
            "2 DNAs + 30–100 Purple Mutagen DNA -> Hybrid Embryo",
            "2 DNA bố mẹ + 30–100 DNA Đột Biến Tím -> Phôi Lai",
        ),
        entry(
            "machine_food_synthesizer",
            "machines",
            "Food Synthesizer",
            "Máy sản xuất thức ăn",
            ["food_synthesizer"],
            "Right-click empty-handed (or with 1 item) to open its 3-slot Green Bio-Feed GUI (combines 2 same-slot OR 1+1 matching-diet ingredients in 40 ticks), OR right-click with 2+ matching raw foods in hand:\n"
            "- Meat (beef/pork/chicken/mutton/rabbit) x2 -> Carnivore Ration (+45 Hunger)\n"
            "- Crops/Plants (wheat/carrot/beetroot/kelp/apple) x2 -> Herbivore Ration\n"
            "- Fish (cod/salmon/tropical fish) x2 -> Fish Ration\n"
            "- Spider Eye / Fermented Spider Eye x2 -> Insect Ration",
            "Chuột phải tay không (hoặc 1 vật phẩm) để mở giao diện Máy sản xuất thức ăn 3 ô (gộp 2 cùng ô hoặc 1+1 cùng nhóm thức ăn trong 40 tick), HOẶC cầm 2+ nguyên liệu cùng loại chuột phải:\n"
            "- Thịt sống (bò/lợn/gà/cừu/thỏ) ×2 -> Khẩu phần thịt (+45 đói)\n"
            "- Thực vật (lúa mì/cà rốt/củ dền/tảo bẹ/táo) ×2 -> Khẩu phần thực vật\n"
            "- Cá (cá tuyết/hồi/cá nhiệt đới) ×2 -> Khẩu phần cá\n"
            "- Mắt nhện / Mắt nhện lên men ×2 -> Khẩu phần côn trùng",
            ["minecraft:beef*2"],
            "carnivore_ration",
            "2× Matching Food -> 1× Concentrated Ration (+45 Hunger)",
            "2× Nguyên liệu cùng nhóm -> 1× Khẩu phần (Hồi +45 đói)",
        ),
        entry(
            "machine_feeder",
            "machines",
            "Automatic Feeder",
            "Máng ăn tự động",
            ["feeder"],
            "Holds 6 separate stacks of Rations or compatible vanilla food items (mixed diets supported!) and feeds hungry prehistoric creatures automatically within a 12-block radius!\n\n"
            "Right-click empty-handed (or non-food item) to open its 6-slot GUI with 4 live diet-stock gauges (Meat / Plants / Fish / Insect). Right-click with food to deposit quickly, or Shift+Right-click empty-handed to withdraw Slot 1.",
            "Chứa tối đa 6 ngăn (tối đa 6 stack trộn nhiều loại thức ăn khác nhau!) và tự động cho sinh vật tiền sử ăn trong bán kính 12 block!\n\n"
            "Chuột phải tay không (hoặc vật phẩm không phải thức ăn) để mở giao diện 6 ô kèm 4 thanh đo dự trữ theo nhóm (Thịt / Thực vật / Cá / Côn trùng). Cầm thức ăn chuột phải để nạp nhanh.",
        ),
        entry(
            "machine_time_machine",
            "machines",
            "Time Machine",
            "Cỗ máy thời gian",
            ["time_machine"],
            "Recovered from End City treasure chests (use Ancient Explorer Map inside The End to locate End Cities).\n\n"
            "GUI MODE: Right-click empty-handed (or non-core item) to open its Chrono-Gold GUI, insert a Mesozoic or Ice Age Portal Core, check portal clearance, and click 'Ignite Portal' (spawns a 2-block gate right above!).\n"
            "QUICK MODE: Right-click a placed Time Machine directly with a Portal Core on any face with 2 open air blocks.",
            "Thu hồi từ rương kho báu End City (dùng Bản đồ thám hiểm cổ ngay tại The End để định vị End City).\n\n"
            "GIAO DIỆN: Chuột phải tay không (hoặc vật phẩm khác) để mở giao diện Cỗ máy thời gian, đặt Lõi cổng, xem trạng thái không gian và bấm nút 'Mở cổng ngay' (tạo cổng 2 tầng ngay phía trên máy!).\n"
            "THAO TÁC NHANH: Cầm Lõi cổng chuột phải trực tiếp vào mặt máy có 2 ô trống.",
            ["time_machine", "mesozoic_portal_key"],
            "mesozoic_portal_key",
            "Use Portal Core on Placed Machine -> Open Era Portal",
            "Chạm Lõi cổng hoặc dùng nút Mở cổng -> Mở cổng kỷ nguyên",
        ),
    ]


def build_fossils(gp):
    items = gp["items"]
    blocks = gp["blocks"]
    out = []
    ore_notes = {
        "mesozoic_fossil_ore": ("Overworld stone veins (Y -48..96).", "Sinh tự nhiên trong đá khắp Overworld (Y -48..96)."),
        "deepslate_mesozoic_fossil_ore": ("Overworld deepslate veins (Y -48..0).", "Sinh trong đá sâu ở tầng sâu Overworld (Y -48..0)."),
        "ice_age_fossil_ore": ("Cold & snowy Overworld biomes (Snowy Plains, Snowy Taiga, Ice Spikes, Frozen Ocean/Peaks, Y -48..96).", "Sinh ở các quần xã lạnh & băng tuyết (Y -48..96)."),
        "deepslate_ice_age_fossil_ore": ("Deepslate veins beneath cold/frozen biomes (Y -48..0).", "Sinh trong đá sâu bên dưới các vùng băng tuyết (Y -48..0)."),
        "permafrost_ice_age_fossil_ore": ("Packed Ice pockets in Ice Spikes & frozen biomes.", "Sinh bên trong các khối băng nén ở vùng Đỉnh băng & quần xã đóng băng."),
    }
    for oid, (en_src, vi_src) in ore_notes.items():
        b = blocks[oid]
        is_ice = "ice_age" in oid
        drop_en = (
            "Drops Ancient Inscribed Stones, Prehistoric Plant Fossils, Ice Age Fossils, Frozen Meat, Glacial Relics, Bones, Bone Meal, and raw cold meats."
            if is_ice
            else "Drops Ancient Inscribed Stones, Prehistoric Plant Fossils, Mesozoic Fossils, Mesozoic Relics, Bones, and Bone Meal."
        )
        drop_vi = (
            "Rơi ngẫu nhiên: Đá khắc cổ, Hóa thạch thực vật, Hóa thạch Kỷ Băng Hà, Thịt đông lạnh, Di vật băng cổ, Xương, Bột xương và thịt lạnh."
            if is_ice
            else "Rơi ngẫu nhiên: Đá khắc cổ, Hóa thạch thực vật, Hóa thạch Khủng Long, Di vật hổ phách, Xương và Bột xương."
        )
        out.append(entry(
            f"fossil_{oid}",
            "fossils",
            b["en"],
            b["vi"],
            [oid],
            f"{en_src}\n\nRequires stone/iron+ pickaxe (Fortune helps yield drops; Silk Touch harvests the ore block).\n{drop_en}",
            f"{vi_src}\n\nDùng cuốc đào để thu thập vật phẩm khảo cổ.\n{drop_vi}",
        ))

    item_guides = {
        "ancient_inscribed_stone": (
            "Dropped by both Mesozoic & Ice Age fossil ores and found in Abandoned Research Stations.\nFeed into the Archaeology Analyzer to unlock species dossiers for your Field Scanner Book and roll a 35% chance for an Ancient Map Fragment.",
            "Rơi từ cả 2 họ quặng hóa thạch & rương Trạm nghiên cứu bỏ hoang.\nNạp vào Máy giải mã khảo cổ để mở khóa hồ sơ từng loài vào Sổ khảo sát và có 35% rơi Mảnh bản đồ cổ.",
            ["ancient_inscribed_stone"],
            "ancient_map_fragment",
            "Archaeology Analyzer -> Lore + 35% Map Fragment",
            "Máy giải mã khảo cổ -> Hồ sơ loài + 35% Mảnh bản đồ",
        ),
        "prehistoric_plant_fossil": (
            "Dropped by fossil ores.\nRight-click on the Archaeology Analyzer to restore a living ancient sapling, land fern, or aquatic plant.",
            "Rơi khi đào quặng hóa thạch.\nChuột phải vào Máy giải mã khảo cổ để khôi phục ngẫu nhiên 1 cây giống gỗ cổ, dương xỉ hoặc cây thủy sinh.",
            ["prehistoric_plant_fossil"],
            "lepidodendron_sapling",
            "Archaeology Analyzer -> Ancient Sapling / Plant",
            "Máy giải mã khảo cổ -> Cây giống / Thực vật cổ đại",
        ),
        "mesozoic_fossil": (
            "Common Mesozoic fossil from Mesozoic Fossil Ores and Excavation Ruins.\nProcess inside the DNA Analyzer to extract DNA from non-Ice-Age prehistoric species.",
            "Hóa thạch phổ biến từ Quặng Khủng Long & Di tích khai quật.\nNạp vào Máy phân tích DNA để chiết xuất ngẫu nhiên DNA các loài Kỷ Khủng Long.",
            ["mesozoic_fossil"],
            "t_rex_dna",
            "DNA Analyzer -> Dinosaur-Era DNA",
            "Máy phân tích DNA -> Thẻ DNA Kỷ Khủng Long",
        ),
        "ice_age_fossil": (
            "Preserved Cenozoic fossil from Ice Age Fossil Ores.\nFeed into the DNA Analyzer to extract Ice Age mammal, flightless bird, and marine mega-fauna DNA.",
            "Hóa thạch động vật Kỷ Băng Hà từ Quặng Băng Hà.\nNạp vào Máy phân tích DNA để tách thẻ DNA thú, chim không bay và hải thú Kỷ Băng Hà.",
            ["ice_age_fossil"],
            "woolly_mammoth_dna",
            "DNA Analyzer -> Ice-Age DNA",
            "Máy phân tích DNA -> Thẻ DNA Kỷ Băng Hà",
        ),
        "mutagen_dna": (
            "Volatile purple genetic catalyst crafted (x16) or mined from fossil ores and era vaults.\nRequired in random quantities of 30–100 per hybrid splicing attempt inside the Hybrid Splicing Chamber.",
            "Chất xúc tác gen đột biến tím chế tạo (x16) hoặc khai thác từ quặng hóa thạch và hầm DNA.\nMỗi lần lai tạo tiêu hao ngẫu nhiên từ 30–100 đơn vị trong Buồng ghép phôi lai.",
            ["minecraft:amethyst_shard*2", "minecraft:redstone*2", "minecraft:glowstone_dust*2", "minecraft:bone_meal", "minecraft:slime_ball*2"],
            "mutagen_dna",
            "Crafting Table (16x) / Fossil Ores -> Hybrid Chamber Tank",
            "Bàn chế tạo (x16) / Quặng hóa thạch -> Buồng ghép phôi lai",
        ),
        "boss_locator_map": (
            "Prehistoric tracker chart found inside Mesozoic DNA Vaults & Glacial DNA Outposts (or crafted late-game).\nRight-click inside Dinosaur Era or Ice Age Era to pinpoint the nearest Era Boss arena (each boss spaced >= 1000 blocks apart).",
            "Bản đồ định vị tìm thấy trong Đền DNA Khủng Long & Trạm Băng Hà (hoặc tự chế tạo).\nDùng bên trong Kỷ Khủng Long / Kỷ Băng Hà để đánh dấu Đấu trường Boss gần nhất (các Boss cách nhau >= 1000 block).",
            ["minecraft:ender_pearl*4", "ancient_map_fragment*2", "mutagen_dna*2", "ancient_explorer_map"],
            "boss_locator_map",
            "Era Vault Chests / Crafting Table -> Locates Nearest Boss",
            "Rương hầm DNA Kỷ nguyên / Bàn chế tạo -> Chỉ đường Boss gần nhất",
        ),
        "frozen_meat": (
            "Permafrost-preserved tissue mined exclusively from Ice Age Fossil Ores.\nProcess in the DNA Analyzer to extract Ice-Age DNA, or craft Glacial Taming Treats.",
            "Thịt đông lạnh bảo quản trong băng vĩnh cửu, chỉ rơi từ Quặng Băng Hà.\nCó thể nạp Máy phân tích DNA tách gen Kỷ Băng Hà hoặc dùng chế tạo Mồi thuần hóa băng hà.",
            ["frozen_meat"],
            "woolly_rhinoceros_dna",
            "DNA Analyzer -> Ice-Age DNA (or craft Glacial Treat)",
            "Máy phân tích DNA -> DNA Băng Hà (hoặc chế Mồi băng hà)",
        ),
        "mesozoic_relic": (
            "Rare amber fossil gemstone dropped by Mesozoic Fossil Ores and Excavation Ruins.\nEssential catalyst for Amber Taming Treats (Tier-2 predators), Apex Taming Treats (Hybrids), and Mesozoic Portal Cores.",
            "Đá quý hổ phách hiếm từ Quặng Khủng Long & Di tích khai quật.\nNguyên liệu cốt lõi để chế Mồi hổ phách (thú ăn thịt lớn), Mồi ổn định sinh vật lai và Lõi cổng Kỷ Khủng Long.",
        ),
        "glacial_relic": (
            "Rare cryo gemstone dropped by Ice Age Fossil Ores.\nEssential catalyst for Glacial Taming Treats (Ice Age predators), Apex Taming Treats, Ancient Glacier Ice, and Ice Age Portal Cores.",
            "Di vật băng hiếm rơi từ Quặng Kỷ Băng Hà.\nNguyên liệu bắt buộc để chế Mồi băng hà, Mồi ổn định sinh vật lai, Băng cổ đại và Lõi cổng Kỷ Băng Hà.",
        ),
        "ancient_map_fragment": (
            "Parchment shard (35% drop when decoding Ancient Inscribed Stones in the Archaeology Analyzer, plus ruin chests).\nCombine 8 Fragments + 1 Empty Map on a crafting table to forge an Ancient Explorer Map.",
            "Mảnh giấy cổ (tỉ lệ 35% khi giải mã Đá khắc cổ và trong rương di tích).\nGhép 8 Mảnh bản đồ cổ + 1 Bản đồ trống để tạo Bản đồ thám hiểm cổ.",
            ["ancient_map_fragment*8", "minecraft:map"],
            "ancient_explorer_map",
            "Crafting Table (8 Fragments + Map)",
            "Bàn chế tạo (8 Mảnh + 1 Bản đồ trống)",
        ),
        "ancient_explorer_map": (
            "Expedition locator map crafted from 8 Ancient Map Fragments + 1 Empty Map.\n- Right-click in the Overworld -> pins the nearest of 9 prehistoric landmarks: Abandoned Research Station, Fossil Excavation Ruins, Prehistoric Volcano, Meteor Impact Crater, Frozen Mammoth Cavern, Sunken Marine Lab, Ancient Amber Ziggurat, Ruined Aviary Biodome, or Jurassic Gate Outpost.\n- Right-click in The End -> pins the nearest End City holding the Time Machine!",
            "Bản đồ định vị thám hiểm ghép từ 8 Mảnh bản đồ cổ + 1 Bản đồ trống.\n- Bấm dùng tại Overworld -> chỉ hướng tới 9 công trình tiền sử: Trạm nghiên cứu, Khu khai quật, Núi lửa, Hố thiên thạch, Hang Ma Mút băng giá, Trạm đáy biển, Đền Hổ phách rừng rậm, Nhà kính vòm bay, hoặc Cổng Kỷ Jura & Tháp kiểm lâm.\n- Bấm dùng tại The End -> chỉ đường thẳng tới End City nơi giấu Cỗ máy thời gian!",
        ),
    }
    for iid, (en_b, vi_b, *fargs) in item_guides.items():
        r = items[iid]
        fi, fo, fle, flv = (fargs if len(fargs) == 4 else ([], "", "", ""))
        out.append(entry(f"fossil_{iid}", "fossils", r["en"], r["vi"], [iid], en_b, vi_b, fi, fo, fle, flv))
    return out


def build_gear(gp):
    items = gp["items"]
    specs = {
        "guidebook": (
            "You are reading it right now! Received automatically the first time you join a world, crafted early with 1 Book + 1 Bone, or grabbed from Slot 1 of the DinoWorld Creative Tab.\nUse tabs at the top or type any item, species, ore, or block name in the search box to inspect how it works and view recipes.",
            "Chính là cuốn cẩm nang bạn đang đọc! Tự động tặng 1 cuốn khi vào thế giới lần đầu, chế tạo sớm từ 1 Sách + 1 Xương, hoặc lấy tại ô đầu tiên của tab Sáng tạo DinoWorld.\nChọn tab phía trên hoặc gõ tên vật phẩm/loài vào ô tìm kiếm để tra cứu công dụng và công thức tức thì.",
        ),
        "field_scanner_book": (
            "Handy Bio-Radar tablet with 4 field capabilities:\n"
            "1) Right-click Dinosaur -> 4-page Dossier (Status, Needs, Lore, and live Taming & Ration Guide with shots needed).\n"
            "2) Shift+Right-click Owned Pet -> instantly cycle Follow / Stay / Roam orders.\n"
            "3) Right-click Air -> 48-block Bio-Radar pulse (highlights up to 8 nearby creatures/bosses with Glowing + compass distance).\n"
            "4) Shift+Right-click Air -> 3-page Expedition Log (unlocked records X/127, distressed pet locator, nearby contacts & biome telemetry) or right-click Era Bosses for Tactical Dossier!",
            "Máy quét sinh học cầm tay tích hợp 4 tính năng thực địa:\n"
            "1) Chuột phải Sinh vật -> Sổ hồ sơ 4 trang (Thông số, Đói/Khát/Độ mê, Hồ sơ giải mã và Trang 4 Cẩm nang thuần hóa + số phát gây mê còn lại).\n"
            "2) Shift + Chuột phải Thú cưng đã thuần -> Đổi nhanh lệnh Đi theo / Đứng yên / Tự do.\n"
            "3) Chuột phải Lên không trung -> Xung Radar 48 block làm phát sáng Glowing tới 8 sinh vật/Boss gần nhất kèm la bàn 8 hướng.\n"
            "4) Shift + Chuột phải Lên không trung -> Nhật ký 3 trang (thống kê X/127 loài, tọa độ thú cưng thiếu đồ ăn/nước, danh bạ lân cận); chuột phải Boss Thời Kỳ xem Hồ sơ Tác chiến!",
        ),
        "basic_tranq_rifle": (
            "Early-to-mid-game tranquilizer launcher (cooldown 32 ticks = 1.6 s) using Tranq Darts in your inventory. Adds +24 Torpor per hit; 4 hits (96 >= 80) sedate Tier-2 large carnivores (`*_sleeping` texture, immobilized for 60 s).\nNOTE: Cannot sedate Tier-3 Hybrids.",
            "Súng gây mê tầm trung (hồi chiêu 1,6 giây) bắn Phi tiêu gây mê trong túi đồ. Mỗi phát tích +24 Độ mê; 4 phát (96 >= 80) làm gục ngủ thú săn mồi Cấp 2 (bật dáng ngủ 60 giây).\nLƯU Ý: Vô hiệu với 18 loài Lai Cấp 3.",
        ),
        "apex_tranq_rifle": (
            "End-game Netherite tranquilizer launcher (cooldown 24 ticks = 1.2 s) firing Apex Tranq Darts. Adds +45 Torpor per hit and is REQUIRED to sedate Tier-3 Hybrids & Superhybrids (4 apex hits = 180 >= 165 Torpor to sleep).",
            "Súng gây mê cấp cuối từ Netherite (hồi chiêu 1,2 giây) dùng Phi tiêu gây mê cường hóa. Mỗi phát +45 Độ mê và là vũ khí BẮT BUỘC để gây mê 18 loài Lai/Siêu lai Cấp 3 (4 phát = 180 >= 165 để gục ngủ).",
        ),
        "tranq_dart": (
            "Standard tranquilizer ammunition fired automatically from inventory by the Basic Tranq Rifle (+24 Torpor per hit, 32-tick cooldown). Crafted 4 at a time.",
            "Đạn phi tiêu tiêu chuẩn cho Súng gây mê cơ bản (tự tiêu hao từ túi đồ khi bắn, +24 Độ mê mỗi phát). Mỗi lần chế tạo được 4 viên.",
        ),
        "apex_tranq_dart": (
            "Reinforced Echo Shard & Glowstone tranquilizer ammunition required by the Apex Tranq Rifle (+45 Torpor per hit; penetrates Hybrid resistance). Crafted 4 at a time.",
            "Đạn gây mê cường hóa từ Mảnh vang vọng & Bụi đá phát sáng dành riêng cho Súng gây mê tối thượng (+45 Độ mê mỗi phát, xuyên kháng mê của sinh vật lai). Chế tạo 4 viên mỗi lần.",
        ),
        "basic_taming_treat": (
            "Tier-1 Taming Treat crafted from Diamond, Apple & Wheat. Right-click directly on untamed herbivores or small Tier-1 creatures (HP < 60 or non-predator) without needing sedation.",
            "Thức ăn thuần hóa Cấp 1 chế tạo từ Kim cương, Táo và Lúa mì. Chuột phải trực tiếp lên loài ăn cỏ hoặc sinh vật nhỏ Cấp 1 để kết bạn ngay, không cần bắn mê.",
        ),
        "amber_taming_treat": (
            "Tier-2 Mesozoic Taming Treat crafted with a Mesozoic Relic. First sedate a large Dinosaur-era predator with the Basic Tranq Rifle, then feed this treat while it is asleep.",
            "Mồi thuần hóa Cấp 2 chế từ Di vật hổ phách. Bắt buộc bắn gây mê thú săn mồi lớn Kỷ Khủng Long cho đến khi gục ngủ rồi mới chuột phải mồi này để thuần hóa.",
        ),
        "glacial_taming_treat": (
            "Tier-2 Ice Age Taming Treat crafted with a Glacial Relic & Frozen Meat. First sedate an Ice-Age predator (Smilodon, Dire Wolf, Andrewsarchus, etc.), then feed while asleep.",
            "Mồi thuần hóa Cấp 2 chế từ Di vật băng cổ & Thịt đông lạnh. Bắn gây mê các loài săn mồi Kỷ Băng Hà cho đến khi gục ngủ rồi chuột phải cho ăn để thuần hóa.",
        ),
        "apex_taming_treat": (
            "Tier-3 Hybrid Bonding Treat crafted with a Netherite Block, Nether Star, and both Era Relics! Sedate the Hybrid with the Apex Tranq Rifle, feed this treat, and keep both Hunger >= 60 & Thirst >= 60 within 12 blocks for 10 seconds to bond.",
            "Mồi thuần hóa Cấp 3 chế từ Khối Netherite, Ngôi sao Nether và cả 2 Di vật thời đại! Gây mê sinh vật lai bằng Súng tối thượng, cho ăn mồi này rồi duy trì No >= 60, Nước >= 60 trong bán kính 12 block suốt 10 giây để hoàn tất liên kết.",
        ),
        "growth_serum": (
            "Bio-engineered growth accelerator (9-item 3x3 recipe). Right-click any growing dinosaur to instantly boost +5% growth (+1.5 Minecraft days; 20 doses from 0% to 100%) and resume maturation from stunted size.\nWARNING: Unnaturally forcing growth reduces Friendliness by -5! Feed Rations or raw food regularly so Friendliness never falls below 20 (owner hostility) or 15 (fatal stress).",
            "Huyết thanh thúc đẩy tăng trưởng (công thức 9 vật phẩm). Chuột phải lên khủng long đang lớn để cộng ngay +5% phát triển (+1,5 ngày Minecraft; cần 20 lọ từ 0% lên 100%) và giải phóng trạng thái thu nhỏ.\nCẢNH BÁO: Ép lớn làm giảm -5 Độ thân thiện! Hãy cho ăn thêm đều đặn để tránh Thân thiện tụt dưới 20 (tấn công chủ) hoặc dưới 15 (yếu dần rồi chết).",
        ),
        "stunt_elixir": (
            "Cryo-amethyst growth inhibitor (9-item 3x3 recipe). Right-click any dinosaur to shrink its size (-5% growth / -1.5 Minecraft days per dose, minimum 15%) and permanently freeze further aging so you can keep compact miniature companions. Apply Growth Serum anytime to resume growing!",
            "Tinh chất ức chế tăng trưởng từ băng & thạch anh tím (công thức 9 món). Chuột phải lên khủng long để thu nhỏ (-5% / -1,5 ngày Minecraft mỗi lọ, tối thiểu 15%) và khóa kích thước vĩnh viễn để nuôi thú mini. Dùng Huyết thanh tăng trưởng bất kỳ lúc nào để mở khóa lớn lại!",
        ),
        "dino_saddle": (
            "Armored prehistoric riding saddle (9-item 3x3 recipe: Leather, Iron, Red Wool, Dinosaur Bone & Gold). Right-click onto any tamed, grown (>= 80% size) large species (85/127 species) to equip it — vanilla Saddles also work! Only its owner can mount (Friendliness >= 25). Hold Shift + Shears to remove the saddle; drops safely if the mount dies.",
            "Yên cưỡi bọc xương khủng long chế tạo bằng 9 món 3×3 (Da, Sắt, Len đỏ, Xương khủng long & Vàng). Chuột phải lên khủng long lớn đã thuần hóa và trưởng thành >= 80% (85/127 loài) để gắn yên — Yên ngựa vanilla cũng dùng được! Chỉ chủ nhân mới được cưỡi (Thân thiện >= 25). Giữ Shift + Kéo để tháo yên; tự rơi yên khi thú chết.",
        ),
        "carnivore_ration": (
            "High-energy meat pack produced by the Food Synthesizer (+45 Hunger when loaded into a Feeder or fed by hand, vs +15 for raw meat). Accepted by carnivores & predatory theropods.",
            "Khẩu phần thịt nén sản xuất từ Máy sản xuất thức ăn (hồi +45 độ đói thay vì +15 như thịt thường). Dùng cho sinh vật ăn thịt trong Máng ăn hoặc cho ăn trực tiếp.",
            ["minecraft:beef*2"],
            "carnivore_ration",
            "Food Synthesizer (2× Meat)",
            "Máy sản xuất thức ăn (2× Thịt)",
        ),
        "herbivore_ration": (
            "Concentrated prehistoric salad pack (+45 Hunger vs +15 for raw crops). Accepted by herbivores.",
            "Khẩu phần thực vật cô đặc (hồi +45 độ đói so với +15 của nông sản thường). Dùng cho các loài ăn cỏ.",
            ["minecraft:wheat*2"],
            "herbivore_ration",
            "Food Synthesizer (2× Crops/Plants)",
            "Máy sản xuất thức ăn (2× Thực vật)",
        ),
        "fish_ration": (
            "Concentrated aquatic fish pack (+45 Hunger vs +15 for raw fish). Accepted by piscivores and aquatic marine reptiles/sharks.",
            "Khẩu phần cá nén (hồi +45 độ đói so với +15 cá thường). Dùng cho nhóm ăn cá, cá mập, bò sát biển & thằn lằn bay.",
            ["minecraft:cod*2"],
            "fish_ration",
            "Food Synthesizer (2× Fish)",
            "Máy sản xuất thức ăn (2× Cá)",
        ),
        "insect_ration": (
            "Protein insect pack (+45 Hunger vs +15 for Spider Eyes). Accepted by giant prehistoric arthropods & Meganeura.",
            "Khẩu phần côn trùng giàu đạm (hồi +45 độ đói so với +15 của Mắt nhện). Dùng cho nhóm chân khớp khổng lồ & chuồn chuồn Meganeura.",
            ["minecraft:spider_eye*2"],
            "insect_ration",
            "Food Synthesizer (2× Spider Eye)",
            "Máy sản xuất thức ăn (2× Mắt nhện)",
        ),
        "mesozoic_portal_key": (
            "Dimensional igniter for the Dinosaur Era (`dinoworld:dinosaur_era`). Right-click onto a placed Time Machine with 2 open air blocks next to/above it to open the amber Mesozoic Gate leading to Tyrant T. rex and volcanic biomes.",
            "Lõi kích hoạt chiều không gian Kỷ Khủng Long (`dinoworld:dinosaur_era`). Chuột phải vào Cỗ máy thời gian (cần 2 ô trống) để mở Cổng Kỷ Khủng Long tới đối đầu T. rex Bạo Chúa.",
        ),
        "ice_age_portal_key": (
            "Dimensional igniter for the Ice Age Era (`dinoworld:ice_age_era`). Right-click onto a placed Time Machine with 2 open air blocks next to/above it to open the cyan Glacial Gate leading to the Alpha Mammoth boss.",
            "Lõi kích hoạt chiều không gian Kỷ Băng Hà (`dinoworld:ice_age_era`). Chuột phải vào Cỗ máy thời gian để mở Cổng Kỷ Băng Hà tới thảo nguyên băng & boss Ma Mút Đầu Đàn.",
        ),
        "paleo_binoculars": (
            "48-block long-range optical wildlife scanner! Right-click any dinosaur or Era Boss from afar to inspect stats, variant (Normal / Alpha / Albino / Melanistic), and unlock species in your Field Discovery Log — earning milestone rewards at 5, 15, 35, and 70 species!",
            "Ống nhòm khảo sát tầm xa 48 block! Chuột phải sinh vật hoặc Boss từ xa để xem chỉ số, biến thể hiếm (Thường / Alpha / Bạch tạng / Hắc hóa) và ghi nhận loài mới — nhận thưởng cột mốc tại 5, 15, 35 và 70 loài!",
            ["minecraft:gold_ingot*4", "minecraft:copper_ingot*2", "minecraft:emerald*2"],
            "paleo_binoculars",
            "Crafting Table (3×3)",
            "Bàn chế tạo (3×3)",
        ),
        "dino_cryo_pod": (
            "Portable cryogenic containment capsule! Right-click your own tamed dinosaur to store it safely (preserving health, growth, saddle, and variant), then right-click any block in any dimension to release it.",
            "Hộp đông lạnh di động! Chuột phải lên khủng long đã thuần của bạn để thu gọn an toàn (giữ nguyên máu, kích thước, yên & biến thể), rồi chuột phải xuống đất ở bất kỳ chiều không gian nào để thả ra.",
            ["minecraft:iron_ingot*4", "minecraft:blue_ice", "minecraft:glass*2", "mutagen_dna", "minecraft:diamond"],
            "dino_cryo_pod",
            "Crafting Table (3×3)",
            "Bàn chế tạo (3×3)",
        ),
        "dino_tracker_collar": (
            "Beacon collar for tamed companions! Right-click your tamed dinosaur to attach a tracker tag, then right-click in the air anytime to ping exact (X, Y, Z) coordinates, distance, and 6s Glowing outline on all tracked pets.",
            "Vòng cổ định vị thú cưng! Chuột phải lên khủng long đã thuần để gắn chip, sau đó chuột phải lên không trung bất kỳ lúc nào để quét tọa độ (X, Y, Z), khoảng cách và làm phát sáng thú cưng.",
            ["minecraft:leather*4", "minecraft:copper_ingot*2", "minecraft:redstone*2", "minecraft:diamond"],
            "dino_tracker_collar",
            "Crafting Table (3×3)",
            "Bàn chế tạo (3×3)",
        ),
        "archaeology_brush": (
            "Precision camel-hair excavation brush. Mine fossil ores for bonus relics/DNA, or right-click sand, gravel, mud, and clay in ancient ruins to brush up hidden fossils and fragments!",
            "Chổi khảo cổ đầu lông mềm. Đào quặng hóa thạch tăng tỷ lệ rơi thêm mẫu vật, hoặc chuột phải lên cát, sỏi, bùn trong di tích để quét tìm hóa thạch ẩn!",
            ["minecraft:feather*3", "minecraft:copper_ingot*2", "minecraft:gold_ingot", "minecraft:stick"],
            "archaeology_brush",
            "Crafting Table (3×3)",
            "Bàn chế tạo (3×3)",
        ),
        "tyrant_scarab": (
            "Guaranteed drop: 1 from each defeated Tyrant T. rex boss, unaffected by Looting. Collect 2 and 2 Mammoth Scarabs for the Sculk Convergence Key. Regular T. rex do not drop this relic.",
            "Boss T. rex Bạo Chúa rơi chắc chắn 1 bọ hung mỗi lần bị đánh bại, không tăng bởi Looting. Cần 2 bọ hung này và 2 bọ hung Ma Mút để chế tạo Ấn Hội Tụ Sculk. T. rex thường không rơi vật phẩm này.",
        ),
        "mammoth_scarab": (
            "Guaranteed drop: 1 from each defeated Alpha Mammoth boss, unaffected by Looting. Collect 2 plus 2 Tyrant Scarabs. Existing boss trophies still drop normally.",
            "Boss Ma Mút Đầu Đàn rơi chắc chắn 1 bọ hung mỗi lần bị đánh bại, không tăng bởi Looting. Thu thập 2 cùng 2 bọ hung Bạo Chúa. Chiến tích boss cũ vẫn rơi bình thường.",
        ),
        "deep_dark_portal_key": (
            "Craft from 2 Tyrant Scarabs, 2 Mammoth Scarabs, 4 Echo Shards and 1 Nether Star. Right-click the intact 22x8 reinforced-deepslate frame in an Overworld Ancient City; its 20x6 interior must be empty. One key activates the whole reusable gate. Dismount to enter Sculk Abyss and follow the soul-lit bridge to challenge Sculk Sovereign in the final arena. Right-click the center Sculk Catalyst with another key to re-summon the boss.",
            "Ghép 2 bọ hung Bạo Chúa, 2 bọ hung Ma Mút, 4 Mảnh vọng âm và 1 Sao địa ngục. Chuột phải khung deepslate gia cố 22×8 nguyên vẹn tại Ancient City ở Overworld; lòng cổng 20×6 phải trống. Một ấn mở cả cổng, dùng lại không tốn thêm ấn. Xuống thú cưỡi để vào Vực Sâu Sculk, theo cầu đèn xanh tới đấu trường cuối gặp Chúa Tể Hư Vô Sculk. Dùng thêm Ấn lên Sculk Catalyst giữa sân để triệu hồi lại boss.",
            ["tyrant_scarab*2","mammoth_scarab*2","minecraft:echo_shard*4","minecraft:nether_star"],
            "deep_dark_portal_key","Crafting Table (3×3)","Bàn chế tạo (3×3)",
        ),
        "abyssal_boss_scale": (
            "Guaranteed drop (4–6 scales per defeat) from Sculk Sovereign, the final boss of the Sculk Abyss! Expose its Resonant Echo Core chest weak point (after big skills or by hitting it with an Apex Tranq Rifle dart) for 2.5× front damage, stagger, and self-healing, bypassing its 65% closed-shell reduction.",
            "Vật phẩm rơi chắc chắn (4–6 mảnh/lần hạ) từ Chúa Tể Hư Vô Sculk — Boss cuối Vực Sâu! Chờ lồng xương ngực mở sau đại chiêu (hoặc bắn bằng Súng gây mê tối thượng) để lộ Lõi Vọng Âm: đánh trực diện gây 2.5× sát thương, làm choáng Boss và tự hồi máu, bỏ qua lớp giảm 65% sát thương ngoài.",
        ),
        "scarab_greatsword": (
            "Twin-Scarab Greatsword forged from both Era Boss Scarabs: 20 Attack Damage, 1.6 Speed, +0.5 Reach, 4,200 Durability. Strikes simultaneously ignite enemies and inflict Frost Slowness II.",
            "Đại Kiếm Bọ Hung Song Sinh chế từ 2 Bọ hung Boss thời đại: 20 Sát thương, tốc độ 1,6, +0,5 tầm đánh, 4.200 độ bền. Đòn chém vừa Thiêu đốt vừa Đóng băng (Làm chậm II) mục tiêu.",
            ["tyrant_scarab", "mammoth_scarab", "minecraft:netherite_ingot", "minecraft:gold_block", "minecraft:blue_ice", "minecraft:obsidian", "minecraft:blaze_rod"],
            "scarab_greatsword", "Crafting Table (3×3)", "Bàn chế tạo (3×3)",
        ),
        "abyssal_echo_greatsword": (
            "Strongest blade in DinoWorld: 32 Attack Damage, 1.6 Speed, +1.0 Reach, 6,500 Durability! Right-click (4 s cooldown) launches a piercing 14-block Sonic Slash (22 sonic DMG) that counts as a weak-point strike against Sculk Sovereign's exposed Echo Core.",
            "Vũ khí mạnh nhất DinoWorld: 32 Sát thương, tốc độ 1,6, +1,0 tầm đánh, 6.500 độ bền! Chuột phải (hồi 4 giây) phóng Sóng Xung Âm xuyên thấu 14 block (22 DMG) tính luôn là đòn trúng Điểm yếu khi Boss đang mở Lõi.",
            ["abyssal_boss_scale*4", "scarab_greatsword", "minecraft:echo_shard*3", "minecraft:bone_block"],
            "abyssal_echo_greatsword", "Crafting Table (3×3)", "Bàn chế tạo (3×3)",
        ),
        "dinosaur_bone_spear": (
            "Melee spear: 8 attack damage (4 hearts), 1.1 attack speed, +0.5 block entity reach in the main hand. No sweep attack. Durability 384; repair with a Bone Block. Enchantable. A stronger but slower alternative to the bone sword.",
            "Giáo cận chiến: 8 sát thương (4 tim), tốc độ đánh 1,1, tăng 0,5 block tầm đánh khi cầm tay chính. Không đánh quét. Độ bền 384; sửa bằng Khối xương, có thể phù phép. Đánh mạnh nhưng chậm hơn kiếm xương.",
            ["minecraft:bone_block", "mesozoic_fossil", "minecraft:stick*2", "minecraft:copper_ingot", "minecraft:leather*2"],
            "dinosaur_bone_spear", "Crafting Table (3×3)", "Bàn chế tạo (3×3)",
        ),
        "dinosaur_bone_sword": (
            "Bone sword: 6 attack damage (3 hearts), 1.6 attack speed, standard reach and sword sweep attack. Durability 384; repair with a Bone Block. Enchantable. Faster sustained attacks than the spear.",
            "Kiếm xương: 6 sát thương (3 tim), tốc độ đánh 1,6, tầm đánh tiêu chuẩn và có đòn quét. Độ bền 384; sửa bằng Khối xương, có thể phù phép. Đánh liên tục nhanh hơn giáo.",
            ["mesozoic_fossil", "minecraft:copper_ingot*2", "minecraft:bone_block", "minecraft:leather*2", "minecraft:stick"],
            "dinosaur_bone_sword", "Crafting Table (3×3)", "Bàn chế tạo (3×3)",
        ),
        "fossil_pickaxe": (
            "Reinforced diamond-and-brass geological pickaxe engineered for mining Mesozoic & Ice Age fossil ores with a bonus fossil/amber/DNA drop chance.",
            "Cuốc địa chất mũi kim cương viền đồng chuyên khai thác quặng hóa thạch Kỷ Khủng Long & Kỷ Băng Hà với tỷ lệ rơi thêm hóa thạch/DNA.",
            ["minecraft:diamond*2", "mesozoic_fossil", "minecraft:stick*2", "minecraft:copper_ingot*2"],
            "fossil_pickaxe",
            "Crafting Table (3×3)",
            "Bàn chế tạo (3×3)",
        ),
    }
    out = []
    for gid, (en_b, vi_b, *fargs) in specs.items():
        r = items[gid]
        fi, fo, fle, flv = (fargs if len(fargs) == 4 else ([], "", "", ""))
        out.append(entry(f"gear_{gid}", "gear", r["en"], r["vi"], [gid], en_b, vi_b, fi, fo, fle, flv))
    out.append(entry(
        "gear_dino_hide_armor",
        "gear",
        "Dino-Hide Expedition Armor",
        "Bộ giáp da khủng long",
        ["dino_hide_helmet", "dino_hide_chestplate", "dino_hide_leggings", "dino_hide_boots"],
        "Rugged emerald scaly expedition armor crafted from Leather, Copper & Mesozoic Relics.\nWearing 2+ pieces cushions fall damage by 50%, adds knockback resistance, and grants a swiftness pulse in prehistoric terrain!",
        "Bộ giáp thám hiểm vảy da khủng long chế từ Da, Đồng và Di vật hổ phách.\nMặc từ 2 món trở lên giúp giảm 50% sát thương rơi, kháng đẩy lùi và tăng tốc độ di chuyển!",
        ["minecraft:leather*6", "mesozoic_relic", "minecraft:copper_ingot*2"],
        "dino_hide_chestplate",
        "Crafting Table (3×3)",
        "Bàn chế tạo (3×3)",
    ))
    out.append(entry(
        "gear_mammoth_fur_armor",
        "gear",
        "Mammoth Fur Winter Armor",
        "Bộ giáp lông Ma Mút",
        ["mammoth_fur_helmet", "mammoth_fur_chestplate", "mammoth_fur_leggings", "mammoth_fur_boots"],
        "Heavy insulated woolly mammoth fur expedition armor crafted from Brown Wool & Glacial Relics.\nWearing 2+ pieces grants full immunity to Ice Age Era extreme blizzards and powder snow freezing!",
        "Bộ giáp lông Ma Mút giữ ấm cực tốt chế từ Len nâu và Di vật băng cổ.\nMặc từ 2 món trở lên giúp miễn nhiễm hoàn toàn bão tuyết cực hạn ở Kỷ Băng Hà và đóng băng tuyết bột!",
        ["minecraft:brown_wool*6", "glacial_relic", "minecraft:iron_ingot*2"],
        "mammoth_fur_chestplate",
        "Crafting Table (3×3)",
        "Bàn chế tạo (3×3)",
    ))
    out.append(entry(
        "gear_scarab_armor",
        "gear",
        "Primordial Scarab Armor Set",
        "Bộ Giáp Bọ Hung Nguyên Thủy",
        ["scarab_helmet", "scarab_chestplate", "scarab_leggings", "scarab_boots"],
        "Endgame 3D sculpted armor forged from Boss Tyrant & Mammoth Scarabs + Netherite: 44 Total Armor (Chestplate 15 Armor), Toughness 6, Knockback Res 80%, >3× Netherite Durability (1,920 chestplate).\nGrants +5% flat damage reduction per piece (20% full set), plus full Fire & Blizzard/Freeze immunity at 4 pieces!",
        "Giáp 3D tối tân ghép từ 2 Bọ hung Boss & Netherite: Tổng 44 Giáp (Áo 15 Giáp), Độ cứng 6, Kháng đẩy lùi 80%, Độ bền >3× Netherite (Áo 1.920).\nGiảm thẳng +5% sát thương/món (20% đủ 4 món), miễn nhiễm hoàn toàn Lửa & Bão tuyết/Đóng băng!",
        ["tyrant_scarab*2", "mammoth_scarab*2", "minecraft:gold_block*2", "minecraft:netherite_ingot", "minecraft:obsidian*2"],
        "scarab_chestplate",
        "Crafting Table (3×3)",
        "Bàn chế tạo (3×3)",
    ))
    out.append(entry(
        "gear_abyssal_scale_armor",
        "gear",
        "Abyssal Scale Armor Set (Ultimate)",
        "Bộ Giáp Vảy Vực Sâu (Mạnh Nhất Game)",
        ["abyssal_scale_helmet", "abyssal_scale_chestplate", "abyssal_scale_leggings", "abyssal_scale_boots"],
        "Strongest armor set in DinoWorld, crafted by infusing Primordial Scarab Armor with Sculk Sovereign's Abyssal Boss Scales: 58 Total Armor (Chestplate 20 Armor), Toughness 10, 100% Knockback Res, 4,480 Chestplate Durability.\nGrants +8.75% flat damage reduction per piece (35% full set), immunity to Darkness, Wither, Fire & Freeze, and triggers an automatic Echo Repulse shockwave when hit below 30% HP!",
        "Bộ giáp mạnh nhất DinoWorld, tôi luyện từ Giáp Bọ Hung và Vảy Chúa Tể Vực Sâu Sculk: Tổng 58 Giáp (Áo 20 Giáp), Độ cứng 10, Kháng đẩy lùi 100%, Bền áo 4.480.\nGiảm thẳng +8.75% sát thương/món (35% đủ bộ), miễn Darkness/Wither/Lửa/Băng và tự phát Sóng đẩy lùi khi máu dưới 30%!",
        ["abyssal_boss_scale*4", "scarab_chestplate", "minecraft:echo_shard*3", "minecraft:bone_block"],
        "abyssal_scale_chestplate",
        "Crafting Table (3×3)",
        "Bàn chế tạo (3×3)",
    ))
    return out


def build_flora(gp):
    blocks = gp["blocks"]
    flora = gp["flora"]
    out = []

    for tree in flora["trees"]:
        log = f"{tree}_log"
        planks = f"{tree}_planks"
        leaves = f"{tree}_leaves"
        sapling = f"{tree}_sapling"
        tname = tree.replace("_", " ").title()
        out.append(entry(
            f"flora_tree_{tree}",
            "flora",
            f"{tname} Tree Family",
            f"Hệ cây gỗ {tname}",
            [log, planks, leaves, sapling],
            f"Ancient prehistoric timber family:\n"
            f"- {blocks[sapling]['en']}: Restored via Archaeology Analyzer from Prehistoric Plant Fossils (or drops from {tname} leaves); plant on dirt/grass + Bonemeal to grow a full {tname} tree.\n"
            f"- {blocks[log]['en']}: Rotatable trunk block; craft 1 Log -> 4 Planks.\n"
            f"- {blocks[planks]['en']} & {blocks[leaves]['en']}: Decorative building wood & foliage.",
            f"Nhóm cây gỗ cổ đại {tname} gồm đủ 4 dạng khối:\n"
            f"- {blocks[sapling]['vi']}: Khôi phục từ Hóa thạch thực vật ở Máy giải mã khảo cổ (hoặc rơi khi phá tán lá); trồng trên đất để mọc thành cây cổ thụ.\n"
            f"- {blocks[log]['vi']}: Thân gỗ xoay chiều; 1 Khúc gỗ ghép ra 4 Ván gỗ.\n"
            f"- {blocks[planks]['vi']} & {blocks[leaves]['vi']}: Vật liệu xây dựng và tán lá trang trí.",
            [log],
            f"{planks}*4",
            "Crafting Table (1 Log -> 4 Planks)",
            "Bàn chế tạo (1 Thân gỗ -> 4 Ván)",
        ))

    for plant in flora["land"]:
        r = blocks[plant]
        out.append(entry(
            f"flora_land_{plant}",
            "flora",
            r["en"],
            r["vi"],
            [plant],
            "Prehistoric terrestrial fern/flora restored from Prehistoric Plant Fossils in the Archaeology Analyzer and naturally decorating prehistoric era biomes.",
            "Thực vật cổ đại trên cạn, khôi phục từ Hóa thạch thực vật qua Máy giải mã khảo cổ và mọc tự nhiên trong các quần xã thời tiền sử.",
            ["prehistoric_plant_fossil"],
            plant,
            "Archaeology Analyzer -> Plant Restore",
            "Máy giải mã khảo cổ -> Khôi phục cây",
        ))

    for aq in flora["water"]:
        r = blocks[aq]
        out.append(entry(
            f"flora_water_{aq}",
            "flora",
            r["en"],
            r["vi"],
            [aq],
            "Prehistoric submerged aquatic plant (place underwater). Restored from Prehistoric Plant Fossils in the Archaeology Analyzer.",
            "Thực vật thủy sinh cổ đại (đặt dưới nước), được khôi phục từ Hóa thạch thực vật trong Máy giải mã khảo cổ.",
            ["prehistoric_plant_fossil"],
            aq,
            "Archaeology Analyzer -> Aquatic Plant",
            "Máy giải mã khảo cổ -> Cây thủy sinh",
        ))

    rock_notes = {
        "volcanic_basalt": ("Mesozoic volcanic highlands & Prehistoric Volcano structure floor.", "Cấu tạo nên cao nguyên núi lửa & công trình Núi lửa tiền sử."),
        "volcanic_ash": ("Volcanic ash gravel found atop volcanic slopes and craters.", "Lớp tro núi lửa phủ bề mặt các ngọn núi lửa cổ."),
        "meteorite_rock": ("Dense cosmic stone at the heart of Meteor Impact Craters (paired with Ancient Debris!).", "Đá thiên thạch đặc trưng ở tâm Hố thiên thạch (đi cùng Mảnh vỡ cổ đại); dùng chế tạo Lõi cổng Kỷ Khủng Long."),
        "prehistoric_mud": ("Boggy mud terrain native to Prehistoric Marsh biomes.", "Đất bùn đầm lầy sinh cảnh Prehistoric Marsh."),
        "permafrost_dirt": ("Deeply frozen soil native to Ice Age steppes & glacial valleys.", "Đất đóng băng vĩnh cửu ở thảo nguyên ma mút & thung lũng băng."),
        "ancient_glacier_ice": ("Dense glacial ice native to Ice Valley & Alpha Mammoth arena; craftable from Blue Ice + Glacial Relic and used to craft the Ice Age Portal Core.", "Băng cổ đại siêu bền ở thung lũng băng & đấu trường Ma Mút; ghép được từ Băng xanh + Di vật băng cổ, dùng chế tạo Lõi cổng Kỷ Băng Hà."),
    }
    for rk, (en_b, vi_b) in rock_notes.items():
        r = blocks[rk]
        out.append(entry(f"flora_rock_{rk}", "flora", r["en"], r["vi"], [rk], en_b, vi_b))
    return out


def build_species(species_list, era_spawns):
    by_id = {s["id"]: s for s in species_list}
    out = []
    for sp in species_list:
        sid = sp["id"]
        en_name = sp["english_name"]
        vi_name = sp["vietnamese_name"]
        hp = int(sp["maxHealth"])
        is_ice = sp["group"] in ("CenozoicMammalAI", "FlightlessBirdAI") or sid in ICE_IDS
        diet_map = {"carnivore": ("Carnivore (Meat / Carnivore Ration)", "Ăn thịt (Thịt / Khẩu phần thịt)"), "piscivore": ("Piscivore (Fish / Fish Ration)", "Ăn cá (Cá / Khẩu phần cá)"), "herbivore": ("Herbivore (Plants / Herbivore Ration)", "Ăn cỏ (Thực vật / Khẩu phần thực vật)")}
        en_diet, vi_diet = diet_map[sp["diet"]]
        if sp["group"] == "ArthropodLandAI" or sid == "meganeura":
            en_diet += " + Insects"
            vi_diet += " + Côn trùng"

        hab_map = {"land": ("Terrestrial", "Trên cạn"), "aquatic": ("Aquatic", "Dưới nước"), "semi_aquatic": ("Semi-Aquatic", "Bán thủy sinh"), "flying": ("Aerial / Flying", "Trên không")}
        en_hab, vi_hab = hab_map.get(sp["habitat"], ("Prehistoric", "Tiền sử"))
        items = [f"{sid}_spawn_egg", f"{sid}_dna", f"{sid}_embryo", f"{sid}_egg"]

        hyb = sp.get("hybrid")
        if hyb:
            pa, pb = by_id[hyb["parents"][0]], by_id[hyb["parents"][1]]
            en_body = (
                f"TIER 3 HYBRID ({hyb['tier'].title()}) · Max HP: {hp} · Habitat: {en_hab}\n"
                f"Diet: {en_diet}\n\n"
                f"HOW TO OBTAIN: Cannot spawn naturally! Splice {pa['english_name']} DNA + {pb['english_name']} DNA + 30–100 Purple Mutagen DNA inside the 2-block Hybrid Splicing Chamber (20% failure risk), then hatch the Embryo in an Egg Incubator.\n\n"
                f"TAMING: Immune to Basic Tranq Rifle! Sedate using Apex Tranq Rifle + Apex Darts (4 shots), feed Apex Taming Treat, and keep Hunger >= 60 & Thirst >= 60 for 10 s within 12 blocks."
            )
            vi_body = (
                f"SINH VẬT LAI CẤP 3 ({hyb['tier'].upper()}) · Máu tối đa: {hp} HP · Môi trường: {vi_hab}\n"
                f"Chế độ ăn: {vi_diet}\n\n"
                f"CÁCH TẠO: Không sinh tự nhiên! Ghép DNA {pa['vietnamese_name']} + DNA {pb['vietnamese_name']} cùng 30–100 DNA Đột Biến Tím trong Buồng ghép phôi lai (tỷ lệ thất bại 20%) rồi ấp trong Máy ấp trứng.\n\n"
                f"THUẦN HÓA: Kháng đạn thường! Gây mê bằng Súng gây mê tối thượng (4 phát), cho ăn Mồi ổn định sinh vật lai và giữ Đói >= 60, Khát >= 60 suốt 10 giây trong vòng 12 block."
            )
            fi = [f"{pa['id']}_dna", f"{pb['id']}_dna", "mutagen_dna"]
            fo = f"{sid}_embryo"
            fle = f"Hybrid Chamber ({pa['english_name']} + {pb['english_name']})"
            flv = f"Buồng lai ({pa['vietnamese_name']} × {pb['vietnamese_name']})"
        else:
            is_pred = sp["diet"] != "herbivore"
            tier = 2 if (is_pred and sp["maxHealth"] >= 60) else 1
            era_en, era_vi = ("Ice Age (Cold Fossils/Frozen Meat)", "Kỷ Băng Hà (Hóa thạch/Thịt đông lạnh)") if is_ice else ("Dinosaur Era (Mesozoic Fossils)", "Kỷ Khủng Long (Hóa thạch Khủng Long)")
            dim_en, dim_vi = ("Ice Age Era", "Kỷ Băng Hà") if is_ice else ("Dinosaur Era", "Kỷ Khủng Long")
            era_biomes = era_spawns.get(sid, [])
            b_en = ", ".join(BIOMES.get(b, (b, b))[0] for b in era_biomes) or "Prehistoric Biomes"
            b_vi = ", ".join(BIOMES.get(b, (b, b))[1] for b in era_biomes) or "Quần xã tiền sử"
            if tier == 2:
                treat_en = "Glacial Taming Treat" if is_ice else "Amber Taming Treat"
                treat_vi = "Mồi thuần hóa băng hà" if is_ice else "Mồi thuần hóa hổ phách"
                tame_en = f"TIER 2 (Large Predator): Sedate with Basic Tranq Rifle (4 darts -> sleep), then feed {treat_en}."
                tame_vi = f"CẤP 2 (Ăn thịt lớn): Bắn ngủ bằng Súng gây mê cơ bản (4 phát), sau đó cho ăn {treat_vi}."
            else:
                tame_en = "TIER 1 (Friendly/Small): Feed Basic Taming Treat directly — no sedation needed."
                tame_vi = "CẤP 1 (Hiền lành/Nhỏ): Cho ăn trực tiếp Thức ăn kết bạn, không cần gây mê."

            en_body = (
                f"NATURAL SPECIES · Origin: {era_en}\n"
                f"Max HP: {hp} · Habitat: {en_hab} · Group: {sp['groupMin']}-{sp['groupMax']}\n"
                f"Diet: {en_diet}\n"
                f"Dimension Biomes ({dim_en}): {b_en}\n\n"
                f"REVIVAL: Extract {en_name} DNA from {era_en.split('(')[0].strip()} fossils -> combine with Chicken Egg in DNA Analyzer -> hatch Embryo in Egg Incubator.\n\n"
                f"TAMING: {tame_en}"
            )
            vi_body = (
                f"LOÀI TỰ NHIÊN · Nguồn gốc: {era_vi}\n"
                f"Máu tối đa: {hp} HP · Môi trường: {vi_hab} · Đàn: {sp['groupMin']}–{sp['groupMax']} cá thể\n"
                f"Chế độ ăn: {vi_diet}\n"
                f"Nơi sinh ({dim_vi}): {b_vi}\n\n"
                f"HỒI SINH: Tách DNA {vi_name} từ {era_vi.split('(')[0].strip()} -> cầm DNA + Trứng gà dùng Máy phân tích DNA tạo Phôi -> ấp trong Máy ấp trứng.\n\n"
                f"THUẦN HÓA: {tame_vi}"
            )
            fi = [f"{sid}_dna", "minecraft:egg"]
            fo = f"{sid}_embryo"
            fle = "DNA Analyzer (DNA + Chicken Egg)"
            flv = "Máy DNA (DNA + Trứng gà -> Phôi)"

        hb = sp.get("hitbox", {})
        rideable = bool(sp.get("rideable", False) or (hb.get("width", 0) >= 1.6 and hb.get("height", 0) >= 1.45) or sid == "indoraptor")
        en_ride = "Mountable: Yes (85 Large Species — Owner + Saddle, >=80% Growth, >=25 Friendliness)" if rideable else "Mountable: No (Companion too small to saddle)"
        vi_ride = "Cưỡi: Có (Nhóm 85 loài lớn — Chủ nhân + Yên cưỡi, >=80% Lớn, >=25 Thân thiện)" if rideable else "Cưỡi: Không (Kích thước nhỏ, chỉ làm thú cưng)"
        extant = bool(sp.get("spawnBiomes"))
        en_ow = "Overworld Wild Spawn: Living Species (Spawns naturally in Overworld & Prehistoric Era)" if extant else ("Overworld Wild Spawn: Hybrid (Craft DNA in Hybrid Chamber)" if hyb else "Overworld Wild Spawn: Extinct in Overworld (Revive from fossils or encounter wild in Prehistoric Dimensions)")
        vi_ow = "Sinh sản tự nhiên Overworld: Loài còn tồn tại ngày nay (Có ở cả Overworld & Chiều tiền sử)" if extant else ("Sinh sản tự nhiên Overworld: Loài Lai (Ghép phôi tại Buồng lai)" if hyb else "Sinh sản tự nhiên Overworld: Đã tuyệt chủng (Hồi sinh từ hóa thạch hoặc gặp hoang dã ở Kỷ Khủng Long / Băng Hà)")
        en_body += f"\n\n{en_ow}\n{en_ride}"
        vi_body += f"\n\n{vi_ow}\n{vi_ride}"
        out.append(entry(f"species_{sid}", "species", en_name, vi_name, items, en_body, vi_body, fi, fo, fle, flv))
    return out


def build_building(gp):
    blocks = gp["blocks"]
    specs = [
        ("electric_fence_post", "Armored steel containment pylon (#minecraft:walls) with glowing red/amber warning beacon. Electric Fence spans snap directly onto it.", "Cột thép bọc giáp có đèn cảnh báo đỏ/cam và gắn chuẩn khối tường (#minecraft:walls) để kéo Hàng rào điện cao thế nối tiếp nhau.", ["minecraft:iron_ingot*4", "minecraft:redstone*3", "minecraft:copper_ingot"], "electric_fence_post*4", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("electric_fence", "High-voltage enclosure barrier! Automatically connects to Electric Fence Posts & adjacent blocks, shocks and pushes away wild dinosaurs or players (sneak to bypass; deals 0 damage to tamed pets).", "Hàng rào điện cao thế tự nối vào Cột hàng rào điện & tường. Tự giật đẩy lùi khủng long hoang và người chơi (giữ Shift để tránh bị giật; không gây sát thương cho thú đã thuần).", ["minecraft:iron_bars*4", "minecraft:copper_ingot", "minecraft:redstone*4"], "electric_fence*8", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("reinforced_observation_glass", "Explosion-resistant laminated steel-riveted observation block (resistance 60.0) for building panoramic dinosaur viewing galleries.", "Kính quan sát cường lực khung thép tán đinh, kháng nổ cao (60.0) dùng xây hành lang ngắm khủng long cỡ lớn.", ["minecraft:iron_ingot*4", "minecraft:glass*4", "minecraft:quartz"], "reinforced_observation_glass*8", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("reinforced_glass_pane", "Slim framed reinforced glass partition connecting seamlessly between pillars and concrete paddock walls.", "Tấm kính cường lực dạng mỏng gắn viền thép tối, tự ghép liền mạch giữa các cột chuồng và tường bê tông.", ["reinforced_observation_glass*4", "minecraft:iron_ingot*2"], "reinforced_glass_pane*16", "Crafting Table (2×3)", "Bàn chế tạo (2×3)"),
        ("containment_concrete", "Heavy brutalist poured concrete cladding with form-tie bolts (resistance 48.0) for paddock walls and bunker foundations.", "Bê tông gia cố chịu lực (kháng nổ 48.0) xây tường chuồng khủng long và móng hầm nghiên cứu.", ["minecraft:stone*4", "minecraft:smooth_stone*4", "minecraft:iron_ingot"], "containment_concrete*8", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("hazard_warning_block", "Seamless 45-degree yellow-and-black industrial safety stripe block for airlocks, containment borders, and paddock thresholds.", "Khối sọc cảnh báo vàng-đen chéo 45° liền mạch dùng viền cửa cách ly, khu vực nguy hiểm và bệ hàng rào.", ["minecraft:yellow_dye*4", "minecraft:black_dye*4", "containment_concrete"], "hazard_warning_block*8", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("lab_wall_panel", "Cleanroom white composite laboratory wall panel with brushed teal stripe trim and recessed corner bolts.", "Tấm tường phòng lab hiện đại màu trắng sáng kèm đường viền xanh ngọc sạch sẽ cho phòng thí nghiệm.", ["minecraft:quartz_block*4", "minecraft:white_concrete*4", "minecraft:iron_ingot"], "lab_wall_panel*8", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("lab_floor_tile", "2x2 sterile ceramic laboratory floor tiles with soft cyan center markers and crisp grout lines.", "Gạch sàn phòng lab dạng 2×2 sạch sẽ chống trơn, phù hợp lát hành lang phòng nghiên cứu.", ["minecraft:light_gray_concrete*4", "minecraft:white_concrete*2", "minecraft:quartz*2", "minecraft:iron_ingot"], "lab_floor_tile*8", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("lab_light_panel", "Full-brightness (Light 15) recessed twin-bar LED lab luminaire inside a titanium bezel for ceilings and walls.", "Đèn LED phòng lab (độ sáng 15) khung titan với hai thanh LED trắng-cyan lắp trần hoặc tường.", ["minecraft:iron_ingot*4", "minecraft:glass*3", "minecraft:glowstone", "minecraft:redstone"], "lab_light_panel*4", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("steel_catwalk_grate", "Waterloggable perforated industrial steel deck grate (cutout transparency) for raised walkways above enclosures and labs.", "Sàn lưới thép công nghiệp xuyên thấu (hỗ trợ ngập nước) dùng làm cầu đi bộ trên cao trong khu nghiên cứu.", ["minecraft:iron_ingot*4", "minecraft:iron_bars*4"], "steel_catwalk_grate*8", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("auto_sliding_door", "Proximity-sensor Automatic Sliding Lab Door! Automatically slides open cleanly into its side pocket when any player approaches within 3.4 blocks or when Redstone-powered, and closes after 0.6s.", "Cửa trượt tự động tích hợp cảm biến tiệm cận! Tự trượt mở khi có người chơi tới gần (3.4 block) hoặc có tín hiệu Redstone, và tự đóng êm sau khi đi qua.", ["minecraft:iron_ingot*4", "reinforced_observation_glass*2", "minecraft:redstone", "minecraft:copper_ingot", "lab_light_panel"], "auto_sliding_door*2", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("modern_glass_door", "Sleek minimal dark-aluminum swinging Modern Glass Door with crystal-clear glazing and vertical stainless pull bar.", "Cửa kính hiện đại viền nhôm đen siêu mảnh, kính trong suốt kèm tay nắm ống thép dọc sang trọng.", ["minecraft:iron_ingot*3", "minecraft:glass_pane*3", "minecraft:quartz"], "modern_glass_door*2", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("containment_blast_door", "Armored heavy sliding Containment Blast Door (resistance 120.0) with hydraulic ribs, caution kickplate, and red/cyan lock LED.", "Cửa hầm chống nổ siêu bền (kháng nổ 120.0) trượt nặng có sọc cảnh báo & đèn LED trạng thái khóa.", ["minecraft:iron_block*2", "minecraft:iron_ingot*3", "containment_concrete", "hazard_warning_block*2", "minecraft:redstone_block"], "containment_blast_door", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("quarantine_lab_door", "Biohazard quarantine cleanroom swinging steel door featuring a dark-gasketed cyan viewport and horizontal crash bar.", "Cửa phòng cách ly thép trắng sinh học có ô kính quan sát viền cao su và thanh đẩy ngang hiện đại.", ["lab_wall_panel*6", "reinforced_observation_glass", "minecraft:iron_ingot", "minecraft:copper_ingot"], "quarantine_lab_door*2", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("brood_nest", "Place a nest within 8 blocks of a healthy adult pair of the same species you own. Sneak and feed each a matching ration within two minutes. Use a submerged nest for aquatic animals. Collect the egg or embryo and incubate it. Hybrids are sterile.", "Đặt tổ cách cặp đực cái trưởng thành cùng loài của bạn tối đa 8 khối. Cúi người và cho từng con khỏe mạnh ăn khẩu phần phù hợp trong hai phút. Loài thủy sinh cần tổ ngập nước. Thu trứng hoặc phôi rồi đưa vào máy ấp. Loài lai không sinh sản.", ["minecraft:stick*5","minecraft:wheat*2","minecraft:hay_block"], "brood_nest", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("wild_dino_nest", "Natural woven stick-and-leaf dinosaur nest found in Prehistoric Refuges, Era biomes, and sanctuary islands. Right-click to harvest a matching era natural egg — beware of nearby wild adult dinosaurs!", "Ổ trứng khủng long tự nhiên mọc tại vùng Bảo tồn, hai chiều Kỷ nguyên và đảo bảo tồn. Chuột phải để thu hoạch trứng tự nhiên — coi chừng khủng long trưởng thành nổi giận!", [], "", "", ""),
        ("ancient_trap_plate", "Recessed ancient rune pressure plate hidden in temple crypts & DNA vaults. Stepping on it triggers a dart burst (damage + Slowness II + Poison I).", "Phiến đá bẫy khắc cổ ngữ ẩn trong hầm đền & kho DNA. Giẫm lên sẽ kích hoạt bẫy phi tiêu (gây sát thương + Chậm II + Độc I).", [], "", "", ""),
        ("tyrant_skull_trophy", "Sculpted T. rex skull trophy dropped by the Tyrant T. rex Boss! Emits a 16-block aura that heals & calms tamed pets while granting nearby Egg Incubators +6°C warmth, +25% speed, and 50% reduced fail risk.", "Chiến tích sọ T. rex Bạo Chúa rơi khi hạ Boss! Tỏa hào quang bán kính 16 block giúp hồi máu thú thuần và tăng +6°C, +25% tốc độ, giảm 50% tỷ lệ hỏng cho Máy ấp trứng.", [], "", "", ""),
        ("mammoth_tusk_trophy", "Twin ivory tusk trophy dropped by the Alpha Mammoth Boss! Emits a 16-block aura that heals & calms tamed pets while boosting nearby Egg Incubators.", "Chiến tích cặp ngà Ma Mút rơi khi hạ Boss! Tỏa hào quang bán kính 16 block giúp hồi máu thú thuần và tăng hiệu suất Máy ấp trứng lân cận.", [], "", "", ""),
        ("fossil_display_pedestal", "Ornate museum showcase pedestal! Right-click while holding any fossil, DNA sample, relic, or boss trophy to mount and display it on the velvet cushion.", "Bệ trưng bày bảo tàng! Chuột phải khi cầm hóa thạch, DNA, di vật hoặc chiến tích Boss để trưng bày lên mặt nhung.", ["minecraft:glass*3", "minecraft:red_wool", "minecraft:polished_andesite*5"], "fossil_display_pedestal", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
        ("paleontologist_desk", "Field research barter workstation found in Abandoned Research Stations & Excavation Ruins (or crafted). Right-click holding 4/6/8 fossils or inscribed stones to trade for Boss Locator Maps, Apex Darts, Mutagen DNA, or Cryo-Pods!", "Bàn nghiên cứu trao đổi thực địa tìm thấy tại Trạm nghiên cứu & Khu khai quật (hoặc tự chế). Cầm 4/6/8 hóa thạch hoặc đá khắc cổ chuột phải để đổi Bản đồ Boss, Phi tiêu tối thượng, DNA Tím hoặc Hộp đông lạnh!", ["minecraft:map", "minecraft:brush*2", "minecraft:oak_planks*5"], "paleontologist_desk", "Crafting Table (3×3)", "Bàn chế tạo (3×3)"),
    ]
    out = []
    for bid, en_b, vi_b, fi, fo, fle, flv in specs:
        r = blocks[bid]
        out.append(entry(f"build_{bid}", "building", r["en"], r["vi"], [bid], en_b, vi_b, fi, fo, fle, flv))
    return out


def update_langs():
    keys_en = {
        "item.dinoworld.guidebook": "DinoWorld Guidebook",
        "tooltip.dinoworld.guidebook": "Right-click to open the interactive encyclopedia of all DinoWorld items & creatures.",
        "guide.dinoworld.lang": "en",
        "guide.dinoworld.title": "DinoWorld Guidebook",
        "guide.dinoworld.search": "Search item, species...",
        "guide.dinoworld.recipe": "Crafting / Formula",
        "guide.dinoworld.no_results": "No matching items or species found.",
        "guide.dinoworld.cat.overview": "Overview",
        "guide.dinoworld.cat.machines": "Machines",
        "guide.dinoworld.cat.building": "Building",
        "guide.dinoworld.cat.fossils": "Fossils",
        "guide.dinoworld.cat.gear": "Gear",
        "guide.dinoworld.cat.flora": "Flora & Rock",
        "guide.dinoworld.cat.species": "127 Species",
        "gui.dinoworld.ignite": "Ignite Portal",
        "gui.dinoworld.slot.sample": "Sample",
        "gui.dinoworld.slot.egg": "Egg",
        "gui.dinoworld.slot.output": "Output",
        "gui.dinoworld.slot.fossil": "Relic/Fossil",
        "gui.dinoworld.slot.find": "Find",
        "gui.dinoworld.slot.byprod": "Byprod",
        "gui.dinoworld.slot.heater": "Heat +6°C",
        "gui.dinoworld.slot.catalyst": "Mutagen",
        "gui.dinoworld.slot.embryo": "Embryo",
        "gui.dinoworld.slot.food_in": "Raw Food",
        "gui.dinoworld.slot.ration": "Ration",
        "gui.dinoworld.slot.core": "Portal Core",
        "gui.dinoworld.status.output_full": "Output slot full!",
        "gui.dinoworld.status.extracting": "Extracting %s%%",
        "gui.dinoworld.status.ready_dna": "Sample or DNA+Egg",
        "gui.dinoworld.status.decoding": "Decoding %s%%",
        "gui.dinoworld.status.ready_arch": "Stone or Plant Fossil",
        "gui.dinoworld.status.clear_above": "Need space above!",
        "gui.dinoworld.status.cold_slow": "Cold (<30°C · 0.5×)",
        "gui.dinoworld.status.incubating": "Incubating >=30°C",
        "gui.dinoworld.status.idle_incubator": "Insert Egg/Embryo",
        "gui.dinoworld.status.splicing": "Splicing %s%%",
        "gui.dinoworld.status.bad_pair": "Incompatible DNA",
        "gui.dinoworld.status.need_amethyst": "Need %s Mutagen DNA",
        "gui.dinoworld.status.failed": "Failed! Sample lost",
        "gui.dinoworld.status.ready_hybrid": "Insert 2 DNAs",
        "gui.dinoworld.status.compressing": "Mixing %s%%",
        "gui.dinoworld.status.ready_food": "2× Matching Food",
        "gui.dinoworld.feeder_radius": "Auto-feed radius: 12 blocks",
        "gui.dinoworld.diet.carnivore": "Meat",
        "gui.dinoworld.diet.herbivore": "Plants",
        "gui.dinoworld.diet.fish": "Fish",
        "gui.dinoworld.diet.insect": "Insect",
        "gui.dinoworld.era.mesozoic": "Target: Dinosaur Era",
        "gui.dinoworld.era.ice_age": "Target: Ice Age Era",
        "gui.dinoworld.era.blocked": "Need 2 empty blocks above",
        "gui.dinoworld.era.active": "Era Gate active above",
        "gui.dinoworld.era.none": "Insert Portal Core",
        "tooltip.dinoworld.scanner_1": "Right-click air: 48m Bio-Radar | Shift+Air: Expedition Log",
        "tooltip.dinoworld.scanner_2": "Right-click creature/boss: Scan Dossier | Shift+Pet: Cycle Order",
        "scan.dinoworld.radar_empty": "Bio-Radar: No prehistoric creatures within 48 blocks.",
        "scan.dinoworld.radar_found": "Bio-Radar (%s nearby): %s — %sm %s",
        "scan.dinoworld.radar_boss": "BOSS ALERT (%s nearby): %s — %sm %s!",
        "scan.dinoworld.dir.n": "N",
        "scan.dinoworld.dir.ne": "NE",
        "scan.dinoworld.dir.e": "E",
        "scan.dinoworld.dir.se": "SE",
        "scan.dinoworld.dir.s": "S",
        "scan.dinoworld.dir.sw": "SW",
        "scan.dinoworld.dir.w": "W",
        "scan.dinoworld.dir.nw": "NW",
        "scan.dinoworld.log_no_pets": "No tamed pets within 64 blocks.",
        "scan.dinoworld.log_pet_alert": "LOW NEEDS! %s @ (%s, %s, %s) · H:%s T:%s",
        "scan.dinoworld.log_pet_ok": "Nearest Pet: %s @ (%s, %s, %s) · H:%s T:%s",
        "scan.dinoworld.log_summary": "EXPEDITION LOG\nDecoded Lore: %s/%s\nSpecies Tamed: %s\nNearby Pets (64m): %s\n\n%s",
        "scan.dinoworld.log_contacts": "RADAR CONTACTS (%s)\n%s",
        "scan.dinoworld.log_none_near": "No creatures in 48m radius.",
        "scan.dinoworld.log_region": "REGION TELEMETRY\nDimension: %s\nBiome: %s\n\nTip: Right-click air to glow-mark up to 8 creatures; Shift+click a tamed pet to cycle commands.",
        "scan.dinoworld.era_overworld": "Overworld",
        "scan.dinoworld.era_dino": "Dinosaur Era",
        "scan.dinoworld.era_ice": "Ice Age Era",
        "scan.dinoworld.boss_enraged": "Phase 2 - Enraged",
        "scan.dinoworld.boss_normal": "Standard",
        "scan.dinoworld.boss_dossier": "ERA GUARDIAN DOSSIER\n%s\nHP: %s/%s\nPhase: %s\nEra: %s",
        "scan.dinoworld.boss_tips_tyrant": "Tyrant T. rex\nRoar slows you. Stomp knocks you back.\n\nAt 200 HP\n27 attack, 8 armor, +15% speed.\n\nMagma Rupture\nDodge the three flame trails within 1.2s or take 16 damage and burn for 3s.",
        "scan.dinoworld.boss_tips_alpha": "Alpha Mammoth\nTrumpet freezes you. Watch for ice spikes and tusks.\n\nAt 200 HP\n22 attack, 12 armor, +10% speed.\n\nGlacial Burst\nLeave the snow rings within 1.2s to avoid 14 damage, freezing, slow and launch.",
        "scan.dinoworld.no_rifle": "None needed (Tier 1)",
        "scan.dinoworld.taming_guide": "TAMING & CARE\nTier: %s\nTreat: %s\nRifle: %s\nShots to sleep: %s\nBest Feeder Ration:\n%s",
        "scan.dinoworld.order_changed": "%s order: %s",
        "scan.dinoworld.needs": "Hunger\n%s\nThirst\n%s\nFriendliness\n%s\nGrowth: %s\nTorpor: %s\nTemper: %s\nDiet: %s",
        "hud.dinoworld.hunger": "Hunger",
        "hud.dinoworld.friend": "Friend",
        "hud.dinoworld.saddled": "[Saddle]",
        "msg.dinoworld.growth_used": "%s grew to %s%% (Friendliness: %s%%)",
        "msg.dinoworld.stunt_used": "%s shrank & paused at %s%%",
        "msg.dinoworld.fed_status": "Hunger: %s%% · Friendliness: %s%%",
        "msg.dinoworld.ride.not_owner": "Only this creature's owner can saddle or ride it.",
        "msg.dinoworld.ride.too_small": "%s is too small to wear a saddle or carry a rider.",
        "msg.dinoworld.ride.too_young": "%s must be grown (>= 80%%) before riding or wearing a saddle.",
        "msg.dinoworld.ride.already_saddled": "%s is already wearing a saddle.",
        "msg.dinoworld.ride.saddled": "Equipped saddle on %s!",
        "msg.dinoworld.ride.unsaddled": "Removed saddle from %s.",
        "msg.dinoworld.ride.need_saddle": "%s needs a Prehistoric or Vanilla Saddle equipped first.",
        "msg.dinoworld.ride.low_friendliness": "%s's Friendliness is too low (< 25) to let you ride!",
        "msg.dinoworld.ride.sleeping": "%s is still sedated and cannot be ridden yet.",
        "msg.dinoworld.ride.bucked": "%s threw you off because Friendliness dropped below 20!",
    }
    keys_vi = {
        "item.dinoworld.guidebook": "Cẩm nang DinoWorld",
        "tooltip.dinoworld.guidebook": "Chuột phải để mở từ điển tra cứu toàn bộ vật phẩm, máy móc & 127 loài sinh vật.",
        "guide.dinoworld.lang": "vi",
        "guide.dinoworld.title": "Cẩm nang DinoWorld",
        "guide.dinoworld.search": "Tìm vật phẩm, loài...",
        "guide.dinoworld.recipe": "Công thức / Cách tạo",
        "guide.dinoworld.no_results": "Không tìm thấy mục nào khớp từ khóa.",
        "guide.dinoworld.cat.overview": "Mở đầu",
        "guide.dinoworld.cat.machines": "Máy móc",
        "guide.dinoworld.cat.building": "Xây dựng",
        "guide.dinoworld.cat.fossils": "Hóa thạch",
        "guide.dinoworld.cat.gear": "Dụng cụ",
        "guide.dinoworld.cat.flora": "Cây & Đá",
        "guide.dinoworld.cat.species": "127 Loài",
        "gui.dinoworld.ignite": "Mở cổng ngay",
        "gui.dinoworld.slot.sample": "Mẫu",
        "gui.dinoworld.slot.egg": "Trứng",
        "gui.dinoworld.slot.output": "Kết quả",
        "gui.dinoworld.slot.fossil": "Mẫu cổ",
        "gui.dinoworld.slot.find": "Nhận",
        "gui.dinoworld.slot.byprod": "Phụ",
        "gui.dinoworld.slot.heater": "Sưởi +6°C",
        "gui.dinoworld.slot.catalyst": "DNA Tím",
        "gui.dinoworld.slot.embryo": "Phôi",
        "gui.dinoworld.slot.food_in": "Nguyên liệu",
        "gui.dinoworld.slot.ration": "Khẩu phần",
        "gui.dinoworld.slot.core": "Lõi cổng",
        "gui.dinoworld.status.output_full": "Ô kết quả đầy!",
        "gui.dinoworld.status.extracting": "Đang tách %s%%",
        "gui.dinoworld.status.ready_dna": "Mẫu hoặc DNA+Trứng",
        "gui.dinoworld.status.decoding": "Giải mã %s%%",
        "gui.dinoworld.status.ready_arch": "Đá khắc / Cây cổ",
        "gui.dinoworld.status.clear_above": "Cần trống phía trên!",
        "gui.dinoworld.status.cold_slow": "Lạnh (<30°C · 0.5×)",
        "gui.dinoworld.status.incubating": "Đang ấp >=30°C",
        "gui.dinoworld.status.idle_incubator": "Đặt Phôi / Trứng",
        "gui.dinoworld.status.splicing": "Đang lai %s%%",
        "gui.dinoworld.status.bad_pair": "DNA không hợp nhau",
        "gui.dinoworld.status.need_amethyst": "Cần %s DNA Tím",
        "gui.dinoworld.status.failed": "Thất bại! Mất mẫu",
        "gui.dinoworld.status.ready_hybrid": "Nạp 2 mẫu DNA",
        "gui.dinoworld.status.compressing": "Đang nén %s%%",
        "gui.dinoworld.status.ready_food": "2× Thức ăn cùng loại",
        "gui.dinoworld.feeder_radius": "Tự cho ăn: 12 block",
        "gui.dinoworld.diet.carnivore": "Thịt",
        "gui.dinoworld.diet.herbivore": "Cây",
        "gui.dinoworld.diet.fish": "Cá",
        "gui.dinoworld.diet.insect": "C.trùng",
        "gui.dinoworld.era.mesozoic": "Đích: Kỷ Khủng Long",
        "gui.dinoworld.era.ice_age": "Đích: Kỷ Băng Hà",
        "gui.dinoworld.era.blocked": "Cần 2 ô trống trên máy",
        "gui.dinoworld.era.active": "Cổng đang mở phía trên",
        "gui.dinoworld.era.none": "Đặt Lõi cổng vào ô",
        "tooltip.dinoworld.scanner_1": "Chuột phải trời: Radar 48m | Shift+Trời: Nhật ký thực địa",
        "tooltip.dinoworld.scanner_2": "Chuột phải sinh vật/Boss: Xem hồ sơ | Shift+Thú: Đổi lệnh",
        "scan.dinoworld.radar_empty": "Radar sinh học: Không thấy sinh vật tiền sử trong 48 block.",
        "scan.dinoworld.radar_found": "Radar (%s quanh đây): %s — %sm %s",
        "scan.dinoworld.radar_boss": "CẢNH BÁO BOSS (%s quanh đây): %s — %sm %s!",
        "scan.dinoworld.dir.n": "Bắc",
        "scan.dinoworld.dir.ne": "Đông Bắc",
        "scan.dinoworld.dir.e": "Đông",
        "scan.dinoworld.dir.se": "Đông Nam",
        "scan.dinoworld.dir.s": "Nam",
        "scan.dinoworld.dir.sw": "Tây Nam",
        "scan.dinoworld.dir.w": "Tây",
        "scan.dinoworld.dir.nw": "Tây Bắc",
        "scan.dinoworld.log_no_pets": "Không có thú cưng nào trong 64 block.",
        "scan.dinoworld.log_pet_alert": "CẢNH BÁO ĐÓI/KHÁT! %s @ (%s, %s, %s) · No:%s Nước:%s",
        "scan.dinoworld.log_pet_ok": "Thú cưng gần nhất: %s @ (%s, %s, %s) · No:%s Nước:%s",
        "scan.dinoworld.log_summary": "NHẬT KÝ THỰC ĐỊA\nHồ sơ đã giải: %s/%s\nLoài đã thuần: %s\nThú cưng gần (64m): %s\n\n%s",
        "scan.dinoworld.log_contacts": "DANH BẠ RADAR (%s)\n%s",
        "scan.dinoworld.log_none_near": "Không có sinh vật trong 48 block.",
        "scan.dinoworld.log_region": "THÔNG SỐ KHU VỰC\nThế giới: %s\nQuần xã: %s\n\nMẹo: Chuột phải không khí để đánh dấu phát sáng tới 8 loài; Shift+chuột phải thú cưng để đổi lệnh.",
        "scan.dinoworld.era_overworld": "Overworld",
        "scan.dinoworld.era_dino": "Kỷ Khủng Long",
        "scan.dinoworld.era_ice": "Kỷ Băng Hà",
        "scan.dinoworld.boss_enraged": "Pha 2 - Cuồng nộ",
        "scan.dinoworld.boss_normal": "Bình thường",
        "scan.dinoworld.boss_dossier": "HỒ SƠ BOSS THỜI KỲ\n%s\nMáu: %s/%s\nPha: %s\nThời kỳ: %s",
        "scan.dinoworld.boss_tips_tyrant": "T-Rex Bạo Chúa\nGầm làm chậm, giậm đất hất lùi.\n\nKhi còn 200 HP\n27 công, 8 giáp, +15% tốc độ.\n\nNứt dung nham\nNé ba vệt lửa trong 1,2 giây để tránh 16 sát thương và cháy 3 giây.",
        "scan.dinoworld.boss_tips_alpha": "Ma Mút Đầu Đàn\nTiếng rống làm đóng băng. Coi chừng gai và ngà.\n\nKhi còn 200 HP\n22 công, 12 giáp, +10% tốc độ.\n\nBăng bùng nổ\nRa khỏi vòng tuyết trong 1,2 giây để tránh 14 sát thương, đóng băng, chậm và hất tung.",
        "scan.dinoworld.no_rifle": "Không cần (Cấp 1)",
        "scan.dinoworld.taming_guide": "THUẦN HÓA & NUÔI\nCấp: %s\nMồi: %s\nSúng: %s\nPhát mê còn: %s\nKhẩu phần tốt nhất:\n%s",
        "scan.dinoworld.order_changed": "Lệnh %s: %s",
        "scan.dinoworld.needs": "Đói\n%s\nKhát\n%s\nThân thiện\n%s\nPhát triển: %s\nĐộ mê: %s\nTính khí: %s\nThức ăn: %s",
        "hud.dinoworld.hunger": "Đói",
        "hud.dinoworld.friend": "Thân",
        "hud.dinoworld.saddled": "[Yên]",
        "msg.dinoworld.growth_used": "%s tăng trưởng %s%% (Thân thiện: %s%%)",
        "msg.dinoworld.stunt_used": "%s đã thu nhỏ & khóa ở %s%%",
        "msg.dinoworld.fed_status": "Đói: %s%% · Thân thiện: %s%%",
        "msg.dinoworld.ride.not_owner": "Chỉ chủ sở hữu mới có quyền gắn yên hoặc cưỡi sinh vật này.",
        "msg.dinoworld.ride.too_small": "%s quá nhỏ nên không thể đeo yên hoặc cưỡi.",
        "msg.dinoworld.ride.too_young": "%s cần lớn tối thiểu 80%% mới có thể đeo yên & cưỡi.",
        "msg.dinoworld.ride.already_saddled": "%s đã được gắn yên sẵn rồi.",
        "msg.dinoworld.ride.saddled": "Đã trang bị yên cưỡi cho %s!",
        "msg.dinoworld.ride.unsaddled": "Đã tháo yên cưỡi khỏi %s.",
        "msg.dinoworld.ride.need_saddle": "Cần gắn Yên cưỡi khủng long (hoặc Yên ngựa thường) cho %s trước.",
        "msg.dinoworld.ride.low_friendliness": "Độ thân thiện của %s quá thấp (< 25), hãy cho ăn thêm trước khi cưỡi!",
        "msg.dinoworld.ride.sleeping": "%s đang bị gây mê, chưa thể cưỡi lúc này.",
        "msg.dinoworld.ride.bucked": "%s đã hất bạn xuống vì Độ thân thiện tụt dưới 20!",
    }
    for loc, additions in (("en_us", keys_en), ("vi_vn", keys_vi)):
        p = ASSETS / f"lang/{loc}.json"
        data = json.loads(p.read_bytes())
        data.update(additions)
        write(p, data)


def generate(preview_path=None):
    gp = json.loads(GAMEPLAY.read_bytes())
    species_list = json.loads(MANIFEST.read_bytes())
    era_spawns = json.loads((OUT / "dinoworld/era_spawns.json").read_bytes())

    entries = (
        build_overview()
        + build_machines()
        + build_building(gp)
        + build_fossils(gp)
        + build_gear(gp)
        + build_flora(gp)
        + build_species(species_list, era_spawns)
    )

    expected_items = (
        {"dna_splicer"}
        | set(gp["items"].keys())
        | {k for k, v in gp["blocks"].items() if v["kind"] not in ("gate", "spike")}
        | {f"{s['id']}_{suf}" for s in species_list for suf in ("spawn_egg", "dna", "embryo", "egg")}
    )
    covered = {it for ent in entries for it in ent["items"]}
    missing = sorted(expected_items - covered)
    assert not missing, f"Guidebook missing items: {missing}"
    assert covered == expected_items, f"Guidebook item set mismatch: extra={sorted(covered - expected_items)}"

    write(OUT / "dinoworld/guidebook.json", {"entries": entries})

    icon = render_guidebook_icon()
    tex_path = ASSETS / "textures/item/guidebook.png"
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    icon.save(tex_path)
    write(ASSETS / "models/item/guidebook.json", {"parent": "minecraft:item/generated", "textures": {"layer0": "dinoworld:item/guidebook"}})
    write(DATA / "recipe/guidebook.json", {"type": "minecraft:crafting_shapeless", "ingredients": [{"item": "minecraft:book"}, {"item": "minecraft:bone"}], "result": {"id": "dinoworld:guidebook", "count": 1}})
    update_langs()

    print(f"Generated guidebook.json ({len(entries)} entries covering {len(covered)}/{len(expected_items)} mod items), 32x32 icon, recipe & lang keys.")
    if preview_path:
        write_icon_preview(icon, preview_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", help="Optional preview output path for the 32x32 guidebook icon.")
    args = parser.parse_args()
    generate(args.preview)
