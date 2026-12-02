package com.dinoworldteam.dinoworld.entity;
import com.dinoworldteam.dinoworld.data.Species;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.Level;
public final class PrehistoricArthropodEntity extends PrehistoricLandEntity {
    public PrehistoricArthropodEntity(EntityType<? extends Dinosaur> type, Level level, Species s){super(type,level,s);}
    @Override public boolean onClimbable(){return horizontalCollision || super.onClimbable();}
}