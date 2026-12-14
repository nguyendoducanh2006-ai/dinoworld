package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.data.Species;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;

public final class LargeHerbivore extends PrehistoricLandEntity {
    public LargeHerbivore(EntityType<? extends Dinosaur> type, Level level, Species species) {
        super(type, level, species);
    }
}
