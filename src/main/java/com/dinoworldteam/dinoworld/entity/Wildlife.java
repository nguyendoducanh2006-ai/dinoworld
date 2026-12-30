package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.gameplay.Care;
import com.dinoworldteam.dinoworld.gameplay.DinoConfig;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.animal.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import static com.dinoworldteam.dinoworld.entity.WildlifeProfiles.DATA;

/** Server-side decisions. Only the existing combat goal deals damage. */
final class Wildlife {
    static final String HOME = "dwRangeCenter";
    private final Dinosaur self;
    private final String id;
    private final boolean pack;
    private UUID warning;
    private int warnedAt;
    private int huntUntil;
    private static final int CHASE_TICKS = 240;
    private LivingEntity marked;
    private boolean forFood;
    private int nextHunt;
    private int failedPreyId = -1;
    private int retryPreyAt;
    private int nextSearch;
    private int retaliationId=-1;
    private int retaliationUntil;
    Vec3 destination;
    int moveUntil;
    double speed;
    int flank;

    Wildlife(Dinosaur self) {
        this.self=self;
        id=self.species().id();
        pack=DATA.packs().contains(id);
    }

    boolean active() {
        return self.isAlive() && self.owner()==null && !self.museum() && !self.isNoAi()
                && !self.isVehicle() && !self.isPassenger() && !self.isLeashed() && !Care.asleep(self);
    }

    private boolean aquatic() { return self.species().habitat().equals("aquatic"); }

    private boolean territorial() {
        return DinoConfig.TERRITORIES.get() && DATA.territories().containsKey(id) && !self.isBaby();
    }

    BlockPos home() {
        var n=com.dinoworldteam.dinoworld.gameplay.DinoPersistentData.get(self);
        String key=self.level().dimension().location().toString();
        if (!n.contains(HOME) || !key.equals(n.getString("dwRangeWorld"))) {
            n.putLong(HOME,self.blockPosition().asLong());
            n.putString("dwRangeWorld",key);
        }
        return BlockPos.of(n.getLong(HOME));
    }

    boolean withinRange(Entity other) {
        if (!territorial()) return true;
        return home().closerToCenterThan(other.position(),DATA.territories().get(id));
    }

    boolean hungry() {
        return active() && !self.isBaby() && self.species().predator()
                && self.hunger()<DinoConfig.HUNT.get() && self.tickCount>=nextHunt
                && (!DATA.nightHunters().contains(id) || self.level().isNight());
    }

    boolean edible(LivingEntity prey) {
        if (prey.getId()==failedPreyId && self.tickCount<retryPreyAt) return false;
        if (prey==self || !prey.isAlive() || prey.getType()==self.getType() || prey.isPassenger()
                || prey.isVehicle() || prey.hasCustomName() && !(prey instanceof Dinosaur)
                || self.isAlliedTo(prey) || !withinRange(prey)) return false;
        if (prey instanceof Dinosaur d) {
            if (d.museum() || d.owner()!=null || d.isLeashed() || Care.asleep(d)) return false;
        } else if (!(prey instanceof Animal || prey instanceof AbstractFish)
                || prey instanceof TamableAnimal pet && pet.isTame()
                || prey instanceof net.minecraft.world.entity.animal.horse.AbstractHorse horse && horse.isTamed()
                || prey instanceof Mob mob && mob.isLeashed()) return false;
        if (self.species().diet().equals("piscivore") && !(prey instanceof AbstractFish)
                && !(prey instanceof Dinosaur d && d.species().habitat().equals("aquatic"))) return false;
        if (aquatic() && !prey.isInWater()) return false;
        return prey.getBbWidth() < Math.max(.65,self.getBbWidth()*(pack ? 2.0 : 1.5));
    }

    private boolean guardedCalf(LivingEntity prey,List<Dinosaur> group) {
        if (!(prey instanceof Dinosaur calf) || !calf.isBaby() || self.hunger()<40
                || !DATA.guards().contains(calf.species().id())) return false;
        return group.stream().anyMatch(d -> d.getType()==calf.getType() && adult(d) && d.wildlife.active()
                && d.distanceToSqr(calf)<=100 && d.hasLineOfSight(calf));
    }

    private double score(LivingEntity prey) {
        return self.distanceToSqr(prey) * (.45 + .55*prey.getHealth()/prey.getMaxHealth());
    }

    private static boolean adult(Dinosaur d) {
        return !d.isBaby() && d.growth()==100;
    }

    Dinosaur leader(List<Dinosaur> group) {
        // All neighbours rank by the same persistent identity. A juvenile never leads.
        return group.stream().filter(d -> d.getType()==self.getType() && d.wildlife.active() && adult(d))
                .min(Comparator.comparing(Dinosaur::getUUID)).orElse(null);
    }

    private void move(Vec3 point,double pace,int duration) {
        if (!self.level().isLoaded(BlockPos.containing(point))) return;
        destination=point;
        speed=pace;
        moveUntil=self.tickCount+duration;
    }

    private void focus(LivingEntity target, int duration) {
        destination=null;
        self.getNavigation().stop();
        self.setTarget(target);
        marked=target;
        forFood=false;
        huntUntil=self.tickCount+duration;
    }

    private void release() {
        if (self.getTarget()==marked) {
            self.setTarget(null);
            self.getNavigation().stop();
        }
        marked=null;
        forFood=false;
        flank=0;
        destination=null;
        nextHunt=self.tickCount+80;
    }

    void shareMeal(LivingEntity prey) {
        if (pack && DinoConfig.SOCIAL.get() && self.owner()==null && marked==prey) {
            // Nearby hungry packmates may join a kill instead of taking a second prey.
            var mates=self.level().getEntitiesOfClass(Dinosaur.class,self.getBoundingBox().inflate(16),
                    d -> d!=self && d.getType()==self.getType() && d.wildlife.active()
                            && d.hunger()<90 && d.distanceToSqr(prey)<=256
                            && (d.wildlife.marked==prey || d.getTarget()==null
                            || d.getTarget()==d.wildlife.marked && d.wildlife.forFood)
                            && d.hasLineOfSight(prey));
            mates.sort(Comparator.comparing((Dinosaur d)->d.wildlife.marked!=prey)
                    .thenComparingInt(Dinosaur::hunger));
            for (int i=0;i<Math.min(3,mates.size());i++) {
                Dinosaur mate=mates.get(i);
                Care.eatPrey(mate,18);
                mate.perform("eat","eat_swallow");
                mate.wildlife.release();
            }
        }
        release();
    }

    private void hunt(LivingEntity prey,List<Dinosaur> neighbours) {
        focus(prey,CHASE_TICKS);
        forFood=true;
        if (!pack || !DinoConfig.SOCIAL.get()) return;
        int count=0;
        for (var ally:neighbours) {
            if (ally==self || ally.getType()!=self.getType() || ally.getTarget()!=null
                    || !ally.wildlife.hungry() || !ally.wildlife.edible(prey)
                    || !ally.hasLineOfSight(prey) || ally.distanceToSqr(prey)>576) continue;
            var w=ally.wildlife;
            w.focus(prey,CHASE_TICKS);
            w.forFood=true;
            w.flank=(count%2==0 ? 1 : -1);
            Vec3 dir=prey.position().subtract(self.position()).multiply(1,0,1).normalize();
            w.move(prey.position().add(-dir.z*w.flank*3,0,dir.x*w.flank*3),1.25,32);
            if (++count==3) break;
        }
        if (count>0) self.perform("call","roar","threat_display");
    }

    private boolean defendOrFlee(List<Dinosaur> nearby) {
        if (self.species().predator() && !self.isBaby()) return false;
        Dinosaur threat=null;
        double closest=15*15;
        for (var rival:nearby) {
            if (rival==self || rival.owner()!=null || rival.isBaby() || !rival.species().predator()
                    || !rival.wildlife.active()) continue;
            boolean attacksYoung=rival.getTarget() instanceof Dinosaur calf
                    && calf.getType()==self.getType() && calf.isBaby() && calf.owner()==null;
            if (attacksYoung && adult(self) && DATA.guards().contains(id) && self.hasLineOfSight(rival)) {
                self.perform("threat_display","roar","call");
                focus(rival,160);
                return true;
            }
            double distance=self.distanceToSqr(rival);
            if (distance<closest && (rival.getTarget()==self || rival.wildlife.hungry() && rival.wildlife.edible(self))
                    && self.hasLineOfSight(rival)) {
                closest=distance;
                threat=rival;
            }
        }
        if (threat==null) return false;
        Vec3 away=self.position().subtract(threat.position()).multiply(1,0,1).normalize();
        if (aquatic() || self.species().habitat().equals("flying")) {
            var point=self.position().add(away.scale(8)).add(0,aquatic()?0:4,0);
            if (!aquatic() || self.level().isLoaded(BlockPos.containing(point))
                    && self.level().isWaterAt(BlockPos.containing(point))) move(point,1.35,40);
        } else {
            var point=net.minecraft.world.entity.ai.util.DefaultRandomPos.getPosAway(self,12,5,threat.position());
            if (point!=null) move(point,1.35,40);
        }
        return true;
    }

    private boolean patrol(ServerLevel world,List<Dinosaur> nearby) {
        if (!territorial()) return false;
        BlockPos anchor=home();
        if (!withinRange(self)) {
            warning=null;
            move(Vec3.atBottomCenterOf(anchor),1.1,60);
            return true;
        }
        Player intruder=world.getNearestPlayer(self.getX(),self.getY(),self.getZ(),12,
                EntitySelector.NO_CREATIVE_OR_SPECTATOR.and(Entity::isAlive));
        if (intruder!=null
                && withinRange(intruder) && self.hasLineOfSight(intruder)
                && (!aquatic() || intruder.isInWater())) {
            if (!intruder.getUUID().equals(warning)) {
                warning=intruder.getUUID();
                warnedAt=self.tickCount;
                self.perform("threat_display","roar","call");
                intruder.displayClientMessage(Component.translatable("wildlife.dinoworld.warning",self.getName()),true);
            } else if (self.tickCount-warnedAt>=60) {
                focus(intruder,180);
                warning=null;
            }
            self.getLookControl().setLookAt(intruder,30,30);
            return true;
        }
        warning=null;
        for (var rival:nearby) {
            if (rival==self || !rival.wildlife.active() || !rival.wildlife.territorial()
                    || self.getType()==rival.getType() || !withinRange(rival)
                    || self.distanceToSqr(rival)>100 || !self.hasLineOfSight(rival)
                    || aquatic()!=rival.wildlife.aquatic()) continue;
            focus(rival,120);
            return true;
        }
        return false;
    }

    private void faceIntruder(ServerLevel world) {
        var player=world.getPlayerByUUID(warning);
        if (player==null || !territorial() || self.getTarget()!=null || !player.isAlive()
                || player.isSpectator() || player.isCreative() || self.distanceToSqr(player)>144
                || !withinRange(player) || !self.hasLineOfSight(player) || aquatic() && !player.isInWater()) {
            warning=null;
            return;
        }
        destination=null;
        self.getNavigation().stop();
        self.lookAt(player,18,20);
        self.setYBodyRot(self.getYRot());
        self.setYHeadRot(self.getYRot());
    }

    // Herd alerts and vanilla retaliation can assign targets without calling focus().
    // Clear those before Care runs, even after taming or leaving a group.
    private void clearStaleTarget(ServerLevel world) {
        LivingEntity target=self.getTarget();
        if (target==null || target==marked) {
            retaliationId=-1;
            return;
        }
        if (retaliationId!=target.getId()) {
            retaliationId=target.getId();
            retaliationUntil=self.tickCount+240;
        }
        if (!target.isAlive() || target.level()!=world || target.isRemoved()
                || target instanceof Player p && (p.isCreative() || p.isSpectator())
                || self.distanceToSqr(target)>32*32 || self.tickCount>=retaliationUntil) {
            self.setTarget(null);
            self.getNavigation().stop();
            retaliationId=-1;
        }
    }

    void tick(ServerLevel world) {
        clearStaleTarget(world);
        if (!active()) {
            if (marked!=null) release();
            warning=null;
            destination=null;
            return;
        }
        if (warning!=null) faceIntruder(world);
        if (self.getTarget()!=null && territorial() && (!withinRange(self) || !withinRange(self.getTarget()))) {
            self.setTarget(null);
            self.getNavigation().stop();
        }
        if (marked!=null) {
            // Give other prey a chance after a full chase with no successful hit.
            // Do not interrupt defence, successful pursuit or feeding.
            if (forFood && marked.isAlive() && self.tickCount>=huntUntil
                    && (self.getLastHurtMob()!=marked || self.getLastHurtMobTimestamp()<=huntUntil-CHASE_TICKS)) {
                failedPreyId=marked.getId();
                retryPreyAt=self.tickCount+600;
            }
            if (forFood && marked.isAlive() && (!edible(marked) || self.hunger()>=DinoConfig.HUNT.get())) release();
            else if (self.getTarget()!=marked || !marked.isAlive() || marked.level()!=world || !withinRange(marked)
                    || self.tickCount>=huntUntil || self.distanceToSqr(marked)>32*32
                    || marked instanceof Player p && (p.isCreative() || p.isSpectator())
                    || marked instanceof Dinosaur pet && (pet.owner()!=null || Care.asleep(pet))) release();
        }
        if ((self.tickCount+self.getId())%20!=0 || self.getTarget()!=null || self.sleeping()) return;
        decide(world);
    }

    void decide(ServerLevel world) {
        int radius=DinoConfig.WILDLIFE_RADIUS.get();
        boolean social=DinoConfig.SOCIAL.get();
        var nest=WildlifeBreeding.guardedNest(self);
        boolean follows=social && DATA.social(self.species());
        boolean watches=social && (self.isBaby() || !self.species().predator());
        if (!follows && !watches && !territorial() && !hungry() && nest==null) return;
        List<Dinosaur> group=world.getEntitiesOfClass(Dinosaur.class,
                self.getBoundingBox().inflate(radius,8,radius),d->d.isAlive() && !d.museum() && d.owner()==null);
        if (watches && defendOrFlee(group)) return;
        if (nest!=null && !nest.closerToCenterThan(self.position(),5) && !Care.distressed(self)) {
            move(Vec3.atBottomCenterOf(nest),1.05,45);
            return;
        }
        if (patrol(world,group)) return;
        if (self.seekingWater()) return;
        Dinosaur lead=follows ? leader(group) : null;
        if (social && pack && hungry() && lead!=null && lead!=self && self.distanceToSqr(lead)>36
                && (!EraEcology.inEra(world) || self.hunger()>=40 && self.hasLineOfSight(lead))) {
            move(lead.position(),1.18,36);
            return;
        }
        if (hungry()) {
            if (social && pack) {
                // Wait for a nearby pack hunt to finish before splitting off.
                for (var mate:group) {
                    if (mate!=self && mate.getType()==self.getType() && mate.wildlife.forFood
                            && mate.getTarget()!=null && self.distanceToSqr(mate)<144
                            && self.hasLineOfSight(mate)) {
                        move(mate.position(),1.15,24);
                        return;
                    }
                }
            }
            var candidates=world.getEntitiesOfClass(LivingEntity.class,self.getBoundingBox().inflate(radius,8,radius),
                    this::edible);
            var prey=candidates.stream().filter(p -> !social || !guardedCalf(p,group)).filter(self::hasLineOfSight)
                    .min(Comparator.comparingDouble(this::score));
            if (prey.isPresent()) {
                hunt(prey.get(),group);
                return;
            }
            // In dense cover inspect one reachable trail. Combat still requires sight.
            if (EraEcology.inEra(world) && self.hunger()<40 && self.tickCount>=nextSearch
                    && self.species().habitat().equals("land") && !candidates.isEmpty()) {
                nextSearch=self.tickCount+100;
                var trail=Collections.min(candidates,Comparator.comparingDouble(this::score));
                var path=self.getNavigation().createPath(trail,1);
                if (path!=null && path.canReach()) {
                    move(trail.position(),1.12,60);
                    return;
                }
            }
        }
        if (nest!=null || Care.stat(self,"Thirst")<75 || self.hunger()<55 && !pack || !self.species().predator() && self.hunger()<80) return;
        if (lead!=null && lead!=self && self.distanceToSqr(lead)>36) {
            double angle=self.getId()*2.39996;
            double space=2+(self.getBbWidth()+lead.getBbWidth())*.5;
            move(lead.position().add(Math.cos(angle)*space,0,Math.sin(angle)*space),self.isBaby()?1.2:1.0,36);
        } else if (territorial() && self.getNavigation().isDone() && self.getRandom().nextInt(5)==0) {
            var goal=home().offset(self.getRandom().nextInt(21)-10,0,self.getRandom().nextInt(21)-10);
            if (world.isLoaded(goal) && (!aquatic() || world.isWaterAt(goal)))
                move(Vec3.atBottomCenterOf(goal),.85,40);
        }
    }
}
