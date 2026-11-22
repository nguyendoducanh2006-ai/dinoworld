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

public final class Theropod extends Dinosaur {
    public Theropod(EntityType<? extends Dinosaur> type, Level level, Species species) {
        super(type, level, species);
        if ("pounce".equals(species.behavior())) {
            goalSelector.addGoal(1, new LeapAtTargetGoal(this, 0.34F));
        }
        goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.25, false) {
            @Override
            protected int getAttackInterval() {
                return "heavy_bite".equals(species.behavior()) ? adjustedTickDelay(40) : super.getAttackInterval();
            }
        });
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Animal.class, 12, true, false,
                prey -> prey.getBbWidth() <= getBbWidth() * 1.4F));
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && "pounce".equals(species().behavior()) && onGround()) {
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
