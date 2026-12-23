package com.dinoworldteam.dinoworld;

import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import com.dinoworldteam.dinoworld.registry.DinosaurSounds;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.phys.HitResult;

public final class DinoWorld implements ModInitializer {
    public static final String ID = "dinoworld";

    @Override
    public void onInitialize() {
        DinoRegistry.register();
        com.dinoworldteam.dinoworld.gameplay.Expansion.register();
        com.dinoworldteam.dinoworld.gameplay.ExplorationSites.register();
        com.dinoworldteam.dinoworld.gameplay.PaleontologistVillager.register();
        com.dinoworldteam.dinoworld.gameplay.WildVariantsAndScanner.register();
        com.dinoworldteam.dinoworld.gameplay.ExplorationGearAndHazards.register();
        com.dinoworldteam.dinoworld.gameplay.EndgameBossGear.register();
        DinosaurSounds.register();
        com.dinoworldteam.dinoworld.gameplay.DinoConfig.register();
        com.dinoworldteam.dinoworld.gameplay.FabricWorldgenAndLoot.register();
        ServerTickEvents.END_SERVER_TICK.register(com.dinoworldteam.dinoworld.entity.EraEcology::tick);
        com.dinoworldteam.dinoworld.gameplay.GunNetwork.register();
        com.dinoworldteam.dinoworld.gameplay.GunNetwork.registerGameplayHooks();
        net.fabricmc.fabric.api.transfer.v1.item.ItemStorage.SIDED.registerForBlockEntity(
                (be, side) -> net.fabricmc.fabric.api.transfer.v1.item.InventoryStorage.of(be, side),
                com.dinoworldteam.dinoworld.gameplay.Expansion.STORAGE.get()
        );
        com.dinoworldteam.dinoworld.splicer.DnaSplicer.registerRecipes();
    }

    public static void handleProjectileImpact(Projectile projectile, HitResult hitResult) {
        if (!projectile.level().isClientSide && hitResult instanceof net.minecraft.world.phys.EntityHitResult impact) {
            if (impact.getEntity() instanceof com.dinoworldteam.dinoworld.entity.Dinosaur d) {
                var tags = projectile.getTags();
                if (tags.contains("dw_dart") || tags.contains("dw_apex_dart")) {
                    com.dinoworldteam.dinoworld.gameplay.Care.dart(d, tags.contains("dw_apex_dart"));
                }
            } else if (impact.getEntity() instanceof com.dinoworldteam.dinoworld.gameplay.SculkSovereignBoss boss
                    && projectile.getTags().contains("dw_apex_dart")) {
                boss.exposeCore(100);
            }
        }
        if (projectile.getTags().contains("dinoworld_venom") && !projectile.level().isClientSide
                && hitResult instanceof net.minecraft.world.phys.EntityHitResult hit
                && hit.getEntity() instanceof net.minecraft.world.entity.LivingEntity victim) {
            victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.POISON, 100));
        }
    }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(ID, path);
    }
}
