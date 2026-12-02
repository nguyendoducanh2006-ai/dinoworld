package com.dinoworldteam.dinoworld.entity;

import java.util.Comparator;
import java.util.EnumSet;
import net.minecraft.world.entity.ai.goal.Goal;

/** Follow an older member so flock movement cannot form cycles. */
final class FollowGroupGoal extends Goal {
    private final Dinosaur mob;
    private Dinosaur leader;
    FollowGroupGoal(Dinosaur mob){this.mob=mob;setFlags(EnumSet.of(Flag.MOVE));}
    @Override public boolean canUse(){
        if(mob.getTarget()!=null || mob.getRandom().nextInt(16)!=0)return false;
        leader=mob.level().getEntitiesOfClass(Dinosaur.class,mob.getBoundingBox().inflate(18,9,18),
                d->d.getType()==mob.getType() && d.getId()<mob.getId() && d.isAlive())
                .stream().min(Comparator.comparingInt(Dinosaur::getId)).orElse(null);
        return leader!=null && mob.distanceToSqr(leader)>36;
    }
    @Override public void start(){mob.getNavigation().moveTo(leader,1.1);}
    @Override public boolean canContinueToUse(){return leader!=null && leader.isAlive() && mob.getTarget()==null && !mob.getNavigation().isDone() && mob.distanceToSqr(leader)>12;}
    @Override public void stop(){leader=null;mob.getNavigation().stop();}
}