package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.google.common.collect.ImmutableSet;
import java.util.List;
import net.fabricmc.fabric.api.object.builder.v1.trade.TradeOfferHelper;
import net.fabricmc.fabric.api.object.builder.v1.world.poi.PointOfInterestHelper;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;

/**
 * Paleontologist Villager profession (bound to {@code paleontologist_desk}) and Wandering Trader prehistoric offers.
 */
public final class PaleontologistVillager {
    public static final ResourceKey<PoiType> PALEONTOLOGIST_POI_KEY =
            ResourceKey.create(Registries.POINT_OF_INTEREST_TYPE, DinoWorld.id("paleontologist_poi"));
    public static PoiType PALEONTOLOGIST_POI;
    public static VillagerProfession PALEONTOLOGIST;

    private PaleontologistVillager() {}

    public static void register() {
        var desk = BuiltInRegistries.BLOCK.get(DinoWorld.id("paleontologist_desk"));
        PALEONTOLOGIST_POI = PointOfInterestHelper.register(DinoWorld.id("paleontologist_poi"), 1, 1, desk);
        PALEONTOLOGIST = Registry.register(
                BuiltInRegistries.VILLAGER_PROFESSION,
                DinoWorld.id("paleontologist"),
                new VillagerProfession(
                        "paleontologist",
                        holder -> holder.is(PALEONTOLOGIST_POI_KEY),
                        holder -> holder.is(PALEONTOLOGIST_POI_KEY),
                        ImmutableSet.of(),
                        ImmutableSet.of(),
                        SoundEvents.VILLAGER_WORK_CARTOGRAPHER));

        for (int lvl = 1; lvl <= 5; lvl++) {
            final int level = lvl;
            TradeOfferHelper.registerVillagerOffers(PALEONTOLOGIST, level, factories -> factories.addAll(listingsForLevel(level)));
        }
        TradeOfferHelper.registerWanderingTraderOffers(2, factories -> factories.addAll(wandererRareListings()));
    }

    public static List<VillagerTrades.ItemListing> listingsForLevel(int level) {
        return switch (level) {
            case 1 -> List.of(
                    buyForEmeralds("mesozoic_relic", 2, 3, 12, 2),
                    buyForEmeralds("glacial_relic", 2, 3, 12, 2),
                    buyForEmeralds("prehistoric_plant_fossil", 3, 2, 12, 2),
                    sellForEmeralds(4, "mesozoic_fossil", 2, 12, 2),
                    sellForEmeralds(4, "ice_age_fossil", 2, 12, 2),
                    sellForEmeralds(5, "field_scanner_book", 1, 6, 3)
            );
            case 2 -> List.of(
                    sellForEmeralds(3, "tranq_dart", 8, 12, 5),
                    sellForEmeralds(3, "herbivore_ration", 4, 12, 5),
                    sellForEmeralds(3, "carnivore_ration", 4, 12, 5),
                    sellForEmeralds(6, "dna_syringe", 1, 6, 8)
            );
            case 3 -> List.of(
                    buyForEmeralds("ancient_inscribed_stone", 1, 4, 10, 10),
                    sellForEmeralds(5, "dino_medkit", 2, 10, 10),
                    sellForEmeralds(5, "dino_stimulant", 2, 10, 10),
                    sellForEmeralds(7, "archaeology_brush", 1, 6, 12)
            );
            case 4 -> List.of(
                    sellForEmeralds(8, "ancient_map_fragment", 1, 8, 15),
                    sellForEmeralds(7, "dino_whistle", 1, 6, 15),
                    sellForEmeralds(9, "growth_serum", 2, 8, 15),
                    sellForEmeralds(6, "apex_tranq_dart", 6, 10, 15)
            );
            case 5 -> List.of(
                    sellForEmeralds(16, "dino_cryo_pod", 1, 4, 30),
                    sellForEmeralds(12, "mutagen_dna", 4, 8, 25),
                    sellForEmeralds(14, "boss_locator_map", 1, 4, 30),
                    sellRandomNaturalDna(14, 4, 30)
            );
            default -> List.of();
        };
    }

    public static List<VillagerTrades.ItemListing> wandererRareListings() {
        return List.of(
                sellRandomNaturalDna(14, 2, 12),
                sellForEmeralds(8, "ancient_map_fragment", 1, 3, 8),
                sellForEmeralds(10, "mutagen_dna", 2, 4, 8),
                sellForEmeralds(6, "dino_stimulant", 2, 4, 6)
        );
    }

    private static VillagerTrades.ItemListing buyForEmeralds(String itemId, int costCount, int emeralds, int maxUses, int xp) {
        return (entity, random) -> {
            Item item = Expansion.item(itemId);
            if (item == Items.AIR) return null;
            return new MerchantOffer(new ItemCost(item, costCount), new ItemStack(Items.EMERALD, emeralds), maxUses, xp, 0.05f);
        };
    }

    private static VillagerTrades.ItemListing sellForEmeralds(int emeralds, String itemId, int count, int maxUses, int xp) {
        return (entity, random) -> {
            Item item = Expansion.item(itemId);
            if (item == Items.AIR) return null;
            return new MerchantOffer(new ItemCost(Items.EMERALD, emeralds), new ItemStack(item, count), maxUses, xp, 0.05f);
        };
    }

    private static VillagerTrades.ItemListing sellRandomNaturalDna(int emeralds, int maxUses, int xp) {
        return (entity, random) -> {
            var pool = DinoRegistry.ENTRIES.stream().filter(e -> e.species().hybrid() == null).toList();
            if (pool.isEmpty()) return null;
            Item dna = pool.get(random.nextInt(pool.size())).dna().get();
            return new MerchantOffer(new ItemCost(Items.EMERALD, emeralds), new ItemStack(dna, 1), maxUses, xp, 0.05f);
        };
    }
}
