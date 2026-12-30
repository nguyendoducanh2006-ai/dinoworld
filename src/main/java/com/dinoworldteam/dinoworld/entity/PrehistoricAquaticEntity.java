package com.dinoworldteam.dinoworld.entity;

import com.dinoworldteam.dinoworld.data.Species;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.control.SmoothSwimmingMoveControl;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.navigation.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.level.pathfinder.PathType;

public class PrehistoricAquaticEntity extends Dinosaur {
    public PrehistoricAquaticEntity(EntityType<? extends Dinosaur> type, Level level, Species s) {
        super(type,level,s);
        setAirSupply(getMaxAirSupply());
        moveControl=new SmoothSwimmingMoveControl(this,85,10,.032f,1f,false);
        setPathfindingMalus(PathType.WATER,0);
        if(s.airBreather())goalSelector.addGoal(0,new BreathAirGoal(this));
        goalSelector.addGoal(5,new RandomSwimmingGoal(this,1.0,35){
            @Override protected Vec3 getPosition(){
                Vec3 target=super.getPosition();
                if(target==null || !s.bottomDweller())return target;
                var pos=net.minecraft.core.BlockPos.containing(target);
                for(int i=0;i<16 && level.getFluidState(pos.below()).is(net.minecraft.tags.FluidTags.WATER);i++)pos=pos.below();
                return Vec3.atCenterOf(pos);
            }
        });
        if(s.habitat().equals("aquatic"))goalSelector.addGoal(1,new TryFindWaterGoal(this));
    }
    @Override protected PathNavigation createNavigation(Level level){return new WaterBoundPathNavigation(this,level);}
    @Override public int getMaxAirSupply() {
        if (species() != null && species().airBreather()) {
            return species().habitat().equals("aquatic") ? 4800 : 2400;
        }
        return super.getMaxAirSupply();
    }
    @Override public boolean canDrownInFluidType(net.neoforged.neoforge.fluids.FluidType type) {
        if (isVehicle() && type == net.neoforged.neoforge.common.NeoForgeMod.WATER_TYPE.value()) {
            return false;
        }
        return super.canDrownInFluidType(type);
    }
    @Override protected int increaseAirSupply(int air){return getMaxAirSupply();}
    @Override protected void tickRidden(net.minecraft.world.entity.player.Player p, Vec3 input) {
        super.tickRidden(p, input);
        if (!level().isClientSide && isInWater()) {
            p.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.WATER_BREATHING, 40, 0, true, false, false));
            if (getAirSupply() < getMaxAirSupply()) setAirSupply(getMaxAirSupply());
        }
    }
    // Reserve half a breath for long ice channels. Only vanilla restores air.
    private Vec3 breathingMotion;
    private AukBreathing aukBreathing;

    private boolean needsAscent() {
        boolean auk=species().id().equals("great_auk");
        if (!species().airBreather() || getAirSupply()>=getMaxAirSupply()/(auk?2:4) || !isUnderWater()
                || !isEffectiveAi() || isVehicle() || isPassenger() || isNoAi()) {
            breathingMotion=null;
            aukBreathing=null;
            return false;
        }
        var eye=BlockPos.containing(getEyePosition());
        if (auk) {
            if (aukBreathing==null) aukBreathing=new AukBreathing();
            breathingMotion=aukBreathing.next(this,eye);
            return breathingMotion!=null;
        }
        var cursor=eye.above().mutable();
        for (int i=1;i<=8;i++) {
            var state=level().getBlockState(cursor);
            if (state.isAir()) return true;
            if (!state.getFluidState().is(FluidTags.WATER)
                    || !state.getCollisionShape(level(),cursor).isEmpty()) return false;
            cursor.move(net.minecraft.core.Direction.UP);
        }
        return false;
    }

    @Override public void travel(Vec3 input){
        if(isInWater() && (isEffectiveAi() || isControlledByLocalInstance())){
            net.minecraft.world.entity.player.Player rider = getControllingPassenger() instanceof net.minecraft.world.entity.player.Player p ? p : null;
            float spd = rider != null ? getRiddenSpeed(rider) * 2.2f : getSpeed();
            moveRelative(spd,input);
            if (rider != null && Math.abs(input.z) > 0.01) {
                double dy = -Math.sin(Math.toRadians(rider.getXRot())) * input.z * spd * 1.4;
                setDeltaMovement(getDeltaMovement().add(0, dy, 0));
            }
            if (needsAscent()) {
                var motion=getDeltaMovement();
                if (breathingMotion==null) {
                    setDeltaMovement(motion.x*.6,Math.max(.14,motion.y),motion.z*.6);
                } else {
                    setDeltaMovement(breathingMotion);
                }
            }
            move(MoverType.SELF,getDeltaMovement());
            setDeltaMovement(getDeltaMovement().scale(.9));
        } else super.travel(input);
    }
}
