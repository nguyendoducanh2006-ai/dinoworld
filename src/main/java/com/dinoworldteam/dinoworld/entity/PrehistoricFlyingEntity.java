package com.dinoworldteam.dinoworld.entity;
import com.dinoworldteam.dinoworld.data.Species;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.control.FlyingMoveControl;
import net.minecraft.world.entity.ai.navigation.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;

public final class PrehistoricFlyingEntity extends Dinosaur {
    private boolean airborne;
    public PrehistoricFlyingEntity(EntityType<? extends Dinosaur> type,Level level,Species s){
        super(type,level,s);moveControl=new FlyingMoveControl(this,12,false);
    }
    @Override protected PathNavigation createNavigation(Level level){return new FlyingPathNavigation(this,level);}
    @Override public boolean causeFallDamage(float distance,float modifier, net.minecraft.world.damagesource.DamageSource source){return false;}
    @Override protected void removePassenger(net.minecraft.world.entity.Entity passenger) {
        super.removePassenger(passenger);
        if (!isVehicle()) setNoGravity(false);
    }
    @Override public void travel(net.minecraft.world.phys.Vec3 input) {
        if (getControllingPassenger() instanceof net.minecraft.world.entity.player.Player p && (!onGround() || isNoGravity())) {
            float spd = getRiddenSpeed(p) * 1.45f;
            double lookY = input.z > 0.01 ? -Math.sin(Math.toRadians(p.getXRot())) * input.z * spd * 1.15 : 0.0;
            moveRelative(spd, input);
            net.minecraft.world.phys.Vec3 dm = getDeltaMovement();
            setDeltaMovement(dm.x, dm.y * 0.85 + lookY, dm.z);
            move(net.minecraft.world.entity.MoverType.SELF, getDeltaMovement());
            setDeltaMovement(getDeltaMovement().scale(0.88));
            if (onGround() && lookY <= 0.01) setNoGravity(false);
        } else {
            super.travel(input);
        }
    }
    @Override public void aiStep(){
        super.aiStep();
        if(level().isClientSide || isNoAi())return;
        if(!isVehicle() && getTarget()==null && getNavigation().isDone() && tickCount%60==0 && !skin().endsWith("_sleeping")){
            int x=getBlockX()+random.nextInt(17)-8,z=getBlockZ()+random.nextInt(17)-8;
            int perch=level().getHeight(Heightmap.Types.MOTION_BLOCKING,x,z);
            int y=perch+(random.nextInt(4)==0?0:3+random.nextInt(6));
            getNavigation().moveTo(x+.5,y,z+.5,1);
            if(onGround() && y>getY()+1)setDeltaMovement(getDeltaMovement().add(0,.3,0));
        }
        if(airborne==onGround()){
            String action=onGround()?"land":"takeoff";
            if(species().clips().contains(action))triggerAnim("action",action);
            airborne=!onGround();
        }
    }
}