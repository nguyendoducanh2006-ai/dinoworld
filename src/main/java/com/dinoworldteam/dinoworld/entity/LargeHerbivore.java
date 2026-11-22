package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.data.Species;
import java.util.Comparator;
import java.util.EnumSet;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.level.Level;

public final class LargeHerbivore extends Dinosaur {
    public LargeHerbivore(EntityType<? extends Dinosaur> type, Level level, Species species) {
        super(type, level, species);
        goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.1, false));
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        goalSelector.addGoal(4, new FollowHerd());
    }

    private final class FollowHerd extends Goal {
        private LargeHerbivore leader;
        private int nextSearch;

        FollowHerd() { setFlags(EnumSet.of(Flag.MOVE)); }

        @Override
        public boolean canUse() {
            if (getTarget() != null || tickCount < nextSearch) return false;
            nextSearch = tickCount + 60 + getRandom().nextInt(40);
            leader = level().getEntitiesOfClass(LargeHerbivore.class, getBoundingBox().inflate(14, 4, 14),
                    mob -> mob.getType() == getType() && mob.isAlive() && mob.getId() < getId())
                    .stream().min(Comparator.comparingInt(LargeHerbivore::getId)).orElse(null);
            return leader != null && distanceToSqr(leader) > 36;
        }

        @Override
        public void start() { getNavigation().moveTo(leader, 1.0); }

        @Override
        public boolean canContinueToUse() {
            return leader != null && leader.isAlive() && getTarget() == null
                    && !getNavigation().isDone() && distanceToSqr(leader) > 16;
        }

        @Override
        public void stop() { leader = null; getNavigation().stop(); }
    }
}
