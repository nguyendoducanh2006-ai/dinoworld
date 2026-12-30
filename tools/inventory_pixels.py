"""Hand-pixelled inventory art. Run last after legacy art generators to refresh all inventory sprites."""
from pathlib import Path
from PIL import Image
import inventory_supplies
from inventory_species import save_species

COLORS = dict(zip(
    "KdsSlHWbBFGgacCTtRrPpXxEehmUvVnNqQ",
    """191722 292837 414154 63657a 959bb0 c8dbe1 fff8da b29473 e3c79a fff19a
    ffb832 bf611e 704128 2b7895 39dbe7 abffff 124661 c32e35 731f35 ff6650
    ffa985 f3f6ff 91b6c2 95db45 44933a 225337 996039 dc9650 574031 432633
    8265ba e2a0f5 a86534 533128""".split(), strict=True))
SLOTS = ("helmet", "chestplate", "leggings", "boots")
ART = {}


def sprite(name, rows, mirror=False, ice=False):
    rows = rows.split()
    if mirror:
        assert all(len(row) == 8 for row in rows), name
        tint = str.maketrans("FGg", "TCc") if ice else {}
        rows = [row + row[::-1].translate(tint) for row in rows]
    width = max(map(len, rows))
    assert width <= 16 and len(rows) <= 16, name
    image = Image.new("RGBA", (16, 16))
    for y, row in enumerate(rows, (16-len(rows))//2):
        for x, char in enumerate(row, (16-width)//2):
            if char != ".":
                image.putpixel((x, y), (*bytes.fromhex(COLORS[char]), 255))
    ART[name] = image


# Matching silhouettes for the four equipment slots, with transparent face openings.
sprite("scarab_helmet", """
...K..K.
..KFKKGK
..KGgSGg
.KlSsSss
.KssKKsd
.KPFKddd
.KsSssKs
.KgGGggG
.KdFK.GK
.KFK....
.KGK....
..K.....
""", True)
sprite("abyssal_scale_helmet", """
.K......
KCK..KKK
KtCKKTCc
.KtKWBBC
.KcWBWBB
.KBbKKBB
.KbCTKbb
.KBKKBBB
.KWWKKWB
.KbK..KW
.KBK...K
..K.....
""", True)
sprite("scarab_chestplate", """
.K...K..
KWK.KsK.
KBKKSlKK
.KBBsSsG
.KbdsKGK
..KdsGKF
...KsKGG
...KsdKG
...KssGd
...KSssd
...KggGG
....Kddd
.....KKK
""", True, True)
sprite("abyssal_scale_chestplate", """
..K..K..
.KWKKBK.
.KBWBbKK
KBbsSSss
KssKBBdC
.KKKsdWT
...KWBdT
...KsdBC
...KWBdt
...KsSsd
...KbBBB
....Kddd
.....KKK
""", True)
for prefix, trim, band, knee, boot, claw in [
        ("scarab", "gGGF", "GgS", "Ggd", "FGGg", "FGF"),
        ("abyssal_scale", "BbCT", "Bss", "WTC", "WBBb", "WBW")]:
    sprite(prefix+"_leggings", f"""
...KKKKK
..KS{trim}
..KssSsd
..KlsSss
..KSssKK
..K{band}K.
..K{knee}K.
..KSsdK.
..KssdK.
..KSdK..
..KddK..
...KK...
""", True, prefix=="scarab")
    accent = "C" if prefix == "abyssal_scale" else "G"
    sprite(prefix+"_boots", f"""
...KKKK.
..K{boot}K
..KSdsK.
..Ks{accent}dK.
..KSsdK.
.KlSsdK.
.KsddK..
.K{claw}K..
.KKKKK..
""", True, prefix=="scarab")

# Field equipment
sprite("dino_medkit", """
.....KKKKKK
....KSlHHSsK
....KsKKKKdK
.KKKKKKKKKKKKKK
KPHXXXXXXXXXHRrK
KRGSHHHHHHSGRrdK
KPrXHHPPHHXrRrdK
KRrXHHRRHHXrRrdK
KRrXRRRRRRXrRrdK
KRrHRRRRRRHrRrdK
KRrxHHRRHHxrRrdK
KRrxHHRRHHxrRrdK
KrrSxxxxxxSrrddK
.KKKKKKKKKKKKKK
""")
sprite("dino_whistle", """
.........KKKK
.......KKFFFGK
.....KKFGGGgGgK
...KKFGGGgKggK
..KFFGGggKKgK
.KFggGGggggK
KFGKKgGGggK
KGKssKgGgK
KGKddKgGgK
.KGKKGGgK
.KgGGggK
KSKKKKK
KHK.KK
.KSSK
..KK
""")
sprite("dna_syringe", """
...........KK
..........KHSK
.........KKslSK
........KSKKsdK
.......KXHSKKK
......KXTTSK
...K.KXTCcK
..KHKXTcnK
...KXTcnK
...KTCnKlK
...KccK.K
..KHSK
..SKK
.l
S
""")
sprite("dino_saddle", """
...........KKK
..KK......KUmK
.KUmK....KUmqK
.KmUmKKKKUmqaK
KUmqUUUUqmaavK
KmqaqmmmqaaVvK
KqaVaaaaVVgGaK
KaVvVVVVvaFaVK
KavKKSsKKamKK
KvK..KSK.KmK
.K..KHSsKKaK
....KlKlKKvK
....KSHSK.K
.....KKK
""")
sprite("dino_tracker_collar", """
....KKKKKKKK
..KKUUmmqqaaKK
.KUqaVVVVVVaamK
KmavKKKKKKKKVaVK
KUvK........KaqK
KmaK........KmmK
KqmaK......KmaVK
.KGqmKKKKKKmGvK
.KgmaKlHHlKagK
..KKvKcTTcKvK
....KKCTCcKK
.....KtccTK
......KSSK
.......KK
""")
# Four rations with distinct silhouettes and visible ingredients.
sprite("carnivore_ration", """
...KKKKK
..KpPPPpKK
.KpPRRRPpPK
KpPRrRrpRRPK
KpRrRrpRrRPK.KK
KPRRrpRrRRpKKWK
KRpPpRRRPpKBWWK
KrRpppppRKBBKK
.KrrRRRrKbKWK
..KKrrrKK.KK
..KGGGGGGGK
...KgGGGgK
....KKKKK
""")
sprite("herbivore_ration", """
........KK
..KK...KEK..KK
.KEeK.KEeK.KEK
.KeEeKEeeKKEeK
KKEeeEeehKEehK
KEheeeheEeehK
.KeehehEeehK
..KehhehehKK
..KKGGGGGFgK
..KgGFGGGgK
...KKehheK
...KeheeheK
..KehKehKhK
..KK.KKK.KK
""")
sprite("fish_ration", """
..........KK..
........KKccKK
......KKCTTCcK
.....KCTcXKKCK
....KTCcHXKKCK
KK.KTccHHXXCcK
KcKCTcgGHxxcK
KTCccgGFHxcK
.KcCggGxxcK
.KcHxgxxKK
KCTKxxKK
KcK.KK
KK
""")
sprite("insect_ration", """
...KKKKKKKK
..KUGFGGGGqK
..KqqqqqqqaK
...KxxxxxxK
..KWHFvvFFxK
.KWHFvFFvFGxK
.KXFGGvvFGGxK
.KHFvVKKVvGxK
.KxFFKUKqKGxK
.KxvVKUKqKVvK
.KxFFKUKqKGcK
.KcFvVKKVvgcK
.KcGGGgggggcK
..KSHxxxxHSK
...KKKKKKKKK
""")

# The doors share a steel frame, with different glazing, locks and safety markings.
sprite("auto_sliding_door", """
KKKKKKKKKKKKKK
KSHHSlCCSlHHSK
KssssdKKdssssK
KHTTXxKKXTTcxK
KHXXXcKKTTccxK
KHXTccKKTcccSK
KHccctKKccctSK
KHccttKKccttSK
KHSSSsKKSSSssK
KHXTccKKXTccxK
KHTcccKKTcccSK
KHccctKKccctSK
KHccttKKccttSK
KllllsKKlllsSK
KssssdKKdsssdK
KKKKKKKKKKKKKK
""")
sprite("modern_glass_door", """
KKKKKKKKKK
KXHHHHHHlK
KHtcTTTXSK
KHcTTXXTSK
KHTTXXTcSK
KHTXXTccSK
KHXXTcccSK
KHXTccssSK
KHTcccKHSK
KHccccKlSK
KHccccttSK
KHccctttSK
KHccttttSK
KHllllllSK
KxSSSSSSsK
KKKKKKKKKK
""")
sprite("containment_blast_door", """
KKKKKKKKKKKKKK
KlSSsRPPRsSSSK
KSsddrrrrddsSK
KslllSKKSlllSK
KlSSsdKKdSSssK
KsSssdKKdssssK
KsdssdKKdssdsK
KSlSSKllKSSlSK
KssssKRRKsssdK
KsdssdKKdssdsK
KsSssdKKdsssdK
KlSSsdKKdSSssK
KsdddKKKKdddsK
KGGddGGddGGddK
KGddGGddGGddGK
KKKKKKKKKKKKKK
""")
sprite("quarantine_lab_door", """
KKKKKKKKKKKK
KXHHHHHHHHlK
KHKssssssKSK
KHsTTXTCtsSK
KHsTXTCctsSK
KHsTTccctsSK
KHKddddddKSK
KXHHHHHHHHlK
KtcCCTCCcttK
KWHxRRxxKsSK
KWHRRRRxKCSK
KWHxRRxxKdSK
KWHHHHHHHHlK
KHxssssssxlK
KxllllllllSK
KKKKKKKKKKKK
""")


inventory_supplies.draw(sprite)


def save_icons(asset):
    save_species(asset, COLORS)
    for name, image in ART.items():
        image.save(asset / "textures/item" / (name + ".png"))


if __name__ == "__main__":
    save_icons(Path(__file__).resolve().parents[1] / "src/generated/resources/assets/dinoworld")
