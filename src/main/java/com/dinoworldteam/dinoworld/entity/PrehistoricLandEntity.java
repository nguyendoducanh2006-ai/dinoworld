package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.data.Species;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
import net.minecraft.world.entity.ai.goal.PanicGoal;

public abstract class PrehistoricLandEntity extends Dinosaur {
    protected PrehistoricLandEntity(EntityType<? extends Dinosaur> type,Level level,Species species) {
        super(type,level,species);
        if(species.id().equals("dodo"))goalSelector.addGoal(1,new PanicGoal(this,1.35));
    }
}