package com.dinoworldteam.dinoworld.entity;

import java.util.EnumSet;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

/** Owns MOVE only for a short waypoint, including an approach from the flank. */
final class FollowGroupGoal extends Goal {
    private final Dinosaur mob;
    private final Wildlife brain;
    private Vec3 last;

    FollowGroupGoal(Dinosaur mob) {
        this.mob=mob;
        brain=mob.wildlife;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    @Override public boolean canUse() {
        return brain.destination!=null && mob.tickCount<brain.moveUntil && brain.active()
                && !mob.sleeping() && !mob.sitting() && mob.distanceToSqr(brain.destination)>2.25
                && (mob.getTarget()==null || brain.flank!=0 && !mob.isWithinMeleeAttackRange(mob.getTarget()));
    }
    @Override public boolean canContinueToUse() {
        return canUse() && (!mob.getNavigation().isDone() || last!=brain.destination);
    }
    @Override public void start() { tick(); }
    @Override public void tick() {
        if (last!=brain.destination) {
            last=brain.destination;
            mob.getNavigation().moveTo(last.x,last.y,last.z,brain.speed);
        }
    }
    @Override public void stop() {
        if (last==brain.destination) brain.destination=null;
        last=null;
        mob.getNavigation().stop();
    }
}