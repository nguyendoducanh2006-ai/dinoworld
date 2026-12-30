package com.dinoworldteam.dinoworld.entity;

import java.util.ArrayDeque;
import java.util.HashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Per-dive state. Searches loaded water only, without granting air or modifying ice. */
final class AukBreathing {
    private static final int MAX_STEPS = 128;
    private static final int CELLS_PER_TICK = 256;
    private static final double SPEED = .15;
    private final ArrayDeque<BlockPos> route = new ArrayDeque<>();
    private Search search;
    private int retryAt;
    private int stepDeadline;

    private static boolean water(Level level, BlockPos pos) {
        if (!level.isLoaded(pos)) return false;
        var state=level.getBlockState(pos);
        return state.getFluidState().is(FluidTags.WATER) && state.getCollisionShape(level,pos).isEmpty();
    }

    // On a deep dive it is safe to start rising before air is visible. A lateral
    // route, however, must lead to actual air, not another high sealed ceiling.
    private static boolean canRise(Level level, BlockPos pos, boolean deep) {
        var cursor=pos.mutable();
        for (int i=0; i<(deep?4:16); i++) {
            cursor.move(Direction.UP);
            if (level.getBlockState(cursor).isAir()) return true;
            if (!water(level,cursor)) return false;
        }
        return deep;
    }

    private static Vec3 towards(Vec3 delta) {
        double length=delta.length();
        return length>SPEED ? delta.scale(SPEED/length) : delta;
    }

    Vec3 next(PrehistoricAquaticEntity bird, BlockPos eye) {
        var level=bird.level();
        int now=bird.tickCount;
        // Finish a descent before attempting to rise, or the bird loops at a low arch.
        while (!route.isEmpty()) {
            var step=route.getFirst();
            if (now>stepDeadline || step.distSqr(eye)>4 || !water(level,step)) {
                route.clear();
                break;
            }
            var delta=Vec3.atBottomCenterOf(step).subtract(bird.position());
            if (delta.lengthSqr()>.0025) return towards(delta);
            route.removeFirst();
            stepDeadline=now+24;
        }
        if (canRise(level,eye,true)) {
            search=null;
            double dx=eye.getX()+.5-bird.getX(), dz=eye.getZ()+.5-bird.getZ();
            return towards(new Vec3(dx,dx*dx+dz*dz<.0225 ? SPEED : 0,dz));
        }
        if (search==null) {
            if (now<retryAt) return null;
            search=new Search(eye,false);
        }
        if (search.advance(level,route)) {
            if (!route.isEmpty()) {
                search=null;
                stepDeadline=now+24;
            } else if (!search.vertical) {
                search=new Search(eye,true);
            } else {
                search=null;
                retryAt=now+40;
                return null;
            }
        }
        // Hold position during the bounded search so the route still starts here.
        return Vec3.ZERO;
    }

    // Try the current depth first for wide sheets of ice. Only expand vertically
    // if that fails. Bound both the frontier and the work of an individual tick.
    private static final class Search {
        private static final Direction[] ALL=Direction.values();
        private static final Direction[] FLAT={Direction.NORTH,Direction.SOUTH,Direction.EAST,Direction.WEST};
        private final boolean vertical;
        private final BlockPos origin;
        private final ArrayDeque<BlockPos> queue=new ArrayDeque<>();
        private final HashMap<BlockPos,BlockPos> parent=new HashMap<>();
        private int depth, remaining=1;

        Search(BlockPos origin, boolean vertical) {
            this.origin=origin;
            this.vertical=vertical;
            queue.add(origin);
            parent.put(origin,origin);
        }

        boolean advance(Level level, ArrayDeque<BlockPos> route) {
            int limit=vertical?16000:6400;
            for (int n=0;n<CELLS_PER_TICK;n++) {
                if (queue.isEmpty() || depth>=MAX_STEPS || parent.size()>=limit) return true;
                var pos=queue.removeFirst();
                for (var dir:vertical?ALL:FLAT) {
                    var cell=pos.relative(dir);
                    if (parent.containsKey(cell) || !water(level,cell)) continue;
                    parent.put(cell,pos);
                    if (canRise(level,cell,false)) {
                        for (var p=cell; !p.equals(origin); p=parent.get(p)) route.addFirst(p);
                        return true;
                    }
                    queue.addLast(cell);
                }
                if (--remaining==0) {
                    remaining=queue.size();
                    depth++;
                }
            }
            return false;
        }
    }
}
