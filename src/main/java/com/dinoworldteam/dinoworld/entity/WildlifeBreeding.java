package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.gameplay.*;
import com.dinoworldteam.dinoworld.registry.DinoRegistry;
import java.util.*;
import net.minecraft.core.*;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import static com.dinoworldteam.dinoworld.entity.WildlifeProfiles.DATA;

final class WildlifeBreeding {
    static final String READY="dwBreedUntil", REST="dwBreedCooldown", GUARD="dwGuardNest";
    private static final int RADIUS=8;

    private static boolean aquatic(Dinosaur d) { return d.species().habitat().equals("aquatic"); }

    private static boolean healthy(Dinosaur d) {
        return d.species().hybrid()==null && d.growth()==100 && !d.isBaby() && !d.stunted()
                && !d.museum() && d.isAlive() && !Care.asleep(d) && !d.isNoAi()
                && !d.isVehicle() && !d.isPassenger() && d.getTarget()==null
                && d.getHealth()>=d.getMaxHealth()*.75 && d.hunger()>=70 && Care.stat(d,"Thirst")>=70
                && (!aquatic(d) || d.isInWater());
    }

    static void offer(ServerLevel world,Dinosaur animal,Player keeper,ItemStack ration) {
        if (!keeper.getUUID().equals(animal.owner()) || FoodRules.nutrition(animal.species(),ration)!=45) return;
        var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(animal);
        long now=world.getGameTime(), remaining=n.getLong(REST)-now;
        String message;
        if (animal.species().hybrid()!=null) message="sterile";
        else if (remaining>0) message="cooldown";
        else if (!healthy(animal)) message="unfit";
        else {
            message="ready";
            if (n.getLong(READY)<=now) {
                n.putLong(READY,now+2400);
                ration.consume(1,keeper);
                Care.feed(animal,45,false);
                hearts(world,animal);
            }
        }
        keeper.displayClientMessage(Component.translatable("wildlife.dinoworld."+message,(remaining+19)/20),true);
    }

    private static void hearts(ServerLevel world,Dinosaur d) {
        world.sendParticles(ParticleTypes.HEART,d.getX(),d.getY()+d.getBbHeight(),d.getZ(),5,.45,.25,.45,.01);
    }

    private static boolean ready(Dinosaur d,long now) {
        var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d);
        return n.getLong(REST)<=now && (d.owner()==null ? !d.isLeashed() && !d.sleeping() && d.tickCount>=600
                : n.getLong(READY)>now) && healthy(d);
    }

    static void tick(ServerLevel world,Dinosaur d) {
        if (!d.female() || (d.tickCount+d.getId())%(d.owner()==null ? 600 : 40)!=0) return;
        pair(world,d);
    }

    static boolean pair(ServerLevel world,Dinosaur female) {
        long now=world.getGameTime();
        boolean wild=female.owner()==null;
        if (!DinoConfig.BREEDING.get() || !female.female() || !ready(female,now)) return false;
        if (wild && (!DinoConfig.WILD_BREEDING.get() || !world.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)
                || guardedNest(female)!=null)) return false;
        var partners=world.getEntitiesOfClass(Dinosaur.class,female.getBoundingBox().inflate(RADIUS),
                m->m.getType()==female.getType() && !m.female() && Objects.equals(m.owner(),female.owner())
                        && female.distanceToSqr(m)<=RADIUS*RADIUS && ready(m,now)
                        && (!wild || guardedNest(m)==null) && female.hasLineOfSight(m));
        partners.sort(Comparator.comparingDouble(m->female.distanceToSqr(m)));
        for (Dinosaur male:partners) {
            var nest=findNest(world,female,male);
            if (nest==null) continue;
            var entry=DinoRegistry.ENTRIES.stream().filter(e->e.type().get()==female.getType()).findFirst().orElseThrow();
            ItemStack product=new ItemStack(DATA.embryo(female.species()) ? entry.embryo().get() : entry.naturalEgg().get());
            WildVariantsAndScanner.writeOffspringGenetics(product, female, male, world.random);
            if (!nest.lay(world,female,male,product)) return false;
            for (Dinosaur parent:List.of(female,male)) {
                var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(parent);
                n.remove(READY);
                n.putLong(REST,now+DinoConfig.BREED_COOLDOWN.get());
                if (wild) n.putLong(GUARD,nest.getBlockPos().asLong());
                parent.setHunger(parent.hunger()-15);
                hearts(world,parent);
            }
            Player keeper=wild ? null : world.getPlayerByUUID(female.owner());
            if (keeper!=null)
                keeper.displayClientMessage(Component.translatable("wildlife.dinoworld.laid"),true);
            return true;
        }
        return false;
    }

    static BlockPos guardedNest(Dinosaur d) {
        var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(d);
        if (!n.contains(GUARD)) return null;
        var pos=BlockPos.of(n.getLong(GUARD));
        if (d.owner()==null && pos.closerToCenterThan(d.position(),24) && d.level().isLoaded(pos)
                && d.level().getBlockEntity(pos) instanceof BroodNest.Contents nest && nest.incubatingFor(d)) return pos;
        n.remove(GUARD);
        return null;
    }

    private static BroodNest.Contents findNest(ServerLevel world,Dinosaur female,Dinosaur male) {
        BlockPos origin=female.blockPosition();
        boolean wild=female.owner()==null, water=aquatic(female);
        int range=wild ? 16 : RADIUS;
        BroodNest.Contents chosen=null;
        double best=Double.MAX_VALUE;
        for (int x=(origin.getX()-range)>>4;x<=(origin.getX()+range)>>4;x++) {
            for (int z=(origin.getZ()-range)>>4;z<=(origin.getZ()+range)>>4;z++) {
                var chunk=world.getChunkSource().getChunkNow(x,z);
                if (chunk==null) continue;
                for (var be:chunk.getBlockEntities().values()) {
                    if (!(be instanceof BroodNest.Contents nest)) continue;
                    var pos=nest.getBlockPos();
                    if (!pos.closerToCenterThan(female.position(),range)) continue;
                    if (wild) return null;
                    double dist=pos.distToCenterSqr(female.position());
                    if (dist<best && pos.closerToCenterThan(male.position(),range) && nest.available(female.owner(),water)) {
                        chosen=nest;
                        best=dist;
                    }
                }
            }
        }
        return wild ? buildNest(world,origin,water) : chosen;
    }

    private static BroodNest.Contents buildNest(ServerLevel world,BlockPos origin,boolean water) {
        var state=BuiltInRegistries.BLOCK.get(com.dinoworldteam.dinoworld.DinoWorld.id(BroodNest.ID))
                .defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,water);
        for (var p:BlockPos.withinManhattan(origin,3,water?5:2,3)) {
            if (!world.isLoaded(p) || !world.getWorldBorder().isWithinBounds(p)) continue;
            var space=world.getBlockState(p);
            // Thin snow covers almost every usable nest site in mammoth steppe.
            // Only a single replaceable layer can be cleared, after the wild griefing checks.
            if (water) {
                if (!space.is(Blocks.WATER) || !space.getFluidState().isSource()) continue;
            } else if (!space.isAir() && !(space.is(Blocks.SNOW)
                    && space.getValue(BlockStateProperties.LAYERS)==1)) continue;
            var floor=world.getBlockState(p.below());
            if (floor.hasBlockEntity() || !floor.isFaceSturdy(world,p.below(),Direction.UP)
                    || !world.isUnobstructed(state,p,net.minecraft.world.phys.shapes.CollisionContext.empty())) continue;
            if (world.setBlockAndUpdate(p.immutable(),state) && world.getBlockEntity(p) instanceof BroodNest.Contents nest)
                return nest;
        }
        return null;
    }
}
