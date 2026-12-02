package com.dinoworldteam.dinoworld.entity;
import com.dinoworldteam.dinoworld.data.Species;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.navigation.*;
import net.minecraft.world.level.Level;
public final class PrehistoricSemiAquaticEntity extends PrehistoricAquaticEntity {
    public PrehistoricSemiAquaticEntity(EntityType<? extends Dinosaur> type,Level level,Species s){super(type,level,s);}
    @Override protected PathNavigation createNavigation(Level level){return new AmphibiousPathNavigation(this,level);}
}