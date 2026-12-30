package com.dinoworldteam.dinoworld.gameplay;

import com.dinoworldteam.dinoworld.entity.Dinosaur;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** Land path nodes refer to a corner of the mob footprint, not its centre. */
public final class SeekWaterGoal extends Goal {
    private final Dinosaur mob;
    private Path path;
    private Vec3 approach;
    private int nextScan;
    private int timeout;
    private boolean moving;

    public SeekWaterGoal(Dinosaur mob) {
        this.mob=mob;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    public boolean moving() { return moving; }

    static boolean canDrink(Dinosaur d) {
        if (d.isInWater()) return true;
        int radius=Math.max(1,(int)Math.ceil(d.getBbWidth()*.5+1));
        var reach=d.getBoundingBox().inflate(1.15,0,1.15);
        for (var p:BlockPos.withinManhattan(d.blockPosition(),radius,1,radius)) {
            if (p.getX()+1<=reach.minX || p.getX()>=reach.maxX || p.getZ()+1<=reach.minZ
                    || p.getZ()>=reach.maxZ || !Care.waterAt(d,p)) continue;
            Vec3 start=d.position().add(0,Math.min(.9,d.getBbHeight()*.8),0);
            var hit=d.level().clip(new ClipContext(start,Vec3.atBottomCenterOf(p).add(0,.95,0),
                    ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,d));
            if (hit.getType()==HitResult.Type.MISS || hit.getBlockPos().equals(p)) return true;
        }
        return false;
    }

    private boolean thirsty() {
        return !mob.isVehicle() && !mob.isPassenger() && !mob.museum() && !mob.sitting()
                && !mob.sleeping() && mob.getTarget()==null && Care.stat(mob,"Thirst")<75;
    }

    // A 3-block mob against a wall cannot always get a vanilla 4-cell start node.
    // Walk the last few blocks directly only on a level, unobstructed bank.
    private Vec3 flatApproach(BlockPos water) {
        if (mob.getBbWidth()<1.5 || !mob.onGround() || water.getY()!=mob.getBlockY()-1) return null;
        var delta=Vec3.atBottomCenterOf(water.above()).subtract(mob.position()).multiply(1,0,1);
        double length=delta.length()-mob.getBbWidth()*.5-.6;
        if (length<=0 || length>10) return null;
        var offset=delta.normalize().scale(length);
        int steps=(int)Math.ceil(length*2);
        for (int i=1;i<=steps;i++) {
            var step=offset.scale((double)i/steps);
            var ground=BlockPos.containing(mob.position().add(step)).below();
            var level=mob.level();
            if (!level.isLoaded(ground) || !level.getBlockState(ground).isFaceSturdy(level,ground,Direction.UP)
                    || !level.noCollision(mob,mob.getBoundingBox().deflate(.001).move(step))) return null;
        }
        return mob.position().add(offset);
    }

    @Override public boolean canUse() {
        if (mob.tickCount<nextScan || !thirsty()) return false;
        // A newly spawned wide animal needs a ground tick before flatApproach can run.
        // Don't spend the entire scan cooldown on an invalid four-cell start node.
        if (mob.getBbWidth() >= 1.5 && !mob.onGround() && !mob.isInWater()) return false;
        nextScan=mob.tickCount+100+Math.floorMod(mob.getId(),21);
        if (canDrink(mob)) return false;
        int size=(int)(mob.getBbWidth()+1);
        Set<BlockPos> banks=new HashSet<>();
        int sources=0;
        for (var p:BlockPos.withinManhattan(mob.blockPosition(),10,3,10)) {
            if (!Care.waterAt(mob,p)) continue;
            if (sources<3 && (approach=flatApproach(p))!=null) return true;
            // Stand alongside the water. A wide animal cannot path into a narrow pool.
            for (var dir:Direction.Plane.HORIZONTAL) {
                int dx=dir.getStepX(), dz=dir.getStepZ();
                var bank=p.offset(dx==0 ? -size/2 : dx>0 ? 1 : -size,1,
                        dz==0 ? -size/2 : dz>0 ? 1 : -size);
                if (mob.level().isLoaded(bank) && mob.level().isLoaded(bank.offset(size-1,0,size-1)))
                    banks.add(bank);
            }
            if (++sources==8) break;
        }
        if (banks.isEmpty()) return false;
        path=mob.getNavigation().createPath(banks,0);
        return path!=null && path.getNodeCount()>0;
    }

    @Override public void start() {
        // A mammoth walks about 0.06 blocks/tick. Allow for turning on a clear bank.
        int travelTicks = approach == null ? 100
                : Math.max(100, 20 + (int)Math.ceil(mob.position().distanceTo(approach) * 20));
        timeout=mob.tickCount+travelTicks;
        if (approach!=null) mob.getNavigation().stop();
        moving=approach!=null || mob.getNavigation().moveTo(path,1.12);
    }

    @Override public boolean canContinueToUse() {
        return moving && thirsty() && mob.tickCount<timeout && (approach!=null || !mob.getNavigation().isDone());
    }

    @Override public void tick() {
        if (moving && canDrink(mob)) {
            Care.drink(mob);
            stop();
        } else if (approach!=null) {
            mob.getMoveControl().setWantedPosition(approach.x,approach.y,approach.z,1.12);
        }
    }

    @Override public void stop() {
        if (moving) mob.getNavigation().stop();
        moving=false;
        path=null;
        approach=null;
    }
}
