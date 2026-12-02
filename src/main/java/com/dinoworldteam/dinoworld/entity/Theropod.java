package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.data.Species;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.goal.LeapAtTargetGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.level.Level;

public final class Theropod extends PrehistoricLandEntity {
    public Theropod(EntityType<? extends Dinosaur> type, Level level, Species species) {
        super(type, level, species);
        if (species.clips().contains("pounce_leap")) {
            goalSelector.addGoal(1, new LeapAtTargetGoal(this, 0.34F));
        }

    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && species().clips().contains("pounce_leap") && onGround()) {
            var approach = target.position().subtract(position()).horizontalDistanceSqr();
            if (approach > 0.01) {
                var heading = target.position().subtract(position()).multiply(1, 0, 1).normalize();
                double side = getRandom().nextBoolean() ? 0.32 : -0.32;
                push(-heading.z * side, 0.12, heading.x * side);
            }
        }
        return hit;
    }
}
