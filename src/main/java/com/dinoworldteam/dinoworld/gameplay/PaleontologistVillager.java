package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.DinoWorld;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.google.common.collect.ImmutableSet;
import java.util.List;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.village.VillagerTradesEvent;
import net.neoforged.neoforge.event.village.WandererTradesEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Paleontologist Villager profession (bound to {@code paleontologist_desk}) and Wandering Trader prehistoric offers.
 */
public final class PaleontologistVillager {
    private static final DeferredRegister<PoiType> POIS = DeferredRegister.create(Registries.POINT_OF_INTEREST_TYPE, DinoWorld.ID);
    private static final DeferredRegister<VillagerProfession> PROFESSIONS = DeferredRegister.create(Registries.VILLAGER_PROFESSION, DinoWorld.ID);

    public static final DeferredHolder<PoiType, PoiType> PALEONTOLOGIST_POI = POIS.register("paleontologist_poi",
            () -> new PoiType(
                    ImmutableSet.copyOf(BuiltInRegistries.BLOCK.get(DinoWorld.id("paleontologist_desk"))
                            .getStateDefinition().getPossibleStates()),
                    1, 1));

    public static final DeferredHolder<VillagerProfession, VillagerProfession> PALEONTOLOGIST = PROFESSIONS.register("paleontologist",
            () -> new VillagerProfession(
                    "paleontologist",
                    holder -> holder.is(PALEONTOLOGIST_POI.getKey()),
                    holder -> holder.is(PALEONTOLOGIST_POI.getKey()),
                    ImmutableSet.of(),
                    ImmutableSet.of(),
                    SoundEvents.VILLAGER_WORK_CARTOGRAPHER));

    private PaleontologistVillager() {}

    public static void register(IEventBus bus) {
        POIS.register(bus);
        PROFESSIONS.register(bus);
        NeoForge.EVENT_BUS.addListener(PaleontologistVillager::onVillagerTrades);
        NeoForge.EVENT_BUS.addListener(PaleontologistVillager::onWandererTrades);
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

    private static void onVillagerTrades(VillagerTradesEvent event) {
        if (event.getType() != PALEONTOLOGIST.get()) return;
        for (int lvl = 1; lvl <= 5; lvl++) {
            event.getTrades().get(lvl).addAll(listingsForLevel(lvl));
        }
    }

    private static void onWandererTrades(WandererTradesEvent event) {
        event.getRareTrades().addAll(wandererRareListings());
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
