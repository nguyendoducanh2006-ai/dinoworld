package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.entity.Dinosaur;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.item.ItemEntity;

/** Central dispatch for the small set of Mixin hooks replacing NeoForge living events. */
public final class FabricHooks {
    private FabricHooks() {}

    /** Return negative value to cancel the damage. */
    public static float modifyIncomingDamage(LivingEntity entity, DamageSource source, float amount) {
        float modified = EndgameBossGear.modifyIncomingDamage(entity, source, amount);
        if (modified < 0f) return -1f;
        return ExplorationGearAndHazards.modifyIncomingDamage(entity, source, modified);
    }

    public static float modifyKnockback(LivingEntity entity, float strength) {
        return ExplorationGearAndHazards.modifyKnockback(entity, strength);
    }

    public static void addExtraDeathDrops(LivingEntity entity) {
        if (entity.level().isClientSide) return;
        List<ItemEntity> extra = new ArrayList<>();
        ExplorationSites.addBossDrops(entity, extra);
        WildVariantsAndScanner.addVariantDrops(entity, extra);
        for (ItemEntity drop : extra) {
            entity.level().addFreshEntity(drop);
        }
    }

    public static void onDinosaurFinalizeSpawn(Dinosaur dino, MobSpawnType spawnType) {
        WildVariantsAndScanner.onDinosaurFinalizeSpawn(dino, spawnType);
    }
}
